from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class LabelBase(BaseModel):
    """Base label schema."""
    name: str = Field(..., min_length=1, max_length=100)
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$', description="Hex color code")
    description: Optional[str] = None


class LabelCreate(LabelBase):
    """Schema for creating label."""
    dataset_id: int


class LabelUpdate(BaseModel):
    """Schema for updating label."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')
    description: Optional[str] = None


class LabelResponse(LabelBase):
    """Schema for label response."""
    id: int
    dataset_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class LabelWithStats(LabelResponse):
    """Label with annotation statistics."""
    annotation_count: int = 0
