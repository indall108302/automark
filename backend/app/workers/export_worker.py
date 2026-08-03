import asyncio
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict
import json
import csv

from backend.app.workers.celery_app import celery_app
from backend.app.db.session import SessionManager
from backend.app.models.export import ExportJob, ExportStatus, ExportFormat
from backend.app.models.image import Image
from backend.app.models.annotation import Annotation
from backend.app.models.label import Label
from backend.app.models.dataset import Dataset
from backend.app.services.storage_service import StorageService
from backend.app.utils.export_converters import (
    COCOConverter,
    YOLOConverter,
    PascalVOCConverter,
    CSVConverter
)
from sqlalchemy import select
import random


@celery_app.task(bind=True, name="export.create_export")
def create_export_task(self, job_id: int):
    """Celery task for creating datasets export."""
    return asyncio.run(create_export_async(self, job_id))


async def create_export_async(task, job_id: int):
    """Async implementation of export creation."""

    session_manager = SessionManager()
    session_manager.init_db()

    async with session_manager.session_factory() as session:
        # Get export job
        job = await session.get(ExportJob, job_id)
        if not job:
            return {"error": "Job not found"}

        # Update job status
        job.status = ExportStatus.RUNNING
        job.started_at = datetime.now(timezone.utc)
        job.celery_task_id = task.request.id
        await session.commit()

        try:
            # Get datasets
            dataset = await session.get(Dataset, job.dataset_id)
            if not dataset:
                raise ValueError(f"Dataset {job.dataset_id} not found")

            # Get images
            images_query = select(Image).where(Image.dataset_id == job.dataset_id)

            # Filter by image IDs if specified
            params = job.parameters or {}
            if params.get("image_ids"):
                images_query = images_query.where(Image.id.in_(params["image_ids"]))

            result = await session.execute(images_query)
            images = list(result.scalars().all())

            if not images:
                raise ValueError("No images found for export")

            # Get labels
            labels_query = select(Label).where(Label.dataset_id == job.dataset_id)
            if params.get("label_ids"):
                labels_query = labels_query.where(Label.id.in_(params["label_ids"]))

            result = await session.execute(labels_query)
            labels = list(result.scalars().all())

            # Get annotations
            image_ids = [img.id for img in images]
            annotations_query = select(Annotation).where(Annotation.image_id.in_(image_ids))

            # Filter by annotation types
            if params.get("annotation_types"):
                annotations_query = annotations_query.where(
                    Annotation.type.in_(params["annotation_types"])
                )

            # Filter by labels
            if params.get("label_ids"):
                annotations_query = annotations_query.where(
                    Annotation.label_id.in_(params["label_ids"])
                )

            result = await session.execute(annotations_query)
            annotations = list(result.scalars().all())

            # Create export directory
            storage = StorageService()
            export_dir = Path(storage.storage_root) / "exports" / f"export_{job_id}"
            export_dir.mkdir(parents=True, exist_ok=True)

            # Split datasets if specified
            split_config = params.get("split")
            if split_config:
                images = await split_dataset(images, split_config)

            # Export based on format
            if job.format == ExportFormat.COCO:
                output_path = await export_coco(
                    export_dir, dataset, images, annotations, labels, params
                )
            elif job.format == ExportFormat.YOLO:
                output_path = await export_yolo(
                    export_dir, dataset, images, annotations, labels, params, storage
                )
            elif job.format == ExportFormat.PASCAL_VOC:
                output_path = await export_pascal_voc(
                    export_dir, dataset, images, annotations, labels, params, storage
                )
            elif job.format == ExportFormat.CSV:
                output_path = await export_csv(
                    export_dir, dataset, images, annotations, labels, params
                )
            else:
                raise ValueError(f"Unsupported format: {job.format}")

            # Update job with results
            job.status = ExportStatus.COMPLETED
            job.completed_at = datetime.now(timezone.utc)
            job.file_path = str(output_path.relative_to(storage.storage_root))
            job.file_size = output_path.stat().st_size
            job.total_images = len(images)
            job.total_annotations = len(annotations)
            job.export_stats = {
                "images": len(images),
                "annotations": len(annotations),
                "labels": len(labels)
            }
            await session.commit()

            return {
                "status": "completed",
                "file_path": job.file_path,
                "file_size": job.file_size
            }

        except Exception as e:
            job.status = ExportStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now(timezone.utc)
            await session.commit()

            return {"status": "failed", "error": str(e)}


