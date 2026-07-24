import asyncio
import os
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
import numpy as np
import cv2
from pathlib import Path
from sqlalchemy import select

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
    # Re-init for every task because each task runs in its own event loop via asyncio.run
    sessionmanager.init_db()

    try:
        async with sessionmanager.session_factory() as session:
            job = await session.get(AnalysisJob, job_id)
            if not job:
                return {"error": "Job not found"}

            job.status = AnalysisJobStatus.RUNNING
            job.started_at = datetime.now(timezone.utc)
            job.celery_task_id = task.request.id
            job.total_items = len(image_ids)
            await session.commit()

            successful = 0
            failed = 0

            try:
                # Load SAM2.1
                sam_model_db = await session.get(MLModel, model_id)
                if not sam_model_db:
                    raise ValueError(f"Model {model_id} not found")

                import torch
                device = "cuda" if torch.cuda.is_available() else "cpu"
                sam_model = model_manager.load_sam2(
                    model_id,
                    sam_model_db.model_path,
                    device=device
                )

                mode = parameters.get("mode", "everything")  # "everything" or "tracking"

                if mode == "everything":
                    # Automatic mask generation for all images
                    for idx, image_id in enumerate(image_ids):
                        try:
                            image = await session.get(Image, image_id)
                            if not image:
                                failed += 1
                                continue

                            # Get local path (might need to download from S3 if configured)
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
                    # Video tracking logic with CHUNKING to prevent OOM
                    prompts = parameters.get("prompts", [])
                    if not prompts:
                        raise ValueError("Tracking mode requires initial prompts")
                    
                    if image_ids:
                        first_image = await session.get(Image, image_ids[0])
                        video_dir = Path(storage_service.storage_root) / Path(first_image.file_path).parent
                        
                        try:
                            # 1. Prepare video directory
                            job.current_action = "Подготовка к обработке"
                            await session.commit()
                            
                            # Get all images for this dataset to ensure proper sequence naming
                            images_query = select(Image).where(Image.dataset_id == first_image.dataset_id).order_by(Image.original_filename)
                            images_result = await session.execute(images_query)
                            all_dataset_images = list(images_result.scalars().all())
                            
                            # SAM2 expects numeric filenames (e.g. 00000.jpg)
                            # We create a temporary directory with symlinks to satisfy this
                            tracking_dir = Path(storage_service.storage_root) / "temp" / f"tracking_{job_id}"
                            tracking_dir.mkdir(parents=True, exist_ok=True)
                            
                            for i, img in enumerate(all_dataset_images):
                                src_path = await storage_service.get_image_full_path_local(img.file_path)
                                # Link as 000000.jpg, 000001.jpg ...
                                dst_path = tracking_dir / f"{i:06d}{Path(img.file_path).suffix}"
                                if not dst_path.exists():
                                    try:
                                        os.symlink(src_path.absolute(), dst_path)
                                    except OSError:
                                        # Fallback to copy if symlink fails
                                        import shutil
                                        shutil.copy2(src_path, dst_path)
                            
                            start_frame = parameters.get("start_frame_idx", 0)
                            max_frames = parameters.get("max_frame_num_to_track") or len(image_ids)
                            chunk_size = 400  
                            
                            current_start = start_frame
                            current_prompts = prompts
                            global_initial_prompts = prompts
                            total_processed = 0
                            
                            while total_processed < max_frames:
                                # Calculate how many frames to track in this chunk
                                frames_left = max_frames - total_processed
                                current_chunk_limit = min(chunk_size, frames_left)
                                
                                job.current_action = "Подготовка к обработке"
                                await session.commit()
                                
                                # Initialize state
                                sam_model.load_video(str(tracking_dir))
                                # 1. ALWAYS add initial global prompts (ANCHOR)
                                # This prevents model from drifting by keeping the original target context
                                for prompt in global_initial_prompts:
                                    mask = prompt.get("mask")
                                    if mask is not None:
                                        mask = np.array(mask, dtype=np.uint8)
                                        
                                    if "polygon" in prompt and mask is None and "box" not in prompt:
                                        # Create an exact binary mask for better tracking
                                        first_img_id = image_ids[0]
                                        first_img = await session.get(Image, first_img_id)
                                        
                                        if first_img and first_img.height and first_img.width:
                                            import cv2
                                            img_shape = (first_img.height, first_img.width)
                                            mask_array = np.zeros(img_shape, dtype=np.uint8)
                                            poly = np.array(prompt["polygon"], dtype=np.float32)
                                            cv2.fillPoly(mask_array, [poly.astype(np.int32)], 1)
                                            mask = mask_array
                                        else:
                                            # Fallback to bounding box
                                            poly = np.array(prompt["polygon"], dtype=np.float32)
                                            x_coords = poly[:, 0]
                                            y_coords = poly[:, 1]
                                            prompt["box"] = [float(x_coords.min()), float(y_coords.min()), float(x_coords.max()), float(y_coords.max())]
                                            prompt["points"] = None
                                            prompt["labels"] = None
                                            
                                    sam_model.add_video_prompt(
                                        prompt.get("frame_idx", 0),
                                        prompt.get("obj_id", 1),
                                        np.array(prompt["points"], dtype=np.float32) if prompt.get("points") is not None else None,
                                        np.array(prompt["labels"], dtype=np.int32) if prompt.get("labels") is not None else None,
                                        np.array(prompt["box"], dtype=np.float32) if prompt.get("box") is not None else None,
                                        mask
                                    )

                                # 2. Add current prompts (last mask from previous chunk) if it's not the first chunk
                                if total_processed > 0:
                                    for prompt in current_prompts:
                                        sam_model.add_video_prompt(
                                            prompt.get("frame_idx"),
                                            prompt.get("obj_id", 1),
                                            None,
                                            None,
                                            None,
                                            prompt.get("mask")
                                        )
                                
                                job.current_action = "Обработка изображений"
                                await session.commit()
                                
                                gen = sam_model.propagate_in_video_generator(
                                    start_frame_idx=start_frame,
                                    max_frame_num_to_track=None  # Track until the end
                                )
                                
                                total_processed = 0
                                while True:
                                    res = await asyncio.to_thread(lambda: next(gen, None))
                                    if res is None: break
                                    
                                    f_idx = res["frame_idx"]
                                    # SKIP SAVING for the very first frame of the whole job 
                                    # to protect user's manual work or initial interactive result
                                    if f_idx == start_frame and total_processed == 0:
                                        total_processed += 1
                                        continue

                                    if f_idx < len(image_ids):
                                        img_id = image_ids[f_idx]
                                        for obj in res["objects"]:
                                            # Skip empty annotations (lost objects)
                                            if not obj["polygon"] or len(obj["polygon"]) == 0:
                                                continue
                                                
                                            # Find label_id from initial prompts using obj_id
                                            label_id = next((p.get("label_id") for p in global_initial_prompts if p.get("obj_id") == obj["obj_id"]), None)
                                            
                                            # Save to DB
                                            annot = Annotation(
                                                image_id=img_id,
                                                label_id=label_id,
                                                type=AnnotationType.POLYGON,
                                                geometry={"points": obj["polygon"]},
                                                source="sam2_tracking",
                                                attributes={"obj_id": obj["obj_id"]}
                                            )
                                            session.add(annot)
                                            
                                            img = await session.get(Image, img_id)
                                            if img: img.is_annotated = True
                                    
                                    total_processed += 1
                                    job.processed_items = total_processed
                                    await session.commit()
                                    
                            successful = total_processed
                        finally:
                            sam_model.reset_video_state()

                # Complete job
                job.status = AnalysisJobStatus.COMPLETED
                job.completed_at = datetime.now(timezone.utc)
                job.results = {"successful": successful, "failed": failed}
                await session.commit()
                return {"status": "completed", "successful": successful, "failed": failed}

            except Exception as e:
                # Handle task-specific failure
                job.status = AnalysisJobStatus.FAILED
                job.error_message = str(e)
                job.completed_at = datetime.now(timezone.utc)
                await session.commit()
                return {"status": "failed", "error": str(e)}

    finally:
        # Crucial: Dispose engine and clear factory so the next task (with a new loop) starts fresh
        await sessionmanager.close()
