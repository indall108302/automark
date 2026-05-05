import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional
import numpy as np
from pathlib import Path

from backend.app.workers.celery_app import celery_app
from backend.app.db.session import SessionManager
from backend.app.models.ml_model import AnalysisJob, AnalysisJobStatus, MLModel
from backend.app.models.image import Image
from backend.app.models.annotation import Annotation, AnnotationType
from backend.app.services.storage_service import storage_service
from backend.app import model_manager


@celery_app.task(bind=True, name="analysis.auto_annotate")
def auto_annotate_task(
        self,
        job_id: int,
        model_id: int,
        image_ids: List[int],
        parameters: Dict[str, Any]
):
    """
    Celery task for automatic annotation using SAM2.
    """
    return asyncio.run(auto_annotate_async(self, job_id, model_id, image_ids, parameters))


async def auto_annotate_async(
        task,
        job_id: int,
        model_id: int,
        image_ids: List[int],
        parameters: Dict[str, Any]
):
    """Async implementation of auto-annotation (SAM2 only)."""

    from backend.app.db.session import sessionmanager
    if sessionmanager.session_factory is None:
        sessionmanager.init_db()

    async with sessionmanager.session_factory() as session:
        job = await session.get(AnalysisJob, job_id)
        if not job:
            return {"error": "Job not found"}

        job.status = AnalysisJobStatus.RUNNING
        job.started_at = datetime.utcnow()
        job.celery_task_id = task.request.id
        job.total_items = len(image_ids)
        await session.commit()

        try:
            # Load SAM2
            sam_model_db = await session.get(MLModel, model_id)
            if not sam_model_db:
                raise ValueError(f"Model {model_id} not found")

            sam_model = model_manager.load_sam2(
                model_id,
                sam_model_db.model_path,
                device="cuda"
            )

            mode = parameters.get("mode", "everything")  # "everything" or "tracking"
            successful = 0
            failed = 0

            if mode == "everything":
                # Automatic mask generation for all images
                for idx, image_id in enumerate(image_ids):
                    try:
                        image = await session.get(Image, image_id)
                        if not image:
                            failed += 1
                            continue

                        # Get local path (might need to download from S3 if configured)
                        # For now assume local or handle S3
                        image_path = await storage_service.get_image_full_path_local(image.file_path)
                        
                        results = sam_model.generate_everything(str(image_path))

                        for res in results:
                            polygon_annotation = Annotation(
                                image_id=image_id,
                                type=AnnotationType.POLYGON,
                                geometry={"points": res["polygon"]},
                                confidence=res["score"],
                                source="sam2_auto",
                                attributes={"box": res["box"]}
                            )
                            session.add(polygon_annotation)

                        image.is_annotated = True
                        successful += 1
                        await session.commit()

                    except Exception as e:
                        failed += 1
                        print(f"Error processing image {image_id}: {e}")

                    # Progress update
                    job.processed_items = idx + 1
                    await session.commit()
            
            elif mode == "tracking":
                # Video tracking logic
                prompts = parameters.get("prompts", [])
                if not prompts:
                    raise ValueError("Tracking mode requires initial prompts")
                
                if image_ids:
                    first_image = await session.get(Image, image_ids[0])
                    video_dir = Path(storage_service.storage_root) / Path(first_image.file_path).parent
                    
                    try:
                        # 1. Initialize video predictor state
                        sam_model.load_video(str(video_dir))
                        
                        # 2. Add prompts
                        for prompt in prompts:
                            frame_idx = prompt.get("frame_idx", 0)
                            obj_id = prompt.get("obj_id", 1)
                            
                            points = prompt.get("points")
                            labels = prompt.get("labels")
                            
                            # Convert to numpy arrays if provided
                            pt_np = np.array(points, dtype=np.float32) if points is not None else None
                            lbl_np = np.array(labels, dtype=np.int32) if labels is not None else None
                            
                            box = prompt.get("box")
                            box_np = np.array(box, dtype=np.float32) if box is not None else None
                            
                            sam_model.add_video_prompt(
                                frame_idx=frame_idx,
                                obj_id=obj_id,
                                points=pt_np,
                                labels=lbl_np,
                                box=box_np
                            )
                        
                        # 3. Propagate in video
                        start_frame = parameters.get("start_frame_idx", 0)
                        max_frames = parameters.get("max_frame_num_to_track")
                        
                        track_results = await asyncio.to_thread(
                            sam_model.propagate_in_video,
                            start_frame_idx=start_frame,
                            max_frame_num_to_track=max_frames
                        )
                        
                        # 4. Save results to DB
                        for res in track_results:
                            f_idx = res["frame_idx"]
                            if f_idx < len(image_ids):
                                img_id = image_ids[f_idx]
                                for obj in res["objects"]:
                                    annot = Annotation(
                                        image_id=img_id,
                                        type=AnnotationType.POLYGON,
                                        geometry={"points": obj["polygon"]},
                                        source="sam2_tracking",
                                        attributes={"obj_id": obj["obj_id"]}
                                    )
                                    session.add(annot)
                                
                                img = await session.get(Image, img_id)
                                img.is_annotated = True
                        
                        successful = len(image_ids)
                        await session.commit()
                        
                    finally:
                        # 5. Clean up VRAM
                        sam_model.reset_video_state()

            # Complete job
            job.status = AnalysisJobStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            job.results = {"successful": successful, "failed": failed}
            await session.commit()

            return {"status": "completed", "successful": successful, "failed": failed}

        except Exception as e:
            job.status = AnalysisJobStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            await session.commit()
            return {"status": "failed", "error": str(e)}