async def split_dataset(images: List[Image], split_config: Dict) -> List[Image]:
    """Split images into train/val/test sets."""
    train_ratio = split_config.get("train", 0.8)
    val_ratio = split_config.get("val", 0.1)
    test_ratio = split_config.get("test", 0.1)

    # Shuffle images
    images_shuffled = images.copy()
    random.shuffle(images_shuffled)

    total = len(images_shuffled)
    train_end = int(total * train_ratio)
    val_end = train_end + int(total * val_ratio)

    # Assign split labels
    for i, img in enumerate(images_shuffled):
        if i < train_end:
            img.split = "train"
        elif i < val_end:
            img.split = "val"
        else:
            img.split = "test"

    return images_shuffled


async def export_coco(
        export_dir: Path,
        dataset: Dataset,
        images: List[Image],
        annotations: List[Annotation],
        labels: List[Label],
        params: Dict
) -> Path:
    """Export to COCO JSON format."""

    # Prepare data
    images_data = [
        {
            "id": img.id,
            "file_name": img.original_filename,
            "width": img.width,
            "height": img.height,
            "date_captured": img.created_at.isoformat() if img.created_at else ""
        }
        for img in images
    ]

    annotations_data = [
        {
            "id": ann.id,
            "image_id": ann.image_id,
            "label_id": ann.label_id,
            "type": ann.type.value,
            "geometry": ann.geometry,
            "iscrowd": ann.attributes.get("crowd", 0) if ann.attributes else 0
        }
        for ann in annotations
    ]

    labels_data = [
        {
            "id": label.id,
            "name": label.name,
            "supercategory": "object"
        }
        for label in labels
    ]

    dataset_info = {
        "name": dataset.name,
        "description": dataset.description or "",
        "author": "AutoMark"
    }

    # Convert to COCO format
    coco_data = COCOConverter.convert(images_data, annotations_data, labels_data, dataset_info)

    # Save JSON
    output_file = export_dir / "annotations.json"
    with open(output_file, "w") as f:
        json.dump(coco_data, f, indent=2)

    # Create ZIP archive
    zip_path = export_dir.parent / f"{export_dir.name}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        zipf.write(output_file, "annotations.json")

    return zip_path


async def export_yolo(
        export_dir: Path,
        dataset: Dataset,
        images: List[Image],
        annotations: List[Annotation],
        labels: List[Label],
        params: Dict,
        storage: StorageService
) -> Path:
    """Export to YOLO format."""

    # Create directory structure
    labels_dir = export_dir / "labels"
    labels_dir.mkdir(exist_ok=True)

    images_dir = None
    if params.get("include_images", True):
        images_dir = export_dir / "images"
        images_dir.mkdir(exist_ok=True)

    # Create label mapping
    label_id_to_class = {label.id: idx for idx, label in enumerate(labels)}
    class_names = [label.name for label in labels]

    # Group annotations by image
    image_annotations = {}
    for ann in annotations:
        if ann.image_id not in image_annotations:
            image_annotations[ann.image_id] = []
        image_annotations[ann.image_id].append(ann)

    # Process each image
    for img in images:
        # Create label file
        label_file = labels_dir / f"{Path(img.original_filename).stem}.txt"

        img_annotations = image_annotations.get(img.id, [])
        yolo_lines = []

        for ann in img_annotations:
            yolo_mode = params.get("yolo_mode", "segmentation")
            line = YOLOConverter.convert_annotation(
                {
                    "type": ann.type.value,
                    "geometry": ann.geometry,
                    "label_id": ann.label_id
                },
                img.width,
                img.height,
                label_id_to_class,
                yolo_mode=yolo_mode
            )
            if line:
                yolo_lines.append(line)

        with open(label_file, "w") as f:
            f.write("\n".join(yolo_lines))

        if images_dir:
            src_path = await storage.get_image_full_path_local(img.file_path)
            dst_path = images_dir / img.original_filename
            shutil.copy2(src_path, dst_path)

    # Create data.yaml
    yaml_content = YOLOConverter.create_yaml_config(class_names)
    with open(export_dir / "data.yaml", "w") as f:
        f.write(yaml_content)

    # Create ZIP archive
    zip_path = export_dir.parent / f"{export_dir.name}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        for file in export_dir.rglob("*"):
            if file.is_file():
                zipf.write(file, file.relative_to(export_dir))

    return zip_path


