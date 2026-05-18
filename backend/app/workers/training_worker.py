import asyncio
import os
import shutil
import yaml
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any
import torch

from backend.app.workers.celery_app import celery_app
from backend.app.db.session import SessionManager
from backend.app.models.training import TrainingJob, TrainingStatus
from backend.app.models.image import Image
from backend.app.models.annotation import Annotation
from backend.app.models.label import Label
from backend.app.models.dataset import Dataset
from backend.app.services.storage_service import StorageService
from backend.app.utils.export_converters import YOLOConverter
from sqlalchemy import select

try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None

@celery_app.task(bind=True, name="training.run_training")
def run_training_task(self, job_id: int):
    """Celery task for training YOLO model."""
    return asyncio.run(run_training_async(self, job_id))

async def run_training_async(task, job_id: int):
    """Async implementation of YOLO training."""
    session_manager = SessionManager()
    session_manager.init_db()
    storage = StorageService()

    async with session_manager.session_factory() as session:
        job = await session.get(TrainingJob, job_id)
        if not job:
            return {"error": "Job not found"}

        job.status = TrainingStatus.EXPORTING
        job.started_at = datetime.now(timezone.utc)
        job.celery_task_id = task.request.id
        await session.commit()

        try:
            # 1. Prepare Data for Training
            dataset = await session.get(Dataset, job.dataset_id)
            
            # Create training directory
            base_dir = Path(storage.storage_root) / "training" / f"job_{job_id}"
            data_dir = base_dir / "data"
            data_dir.mkdir(parents=True, exist_ok=True)
            
            for sub in ["train/images", "train/labels", "val/images", "val/labels"]:
                (data_dir / sub).mkdir(parents=True, exist_ok=True)

            # Get labels and images
            labels_result = await session.execute(select(Label).where(Label.dataset_id == job.dataset_id))
            labels = list(labels_result.scalars().all())
            label_id_to_class = {label.id: idx for idx, label in enumerate(labels)}
            class_names = [label.name for label in labels]

            images_result = await session.execute(select(Image).where(Image.dataset_id == job.dataset_id))
            images = list(images_result.scalars().all())
            
            import random
            random.shuffle(images)
            split_idx = int(len(images) * 0.8)
            train_images = images[:split_idx]
            val_images = images[split_idx:]

            async def process_split(split_images, split_name):
                for img in split_images:
                    # Copy image
                    src_path = await storage.get_image_full_path_local(img.file_path)
                    dst_img_path = data_dir / split_name / "images" / img.original_filename
                    shutil.copy2(src_path, dst_img_path)
                    
                    # Create label
                    label_file = data_dir / split_name / "labels" / f"{Path(img.original_filename).stem}.txt"
                    annots_result = await session.execute(
                        select(Annotation).where(Annotation.image_id == img.id)
                    )
                    annots = annots_result.scalars().all()
                    
                    yolo_lines = []
                    for ann in annots:
                        line = YOLOConverter.convert_annotation(
                            {"type": ann.type.value, "geometry": ann.geometry, "label_id": ann.label_id},
                            img.width, img.height, label_id_to_class
                        )
                        if line:
                            yolo_lines.append(line)
                    
                    with open(label_file, "w") as f:
                        f.write("\n".join(yolo_lines))

            await process_split(train_images, "train")
            await process_split(val_images, "val")

            # 2. Create data.yaml
            data_yaml = {
                "path": str(data_dir.absolute()),
                "train": "train/images",
                "val": "val/images",
                "names": {i: name for i, name in enumerate(class_names)}
            }
            yaml_path = base_dir / "data.yaml"
            with open(yaml_path, "w") as f:
                yaml.dump(data_yaml, f)

            # 3. Start Training
            job.status = TrainingStatus.TRAINING
            await session.commit()

            if YOLO is None:
                raise ImportError("Ultralytics not installed in worker")

            # Check if we have any polygons to decide between detection and segmentation
            poly_check = await session.execute(
                select(Annotation.id)
                .join(Image, Image.id == Annotation.image_id)
                .where(Image.dataset_id == job.dataset_id)
                .where(Annotation.type == "polygon")
                .limit(1)
            )
            has_polygons = poly_check.scalar() is not None
            
            # Load model (YOLO26 for NMS-free, high-speed inference)
            # Preference: User specified -seg -> use it. Otherwise, if dataset has polygons -> use -seg.
            if job.model_name.endswith("-seg.pt") or has_polygons:
                model_type = "yolo26n-seg.pt"
                print(f"DEBUG: Using YOLO26 Segmentation model because {'user requested' if job.model_name.endswith('-seg.pt') else 'dataset contains polygons'}")
            else:
                model_type = "yolo26n.pt"
                print("DEBUG: Using YOLO26 Detection model (NMS-free)")
                
            model = YOLO(model_type)
            
            # Training parameters
            # YOLO26 often benefits from MuSGD optimizer if available in the latest ultralytics
            results = await asyncio.to_thread(
                lambda: model.train(
                    data=str(yaml_path),
                    epochs=job.epochs,
                    imgsz=job.imgsz,
                    batch=job.batch_size,
                    device="0" if torch.cuda.is_available() else "cpu",
                    project=str(base_dir),
                    name="weights"
                )
            )

            # 4. Export to ONNX
            job.current_epoch = job.epochs
            job.progress = 90.0
            await session.commit()
            
            onnx_file = await asyncio.to_thread(lambda: model.export(format="onnx"))
            
            # 5. Save Results
            best_pt = base_dir / "weights" / "weights" / "best.pt"
            # The structure might vary depending on ultralytics version, let's find it
            possible_pt = list(base_dir.rglob("best.pt"))
            if possible_pt:
                best_pt = possible_pt[0]
                
            possible_onnx = list(base_dir.rglob("*.onnx"))
            if possible_onnx:
                onnx_path = possible_onnx[0]
            else:
                onnx_path = None

            # Move results to storage
            final_pt_rel = f"models/job_{job_id}/best.pt"
            final_onnx_rel = f"models/job_{job_id}/best.onnx"
            
            (Path(storage.storage_root) / f"models/job_{job_id}").mkdir(parents=True, exist_ok=True)
            
            if best_pt.exists():
                shutil.copy2(best_pt, Path(storage.storage_root) / final_pt_rel)
                job.weights_path = final_pt_rel
            
            if onnx_path and onnx_path.exists():
                shutil.copy2(onnx_path, Path(storage.storage_root) / final_onnx_rel)
                job.onnx_path = final_onnx_rel

            job.status = TrainingStatus.COMPLETED
            job.progress = 100.0
            job.completed_at = datetime.now(timezone.utc)
            await session.commit()

            return {"status": "success", "onnx": final_onnx_rel}

        except Exception as e:
            import traceback
            error_trace = traceback.format_exc()
            print(f"Training failed: {error_trace}")
            job.status = TrainingStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now(timezone.utc)
            await session.commit()
            return {"status": "failed", "error": str(e)}
