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
from backend.app.models.annotation import Annotation, AnnotationType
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
            
            # Load model
            # Preference: User specified -seg -> use it. Otherwise, if dataset has polygons -> use -seg.
            if job.model_name and job.model_name.endswith("-seg.pt") or has_polygons:
                model_type = "yolo11n-seg.pt"
                print(f"DEBUG: Using YOLO11 Segmentation model because {'user requested' if job.model_name and job.model_name.endswith('-seg.pt') else 'dataset contains polygons'}")
            else:
                model_type = "yolo11n.pt"
                print("DEBUG: Using YOLO11 Detection model")
                
            model = YOLO(model_type)
            
            # Training parameters
            # YOLO26 often benefits from MuSGD optimizer if available in the latest ultralytics
            results = await asyncio.to_thread(
                lambda: model.train(
                    data=str(yaml_path.absolute()),
                    epochs=job.epochs,
                    imgsz=job.imgsz,
                    batch=job.batch_size,
                    device="0" if torch.cuda.is_available() else "cpu",
                    project=str(base_dir.absolute()),
                    name="weights",
                    workers=0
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

            # 6. Parse metrics
            metrics = {}
            run_dir = base_dir / "weights"
            results_csv = run_dir / "results.csv"
            if results_csv.exists():
                import csv
                try:
                    with open(results_csv, 'r', encoding='utf-8') as f:
                        reader = csv.reader(f)
                        headers = next(reader)
                        headers = [h.strip() for h in headers]
                        rows = list(reader)
                        if rows:
                            last_row = [r.strip() for r in rows[-1]]
                            for i, header in enumerate(headers):
                                if "mAP50" in header:
                                    # e.g., 'metrics/mAP50(B)', 'metrics/mAP50-95(B)'
                                    try:
                                        metrics[header] = float(last_row[i])
                                    except ValueError:
                                        pass
                except Exception as ex:
                    print(f"Error parsing results.csv: {ex}")
            
            # Check for charts and copy them to storage
            charts = []
            
            # Find all relevant images: results.png, confusion_matrix.png, and val_batch*_pred.jpg
            image_files = ["results.png", "confusion_matrix.png"]
            for img_path in run_dir.glob("val_batch*_pred.jpg"):
                image_files.append(img_path.name)
                
            for chart_name in image_files:
                chart_path = run_dir / chart_name
                if chart_path.exists():
                    final_chart_rel = f"models/job_{job_id}/{chart_name}"
                    shutil.copy2(chart_path, Path(storage.storage_root) / final_chart_rel)
                    charts.append(chart_name)
                    
            metrics["charts"] = charts
            
            from sqlalchemy.orm.attributes import flag_modified
            job.metrics = metrics
            flag_modified(job, "metrics")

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
        finally:
            # Free VRAM holding YOLO
            if 'model' in locals():
                del model
            # Crucial: Dispose engine
            await session_manager.close()
            
            # Clear CUDA cache if needed
            if torch.cuda.is_available():
                torch.cuda.empty_cache()



@celery_app.task(bind=True, name="training.run_auto_label")
def run_auto_label_task(self, job_id: int):
    """Celery task for Auto-Labeling via YOLO."""
    return asyncio.run(run_auto_label_async(self, job_id))

async def run_auto_label_async(task, job_id: int):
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
            # 0. Unload SAM2 to free VRAM for YOLO
            from backend.app.ml.model_manager import model_manager
            model_manager.clear_cache()
            
            # 1. Prepare Data for Training (same logic as normal training)
            dataset = await session.get(Dataset, job.dataset_id)
            base_dir = Path(storage.storage_root) / "training" / f"auto_job_{job_id}"
            data_dir = base_dir / "data"
            data_dir.mkdir(parents=True, exist_ok=True)
            
            for sub in ["train/images", "train/labels", "val/images", "val/labels"]:
                (data_dir / sub).mkdir(parents=True, exist_ok=True)

            labels_result = await session.execute(select(Label).where(Label.dataset_id == job.dataset_id))
            labels = list(labels_result.scalars().all())
            label_id_to_class = {label.id: idx for idx, label in enumerate(labels)}
            class_to_label_id = {idx: label.id for idx, label in enumerate(labels)}
            class_names = [label.name for label in labels]

            images_result = await session.execute(select(Image).where(Image.dataset_id == job.dataset_id))
            all_images = list(images_result.scalars().all())
            
            # Separate annotated vs unannotated
            annotated_images = []
            unannotated_images = []
            for img in all_images:
                annots_result = await session.execute(select(Annotation).where(Annotation.image_id == img.id))
                annots = annots_result.scalars().all()
                if annots:
                    annotated_images.append((img, annots))
                else:
                    unannotated_images.append(img)
                    
            if not annotated_images:
                raise ValueError("No annotated images found for training")

            import random
            random.shuffle(annotated_images)
            # Use all annotated for training, or split? Since it's few-shot, just use all for train, but YOLO requires a val set.
            # We can just duplicate a few for val.
            train_images = annotated_images
            val_images = annotated_images[:2] if len(annotated_images) >= 2 else annotated_images

            async def process_split(split_data, split_name):
                for img, annots in split_data:
                    src_path = await storage.get_image_full_path_local(img.file_path)
                    dst_img_path = data_dir / split_name / "images" / img.original_filename
                    shutil.copy2(src_path, dst_img_path)
                    
                    label_file = data_dir / split_name / "labels" / f"{Path(img.original_filename).stem}.txt"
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
            job.progress = 20.0
            await session.commit()

            if YOLO is None:
                raise ImportError("Ultralytics not installed in worker")

            # Determine if we need segmentation (any polygon)
            has_polygons = any(ann.type == "polygon" for _, annots in annotated_images for ann in annots)
            model_type = "yolo11n-seg.pt" if has_polygons else "yolo11n.pt"
                
            model = YOLO(model_type)
            
            # Train model
            epochs = job.epochs if job.epochs else 30
            await asyncio.to_thread(
                lambda: model.train(
                    data=str(yaml_path.absolute()),
                    epochs=epochs,
                    imgsz=job.imgsz if job.imgsz else 640,
                    batch=job.batch_size if job.batch_size else 8,
                    device="0" if torch.cuda.is_available() else "cpu",
                    project=str(base_dir.absolute()), workers=0,
                    name="weights"
                )
            )

            job.progress = 70.0
            await session.commit()
            
            # 4. Inference on Unannotated Images
            best_pt = base_dir / "weights" / "weights" / "best.pt"
            possible_pt = list(base_dir.rglob("best.pt"))
            if possible_pt:
                best_pt = possible_pt[0]
            
            if not best_pt.exists():
                raise Exception("Training failed to produce best.pt")
                
            infer_model = YOLO(best_pt)
            
            for idx, img in enumerate(unannotated_images):
                img_path = await storage.get_image_full_path_local(img.file_path)
                
                # Run inference
                results = await asyncio.to_thread(lambda: infer_model(img_path, conf=0.25))
                
                if results and len(results) > 0:
                    result = results[0]
                    boxes = result.boxes
                    masks = result.masks
                    
                    if boxes is not None:
                        for i in range(len(boxes)):
                            box = boxes[i]
                            cls_id = int(box.cls[0].item())
                            conf = float(box.conf[0].item())
                            
                            label_id = class_to_label_id.get(cls_id)
                            if label_id is None:
                                continue
                                
                            geometry = {}
                            ann_type = "bbox"
                            
                            if masks is not None and i < len(masks) and masks[i].xy:
                                polygon_points = masks[i].xy[0].tolist() # Nx2 array
                                # Save as nested points [[x, y], ...]
                                nested_poly = []
                                for point in polygon_points:
                                    nested_poly.append([float(point[0]), float(point[1])])
                                    
                                if len(nested_poly) >= 3: # At least 3 points
                                    geometry = {"points": nested_poly}
                                    ann_type = "polygon"
                                
                            if not geometry:
                                # Fallback to box
                                x1, y1, x2, y2 = box.xyxy[0].tolist()
                                geometry = {
                                    "x": float(x1),
                                    "y": float(y1),
                                    "width": float(x2 - x1),
                                    "height": float(y2 - y1)
                                }
                                
                            new_ann = Annotation(
                                image_id=img.id,
                                label_id=label_id,
                                type=AnnotationType(ann_type),  # "polygon" or "bbox"
                                geometry=geometry,
                                source="auto"
                            )
                            session.add(new_ann)
                            
                            # Mark image as annotated
                            if not img.is_annotated:
                                img.is_annotated = True
                            
                
                if idx % 10 == 0:
                    job.progress = 70.0 + (30.0 * idx / len(unannotated_images))
                    await session.commit()
            
            job.status = TrainingStatus.COMPLETED
            job.progress = 100.0
            job.completed_at = datetime.now(timezone.utc)
            await session.commit()
            
            # Clean up base_dir to save disk space
            # shutil.rmtree(base_dir, ignore_errors=True) # Commented out so user can inspect YOLO results
            
            return {"status": "success", "images_annotated": len(unannotated_images)}

        except Exception as e:
            import traceback
            error_trace = traceback.format_exc()
            print(f"Auto-labeling failed: {error_trace}")
            job.status = TrainingStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now(timezone.utc)
            await session.commit()
            return {"status": "failed", "error": str(e)}
        finally:
            # Free VRAM holding YOLO models
            if 'model' in locals():
                del model
            if 'infer_model' in locals():
                del infer_model
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
