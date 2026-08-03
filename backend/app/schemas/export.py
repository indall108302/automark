from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class ExportFormat(str, Enum):
    """Supported export formats."""
    COCO = "coco"
    YOLO = "yolo"
    PASCAL_VOC = "pascal_voc"
    CSV = "csv"
    LABELME = "labelme"


class ExportStatus(str, Enum):
    """Export job status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DatasetSplit(BaseModel):
    """Dataset split configuration."""
    train: float = Field(0.8, ge=0.0, le=1.0, description="Training set ratio")
    val: float = Field(0.1, ge=0.0, le=1.0, description="Validation set ratio")
    test: float = Field(0.1, ge=0.0, le=1.0, description="Test set ratio")


class ExportRequest(BaseModel):
    """Request to create export job."""
    format: ExportFormat
    dataset_id: int
    task_id: Optional[int] = None

    # Filtering options
    image_ids: Optional[List[int]] = Field(None, description="Specific images to export")
    label_ids: Optional[List[int]] = Field(None, description="Filter by label IDs")
    annotation_types: Optional[List[str]] = Field(None, description="Filter by annotation types")

    # Export options
    include_images: bool = Field(True, description="Include images in export archive")
    split: Optional[DatasetSplit] = Field(None, description="Train/val/test split configuration")
    min_area: Optional[int] = Field(None, description="Minimum annotation area in pixels")
    include_crowd: bool = Field(True, description="Include crowd/difficult annotations")
    save_empty_images: bool = Field(False, description="Include images without annotations")

    # Format-specific options
    yolo_class_names: Optional[Dict[int, str]] = Field(None, description="Label ID to class name mapping for YOLO")
    yolo_mode: Optional[str] = Field("segmentation", description="YOLO export mode (segmentation or bbox)")


class ExportJobResponse(BaseModel):
    """Response for export job."""
    id: int
    format: ExportFormat
    status: ExportStatus
    dataset_id: int
    task_id: Optional[int] = None
    parameters: Dict[str, Any]
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    total_images: int
    total_annotations: int
    export_stats: Dict[str, Any]
    error_message: Optional[str] = None
    celery_task_id: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ExportProgress(BaseModel):
    """Progress information for export job."""
    job_id: int
    status: ExportStatus
    progress_percentage: float
    processed_images: int
    total_images: int
