from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class AnalysisJobStatus(str, Enum):
    """Analysis job status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AutoAnnotateRequest(BaseModel):
    """Request for automatic annotation."""
    model_config = ConfigDict(protected_namespaces=())
    
    model_id: int = Field(..., description="ML model ID to use")
    dataset_id: Optional[int] = Field(None, description="Dataset to annotate (mutually exclusive with task_id)")
    task_id: Optional[int] = Field(None, description="Task to annotate (mutually exclusive with dataset_id)")
    image_ids: Optional[List[int]] = Field(None, description="Specific images to annotate (optional)")

    # Grounding DINO parameters
    text_prompt: str = Field(..., description="Text prompt for Grounding DINO (e.g., 'car . person . bicycle')")
    box_threshold: float = Field(0.35, ge=0.0, le=1.0, description="Box confidence threshold")
    text_threshold: float = Field(0.25, ge=0.0, le=1.0, description="Text confidence threshold")

    # SAM2 parameters
    use_sam: bool = Field(True, description="Use SAM2 for segmentation after detection")
    sam_model_id: Optional[int] = Field(None, description="SAM2 model ID (if different from detection model)")

    # Label mapping
    label_mapping: Optional[Dict[str, int]] = Field(
        None,
        description="Map detected class names to label IDs, e.g., {'car': 1, 'person': 2}"
    )

    # Post-processing
    save_bboxes: bool = Field(True, description="Save bounding boxes as annotations")
    save_masks: bool = Field(True, description="Save segmentation masks as annotations")
    min_mask_area: int = Field(100, description="Minimum mask area in pixels")


class AnalysisJobCreate(BaseModel):
    """Schema for creating analysis job."""
    model_config = ConfigDict(protected_namespaces=())
    
    job_type: str
    model_id: Optional[int] = None
    dataset_id: Optional[int] = None
    task_id: Optional[int] = None
    parameters: Dict[str, Any] = {}


class AnalysisJobResponse(BaseModel):
    """Schema for analysis job response."""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    
    id: int
    job_type: str
    status: AnalysisJobStatus
    model_id: Optional[int] = None
    dataset_id: Optional[int] = None
    task_id: Optional[int] = None
    parameters: Dict[str, Any]
    total_items: int
    processed_items: int
    successful_items: int
    failed_items: int
    results: Dict[str, Any]
    error_message: Optional[str] = None
    current_action: Optional[str] = None
    celery_task_id: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class AnalysisJobProgress(BaseModel):
    """Progress information for analysis job."""
    job_id: int
    status: AnalysisJobStatus
    progress_percentage: float
    processed_items: int
    total_items: int
    estimated_time_remaining: Optional[int] = None  # seconds
    current_action: Optional[str] = None
