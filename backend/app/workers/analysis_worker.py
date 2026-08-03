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
from backend.app.models.label import Label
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
                is_yolo = sam_model_db.parameters.get("is_yolo", False) if sam_model_db.parameters else False
                
                if not is_yolo:
                    sam_model = model_manager.load_sam2(
                        model_id,
                        sam_model_db.model_path,
                        device=device
                    )
                else:
                    sam_model = None

                mode = parameters.get("mode", "everything")  # "everything" or "tracking"

                if mode == "everything":
                    if is_yolo:
                        from ultralytics import YOLO
                        yolo_model = YOLO(sam_model_db.model_path)
                        dataset_id = parameters.get("dataset_id")
                        if not dataset_id and image_ids:
                            first_image = await session.get(Image, image_ids[0])
                            dataset_id = first_image.dataset_id if first_image else None
                        name_to_label_id = {}
                        if dataset_id:
                            labels_result = await session.execute(select(Label).where(Label.dataset_id == dataset_id))
                            db_labels = list(labels_result.scalars().all())
                            for idx_y, name_y in yolo_model.names.items():
                                matched = next((l for l in db_labels if l.name.lower() == name_y.lower()), None)
                                if matched:
                                    name_to_label_id[idx_y] = matched.id
                                    
                    # Automatic mask generation for all images
                    for idx, image_id in enumerate(image_ids):
                        try:
                            image = await session.get(Image, image_id)
                            if not image:
                                failed += 1
                                continue

                            # Get local path (might need to download from S3 if configured)
                            image_path = await storage_service.get_image_full_path_local(image.file_path)
                            
                            # Clear previous auto-annotations for this image to prevent duplicates
                            from sqlalchemy import delete
                            await session.execute(
                                delete(Annotation).where(
                                    Annotation.image_id == image_id,
                                    Annotation.source.in_(["sam2_auto", "yolo_auto"])
                                )
                            )
                            await session.commit()
                            
                            if is_yolo:
                                import asyncio
                                results = await asyncio.to_thread(lambda: yolo_model(str(image_path), conf=sam_model_db.confidence_threshold))
                                if results and len(results) > 0:
                                    res = results[0]
                                    if res.boxes is not None:
                                        for i in range(len(res.boxes)):
                                            box = res.boxes[i]
                                            cls_id = int(box.cls[0].item())
                                            conf = float(box.conf[0].item())
                                            
                                            label_id = name_to_label_id.get(cls_id)
                                            if not label_id:
                                                continue
                                                
                                            geometry = {}
                                            ann_type = AnnotationType.BBOX
                                            
                                            if res.masks is not None and i < len(res.masks) and res.masks[i].xy:
                                                poly = res.masks[i].xy[0].tolist()
                                                if len(poly) >= 3:
                                                    geometry = {"points": [[float(p[0]), float(p[1])] for p in poly]}
                                                    ann_type = AnnotationType.POLYGON
                                                    
                                            if not geometry:
                                                x1, y1, x2, y2 = box.xyxy[0].tolist()
                                                geometry = {
                                                    "x": float(x1), "y": float(y1),
                                                    "width": float(x2-x1), "height": float(y2-y1)
                                                }
                                                
                                            new_ann = Annotation(
                                                image_id=image_id,
                                                label_id=label_id,
                                                type=ann_type,
                                                geometry=geometry,
                                                confidence=conf,
                                                source="yolo_auto"
                                            )
                                            session.add(new_ann)
                            else:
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
                    # Video tracking logic with DYNAMIC CHUNKING and CONTEXT CARRYOVER
                    prompts = parameters.get("prompts", [])
                    if not prompts:
                        raise ValueError("Tracking mode requires initial prompts")
                    
                    if image_ids:
                        first_image = await session.get(Image, image_ids[0])
                        
                        try:
                            job.current_action = "Подготовка к трекингу"
                            await session.commit()
                            
                            start_frame = parameters.get("start_frame_idx", 0)
                            max_frames = parameters.get("max_frame_num_to_track") or (len(image_ids) - start_frame)
                            chunk_size = 20  # Safe chunk size for RTX cards
                            
                            # Clear existing tracking annotations for the target labels in the subsequent frames
                            label_ids = [p.get("label_id") for p in prompts if p.get("label_id") is not None]
                            if label_ids and max_frames > 0:
                                target_image_ids = image_ids[start_frame+1:start_frame+max_frames]
                                if target_image_ids:
                                    from sqlalchemy import delete
                                    await session.execute(
                                        delete(Annotation).where(
                                            Annotation.image_id.in_(target_image_ids),
                                            Annotation.label_id.in_(label_ids),
                                            Annotation.source == "sam2_tracking"
                                        )
                                    )
                                    await session.commit()

                            # Context Carryover: Resolve prompts that were placed before start_frame
                            global_initial_prompts = []
                            for p in prompts:
                                p_frame = p.get("frame_idx", 0)
                                if p_frame < start_frame:
                                    # Fetch existing annotation from DB at start_frame for this label_id
                                    label_id = p.get("label_id")
                                    if label_id:
                                        target_image_id = image_ids[start_frame]
                                        query = select(Annotation).where(
                                            Annotation.image_id == target_image_id,
                                            Annotation.label_id == label_id,
                                            Annotation.type == AnnotationType.POLYGON
                                        ).order_by(Annotation.id.desc())
                                        res = await session.execute(query)
                                        db_ann = res.scalars().first()
                                        if db_ann and "points" in db_ann.geometry:
                                            # We found it! Convert to mask prompt at start_frame
                                            new_p = p.copy()
                                            new_p["frame_idx"] = start_frame
                                            new_p["polygon"] = db_ann.geometry["points"]
                                            if "points" in new_p: del new_p["points"]
                                            if "box" in new_p: del new_p["box"]
                                            if "labels" in new_p: del new_p["labels"]
                                            global_initial_prompts.append(new_p)
                                else:
                                    global_initial_prompts.append(p)
                            
                            current_start = start_frame
                            total_processed = 0
                            missing_counts = {}  # Tracks consecutive missing frames per obj_id
                            last_masks = {} # obj_id -> mask
                            
                            while total_processed < max_frames:
                                # Calculate how many frames to track in this chunk
                                frames_left = max_frames - total_processed
                                current_chunk_limit = min(chunk_size, frames_left)
                                
                                job.current_action = f"Обработка кадров {current_start} - {current_start + current_chunk_limit}"
                                await session.commit()
                                
                                # Create isolated tracking dir for this chunk to prevent full dataset loading
                                tracking_dir = Path(storage_service.storage_root) / "temp" / f"tracking_{job_id}_{current_start}"
                                tracking_dir.mkdir(parents=True, exist_ok=True)
                                
                                for i in range(current_chunk_limit):
                                    img_id = image_ids[current_start + i]
                                    img = await session.get(Image, img_id)
                                    src_path = await storage_service.get_image_full_path_local(img.file_path)
                                    dst_path = tracking_dir / f"{i:06d}{Path(img.file_path).suffix}"
                                    if not dst_path.exists():
                                        try:
                                            os.symlink(src_path.absolute(), dst_path)
                                        except OSError:
                                            import shutil
                                            shutil.copy2(src_path, dst_path)
                                            
                                # Initialize state (loads ONLY chunk frames into RAM/CPU)
                                sam_model.load_video(str(tracking_dir))
                                    
                                # ADD PROMPTS
                                has_prompts = False
                                
                                # If it's a subsequent chunk, carry over the last masks
                                if current_start > start_frame:
                                    for obj_id, mask in last_masks.items():
                                        sam_model.add_video_prompt(
                                            0, obj_id, mask=mask
                                        )
                                        has_prompts = True

                                # Add manual/DB prompts falling in this chunk
                                for prompt in global_initial_prompts:
                                    p_frame = prompt.get("frame_idx", 0)
                                    if current_start <= p_frame < current_start + current_chunk_limit:
                                        local_frame = p_frame - current_start
                                        
                                        mask = prompt.get("mask")
                                        if mask is not None:
                                            mask = np.array(mask, dtype=np.uint8)
                                            
                                        if "polygon" in prompt and mask is None and "box" not in prompt:
                                            # Create an exact binary mask for better tracking
                                            first_img_id = image_ids[current_start]
                                            first_img = await session.get(Image, first_img_id)
                                            if first_img and first_img.height and first_img.width:
                                                import cv2
                                                img_shape = (first_img.height, first_img.width)
                                                mask_array = np.zeros(img_shape, dtype=np.uint8)
                                                poly = np.array(prompt["polygon"], dtype=np.float32)
                                                cv2.fillPoly(mask_array, [poly.astype(np.int32)], 1)
                                                mask = mask_array
                                                
                                        pts = prompt.get("points")
                                        points_arr = np.array(pts, dtype=np.float32) if pts and len(pts) > 0 else None
                                        lbls = prompt.get("labels")
                                        labels_arr = np.array(lbls, dtype=np.int32) if lbls and len(lbls) > 0 else None
                                        bx = prompt.get("box")
                                        box_arr = np.array(bx, dtype=np.float32) if bx and len(bx) > 0 else None

                                        sam_model.add_video_prompt(
                                            local_frame,
                                            prompt.get("obj_id", 1),
                                            points_arr,
                                            labels_arr,
                                            box_arr,
                                            mask
                                        )
                                        has_prompts = True
                                        
                                if not has_prompts:
                                    total_processed += current_chunk_limit
                                    current_start += current_chunk_limit
                                    job.processed_items = total_processed
                                    await session.commit()
                                    
                                    sam_model.reset_video_state()
                                    import shutil
                                    shutil.rmtree(tracking_dir, ignore_errors=True)
                                    continue

                                # Propagate chunk
                                gen = sam_model.propagate_in_video_generator(
                                    start_frame_idx=0,
                                    max_frame_num_to_track=current_chunk_limit
                                )
                                
                                while True:
                                    res = next(gen, None)
                                    if res is None: break
                                    
                                    # Map back to global frame index
                                    f_idx = res["frame_idx"] + current_start
                                    
                                    # SKIP SAVING for the very first frame of the whole job 
                                    if f_idx == start_frame and total_processed == 0:
                                        total_processed += 1
                                        continue

                                    if f_idx < len(image_ids):
                                        img_id = image_ids[f_idx]
                                        for obj in res["objects"]:
                                            obj_id = obj["obj_id"]
                                            
                                            # If already dropped permanently, skip
                                            if missing_counts.get(obj_id, 0) >= 3:
                                                if obj_id in last_masks:
                                                    del last_masks[obj_id]
                                                continue
                                                
                                            # Skip empty annotations and increment missing count
                                            if not obj["polygon"] or len(obj["polygon"]) == 0:
                                                missing_counts[obj_id] = missing_counts.get(obj_id, 0) + 1
                                                if missing_counts[obj_id] >= 3 and obj_id in last_masks:
                                                    del last_masks[obj_id]
                                                continue
                                                
                                            missing_counts[obj_id] = 0
                                                
                                            # Store last mask for next chunk
                                            last_masks[obj_id] = obj["mask"]
                                            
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
                                
                                current_start += current_chunk_limit
                                
                                # Explicitly delete generator and run GC to prevent VRAM leaks
                                del gen
                                import gc
                                gc.collect()
                                
                                sam_model.reset_video_state()
                                    
                            successful = total_processed
                        finally:
                            sam_model.reset_video_state()
                            import shutil
                            shutil.rmtree(tracking_dir, ignore_errors=True)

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