async def export_pascal_voc(
        export_dir: Path,
        dataset: Dataset,
        images: List[Image],
        annotations: List[Annotation],
        labels: List[Label],
        params: Dict,
        storage: StorageService
) -> Path:
    """Export to Pascal VOC XML format."""

    # Create directory structure
    annotations_dir = export_dir / "Annotations"
    annotations_dir.mkdir(exist_ok=True)

    images_dir = None
    if params.get("include_images", True):
        images_dir = export_dir / "JPEGImages"
        images_dir.mkdir(exist_ok=True)

    # Create label mapping
    label_id_to_name = {label.id: label.name for label in labels}

    # Group annotations by image
    image_annotations = {}
    for ann in annotations:
        if ann.image_id not in image_annotations:
            image_annotations[ann.image_id] = []
        image_annotations[ann.image_id].append(ann)

    # Process each image
    for img in images:
        # Create XML file
        xml_file = annotations_dir / f"{Path(img.original_filename).stem}.xml"

        img_annotations = image_annotations.get(img.id, [])
        annotations_data = [
            {
                "type": ann.type.value,
                "geometry": ann.geometry,
                "label_id": ann.label_id,
                "difficult": ann.attributes.get("difficult", 0) if ann.attributes else 0
            }
            for ann in img_annotations
        ]

        image_data = {
            "file_name": img.original_filename,
            "width": img.width,
            "height": img.height
        }

        xml_content = PascalVOCConverter.convert_image(
            image_data,
            annotations_data,
            label_id_to_name
        )

        with open(xml_file, "w") as f:
            f.write(xml_content)

        # Copy image if needed
        if images_dir:
            src_path = await storage.get_image_full_path_local(img.file_path)
            dst_path = images_dir / img.original_filename
            shutil.copy2(src_path, dst_path)

    # Create ZIP archive
    zip_path = export_dir.parent / f"{export_dir.name}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        for file in export_dir.rglob("*"):
            if file.is_file():
                zipf.write(file, file.relative_to(export_dir))

    return zip_path


async def export_csv(
        export_dir: Path,
        dataset: Dataset,
        images: List[Image],
        annotations: List[Annotation],
        labels: List[Label],
        params: Dict
) -> Path:
    """Export to CSV format."""

    # Prepare data
    images_data = [
        {
            "id": img.id,
            "file_name": img.original_filename,
            "width": img.width,
            "height": img.height
        }
        for img in images
    ]

    annotations_data = [
        {
            "id": ann.id,
            "image_id": ann.image_id,
            "label_id": ann.label_id,
            "type": ann.type.value,
            "geometry": ann.geometry,
            "confidence": ann.confidence
        }
        for ann in annotations
    ]

    labels_data = [
        {"id": label.id, "name": label.name}
        for label in labels
    ]

    # Convert to CSV
    rows = CSVConverter.convert(images_data, annotations_data, labels_data)

    # Save CSV
    output_file = export_dir / "annotations.csv"
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(rows)

    # Create ZIP archive
    zip_path = export_dir.parent / f"{export_dir.name}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        zipf.write(output_file, "annotations.csv")

    return zip_path
