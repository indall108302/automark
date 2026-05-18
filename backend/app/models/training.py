import enum
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum as SQLEnum, Float
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from backend.app.db.base import Base

class TrainingStatus(str, enum.Enum):
    PENDING = "pending"
    EXPORTING = "exporting"
    TRAINING = "training"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TrainingJob(Base):
    """Job for training YOLO models."""
    __tablename__ = "training_jobs"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    
    status = Column(SQLEnum(TrainingStatus), default=TrainingStatus.PENDING, nullable=False, index=True)
    
    # Configuration
    model_name = Column(String(50), default="yolo11n-seg.pt")
    epochs = Column(Integer, default=10)
    imgsz = Column(Integer, default=640)
    batch_size = Column(Integer, default=16)
    
    # Progress
    progress = Column(Float, default=0.0)
    current_epoch = Column(Integer, default=0)
    
    # Results
    weights_path = Column(String(512), nullable=True) # .pt
    onnx_path = Column(String(512), nullable=True)   # .onnx
    metrics = Column(JSONB, nullable=True, default={})
    
    # Celery & Errors
    celery_task_id = Column(String(255), nullable=True, index=True)
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    dataset = relationship("Dataset")
