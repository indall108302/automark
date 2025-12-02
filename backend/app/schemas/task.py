from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
from enum import Enum


class TaskStatus(str, Enum):
    """Task status workflow."""
    NEW = "new"
    IN_PROGRESS = "in_progress"
    REVIEW = "review"
    COMPLETED = "completed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class TaskPriority(str, Enum):
    """Task priority levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TaskBase(BaseModel):
    """Base task schema."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    priority: TaskPriority = TaskPriority.MEDIUM
    deadline: Optional[datetime] = None


class TaskCreate(TaskBase):
    """Schema for creating task."""
    dataset_id: int
    image_ids: Optional[List[int]] = None  # If None, use all datasets images


class TaskUpdate(BaseModel):
    """Schema for updating task."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    deadline: Optional[datetime] = None


class TaskResponse(TaskBase):
    """Schema for task response."""
    id: int
    dataset_id: int
    status: TaskStatus
    total_images: int
    annotated_images: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class TaskWithProgress(TaskResponse):
    """Task with progress percentage."""
    progress_percentage: float = 0.0
    assigned_users: List[int] = []


class TaskAssignmentCreate(BaseModel):
    """Schema for assigning task to user."""
    task_id: int
    user_id: int
    assigned_by: Optional[int] = None


class TaskAssignmentResponse(BaseModel):
    """Schema for task assignment response."""
    id: int
    task_id: int
    user_id: int
    assigned_at: datetime
    is_active: bool
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class TaskStatsResponse(BaseModel):
    """Statistics for a task."""
    task_id: int
    total_images: int
    annotated_images: int
    unannotated_images: int
    progress_percentage: float
    total_annotations: int
    annotations_by_type: dict
    annotations_by_label: dict
