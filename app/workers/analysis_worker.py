import asyncio
from datetime import datetime
from typing import List, Dict, Any
import numpy as np

from app.workers.celery_app import celery_app
from app.db.session import SessionManager
from app.models.ml_model import AnalysisJob, AnalysisJobStatus, MLModel
from app.models.image import Image
from app.models.annotation import Annotation, AnnotationType
from app.repositories.image import ImageRepository
from app.services.storage_service import StorageService
from app.ml.model_manager import model_manager
from sqlalchemy import select


@celery_app.task(bind=True, name="analysis.auto_annotate")
def auto_annotate_task(
        self,
        job_id: int,
        model_id: int,
        image_ids: List[int],
        parameters: Dict[str, Any]
):
    """
    Celery task for automatic annotation using Grounding DINO + SAM2.

    Args:
        job_id: Analysis job ID
        model_id: Grounding DINO model ID
        image_ids: List of image IDs to process
        parameters: Task parameters (prompts, thresholds, etc.)
    """
    # Run async code in sync context
    return asyncio.run(auto_annotate_async(self, job_id, model_id, image_ids, parameters))


async def auto_annotate_async(
        task,
        job_id: int,
        model_id: int,
        image_ids: List[int],
        parameters: Dict[str, Any]
):
    """Async implementation of auto-annotation."""

    # Initialize DB session
    session_manager = SessionManager()
    session_manager.init_db()

    async with session_manager.session_factory() as session:
        # Update job status
        job = await session.get(AnalysisJob, job_id)
        if not job:
            return {"error": "Job not found"}

        job.status = AnalysisJobStatus.RUNNING
        job.started_at = datetime.utcnow()
        job.celery_task_id = task.request.id
        job.total_items = len(image_ids)
        await session.commit()

        try:
            # Load models
            gdino_model_db = await session.get(MLModel, model_id)
            if not gdino_model_db:
                raise ValueError(f"Model {model_id} not found")

            # Load Grounding DINO
            gdino_model = model_manager.load_grounding_dino(
                model_id,
                gdino_model_db.config_path,
                gdino_model_db.model_path,
                device="cuda"
            )

            # Load SAM2 if needed
            sam_model = None
            if parameters.get("use_sam", True):
                sam_model_id = parameters.get("sam_model_id", model_id)
                sam_model_db = await session.get(MLModel, sam_model_id)
                if sam_model_db:
                    sam_model = model_manager.load_sam2(
                        sam_model_id,
                        sam_model_db.model_path,
                        device="cuda"
                    )

            # Get parameters
            text_prompt = parameters.get("text_prompt", "")
            box_threshold = parameters.get("box_threshold", 0.35)
            text_threshold = parameters.get("text_threshold", 0.25)
            label_mapping = parameters.get("label_mapping", {})
            save_bboxes = parameters.get("save_bboxes", True)
            save_masks = parameters.get("save_masks", True)
            min_mask_area = parameters.get("min_mask_area", 100)

            storage = StorageService()
            successful = 0
            failed = 0

            # Process each image
            for idx, image_id in enumerate(image_ids):
                try:
                    # Get image
                    image = await session.get(Image, image_id)
                    if not image:
                        failed += 1
                        continue

                    # Get full image path
                    image_path = storage.get_image_full_path(image.file_path)

                    # Run Grounding DINO
                    detections = gdino_model.predict(
                        str(image_path),
                        text_prompt,
                        box_threshold,
                        text_threshold
                    )

                    boxes = detections["boxes"]
                    confidences = detections["confidences"]
                    labels = detections["labels"]

                    # Process each detection
                    for box, conf, label_text in zip(boxes, confidences, labels):
                        # Map label text to label_id
                        label_id = label_mapping.get(label_text)

                        # Save bounding box
                        if save_bboxes:
                            x1, y1, x2, y2 = box
                            bbox_annotation = Annotation(
                                image_id=image_id,
                                label_id=label_id,
                                type=AnnotationType.BBOX,
                                geometry={
                                    "x": float(x1),
                                    "y": float(y1),
                                    "width": float(x2 - x1),
                                    "height": float(y2 - y1)
                                },
                                confidence=float(conf),
                                source="grounding_dino",
                                attributes={"text_prompt": label_text}
                            )
                            session.add(bbox_annotation)

                        # Run SAM2 for segmentation
                        if save_masks and sam_model:
                            masks = sam_model.predict_from_boxes(
                                str(image_path),
                                np.array([box])
                            )

                            if masks and masks[0]["mask"] is not None:
                                mask = masks[0]["mask"]

                                # Check mask area
                                mask_area = np.sum(mask)
                                if mask_area >= min_mask_area:
                                    # Convert to polygon
                                    polygon_points = sam_model.mask_to_polygon(mask)

                                    if len(polygon_points) >= 3:
                                        polygon_annotation = Annotation(
                                            image_id=image_id,
                                            label_id=label_id,
                                            type=AnnotationType.POLYGON,
                                            geometry={"points": polygon_points},
                                            confidence=float(masks[0]["score"]),
                                            source="sam2",
                                            attributes={
                                                "from_detection": True,
                                                "text_prompt": label_text,
                                                "mask_area": int(mask_area)
                                            }
                                        )
                                        session.add(polygon_annotation)

                    # Mark image as annotated
                    image.is_annotated = True

                    successful += 1
                    await session.commit()

                except Exception as e:
                    failed += 1
                    print(f"Error processing image {image_id}: {e}")

                # Update progress
                job.processed_items = idx + 1
                job.successful_items = successful
                job.failed_items = failed
                await session.commit()

                # Update Celery task progress
                task.update_state(
                    state='PROGRESS',
                    meta={
                        'current': idx + 1,
                        'total': len(image_ids),
                        'successful': successful,
                        'failed': failed
                    }
                )

            # Complete job
            job.status = AnalysisJobStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            job.results = {
                "total_images": len(image_ids),
                "successful": successful,
                "failed": failed
            }
            await session.commit()

            return {
                "status": "completed",
                "total": len(image_ids),
                "successful": successful,
                "failed": failed
            }

        except Exception as e:
            # Mark job as failed
            job.status = AnalysisJobStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            await session.commit()

            return {"status": "failed", "error": str(e)}
