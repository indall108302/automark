from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from backend.app.db.base import Base


class ExportFormat(str, enum.Enum):
    """Supported export formats."""
    COCO = "coco"  # COCO JSON format
    YOLO = "yolo"  # YOLO txt format
    PASCAL_VOC = "pascal_voc"  # Pascal VOC XML format
    CSV = "csv"  # CSV format
    LABELME = "labelme"  # LabelMe JSON format


class ExportStatus(str, enum.Enum):
    """Export job status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ExportJob(Base):
    """Export job for datasets annotations."""
    __tablename__ = "export_jobs"

    id = Column(Integer, primary_key=True, index=True)

    # Job info
    format = Column(SQLEnum(ExportFormat), nullable=False, index=True)
    status = Column(SQLEnum(ExportStatus), default=ExportStatus.PENDING, nullable=False, index=True)

    # Related entities
    dataset_id = Column(Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=True, index=True)

    # Export parameters
    parameters = Column(JSONB, nullable=True, default={})
    # Example parameters:
    # {
    #   "include_images": true,
    #   "image_ids": [1, 2, 3],
    #   "label_ids": [1, 2],
    #   "annotation_types": ["bbox", "polygon"],
    #   "split": {"train": 0.8, "val": 0.1, "test": 0.1},
    #   "min_area": 100,
    #   "include_crowd": false
    # }

    # Results
    file_path = Column(String(512), nullable=True)  # Path to exported file/archive
    file_size = Column(Integer, nullable=True)  # File size in bytes

    # Statistics
    total_images = Column(Integer, default=0, nullable=False)
    total_annotations = Column(Integer, default=0, nullable=False)
    export_stats = Column(JSONB, nullable=True, default={})

    # Error handling
    error_message = Column(Text, nullable=True)

    # Celery task ID
    celery_task_id = Column(String(255), nullable=True, index=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    dataset = relationship("Dataset")
    task = relationship("Task")
