from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, Enum as SQLEnum, Float, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from backend.app.db.base import Base


class ModelType(str, enum.Enum):
    """Types of ML models."""
    DETECTION = "detection"  # Object detection (Grounding DINO)
    SEGMENTATION = "segmentation"  # Segmentation (SAM2)
    CLASSIFICATION = "classification"
    KEYPOINT = "keypoint"


class ModelFramework(str, enum.Enum):
    """ML frameworks."""
    PYTORCH = "pytorch"
    ONNX = "onnx"
    TENSORFLOW = "tensorflow"
    OPENVINO = "openvino"


class MLModel(Base):
    """ML Model metadata."""
    __tablename__ = "ml_models"

    id = Column(Integer, primary_key=True, index=True)

    # Model info
    name = Column(String(255), nullable=False, unique=True, index=True)
    display_name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    # Model type and framework
    model_type = Column(SQLEnum(ModelType), nullable=False, index=True)
    framework = Column(SQLEnum(ModelFramework), nullable=False)

    # File paths
    model_path = Column(String(512), nullable=False)  # Path to model weights
    config_path = Column(String(512), nullable=True)  # Path to config file

    # Model parameters
    input_size = Column(JSONB, nullable=True)  # {"width": 640, "height": 640}
    confidence_threshold = Column(Float, default=0.25, nullable=False)
    parameters = Column(JSONB, nullable=True, default={})  # Additional params

    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_default = Column(Boolean, default=False, nullable=False)

    # Metadata
    version = Column(String(50), nullable=True)
    author = Column(String(255), nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    analysis_jobs = relationship("AnalysisJob", back_populates="model")


class AnalysisJobStatus(str, enum.Enum):
    """Analysis job status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AnalysisJob(Base):
    """Background job for ML analysis."""
    __tablename__ = "analysis_jobs"

    id = Column(Integer, primary_key=True, index=True)

    # Job info
    job_type = Column(String(50), nullable=False)  # "auto_annotate", "batch_inference", etc.
    status = Column(SQLEnum(AnalysisJobStatus), default=AnalysisJobStatus.PENDING, nullable=False, index=True)

    # Related entities
    model_id = Column(Integer, ForeignKey("ml_models.id", ondelete="SET NULL"), nullable=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=True, index=True)

    # Job parameters (prompts, filters, etc.)
    parameters = Column(JSONB, nullable=True, default={})

    # Progress tracking
    total_items = Column(Integer, default=0, nullable=False)
    processed_items = Column(Integer, default=0, nullable=False)
    successful_items = Column(Integer, default=0, nullable=False)
    failed_items = Column(Integer, default=0, nullable=False)
    current_action = Column(String(255), nullable=True)  # e.g. "Loading frames", "Running SAM2"

    # Results
    results = Column(JSONB, nullable=True, default={})
    error_message = Column(Text, nullable=True)

    # Celery task ID (for tracking)
    celery_task_id = Column(String(255), nullable=True, index=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    model = relationship("MLModel", back_populates="analysis_jobs")
    dataset = relationship("Dataset")
    task = relationship("Task")
