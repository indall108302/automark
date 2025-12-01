from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class AnnotationType(str, Enum):
    """Types of annotations."""
    BBOX = "bbox"
    POLYGON = "polygon"
    KEYPOINTS = "keypoints"
    MASK = "mask"


# Geometry schemas

class BBoxGeometry(BaseModel):
    """Bounding box geometry (normalized or absolute coordinates)."""
    x: float = Field(..., description="Top-left X coordinate")
    y: float = Field(..., description="Top-left Y coordinate")
    width: float = Field(..., ge=0, description="Box width")
    height: float = Field(..., ge=0, description="Box height")

    @field_validator('width', 'height')
    @classmethod
    def validate_positive(cls, v):
        if v <= 0:
            raise ValueError("Width and height must be positive")
        return v


class PolygonGeometry(BaseModel):
    """Polygon geometry."""
    points: List[List[float]] = Field(..., description="List of [x, y] coordinates")

    @field_validator('points')
    @classmethod
    def validate_points(cls, v):
        if len(v) < 3:
            raise ValueError("Polygon must have at least 3 points")
        for point in v:
            if len(point) != 2:
                raise ValueError("Each point must have exactly 2 coordinates [x, y]")
        return v


class KeypointsGeometry(BaseModel):
    """Keypoints geometry."""
    keypoints: List[List[float]] = Field(..., description="List of [x, y, visibility] coordinates")
    skeleton: Optional[List[List[int]]] = Field(None, description="Skeleton connections [[kp1_idx, kp2_idx], ...]")

    @field_validator('keypoints')
    @classmethod
    def validate_keypoints(cls, v):
        for kp in v:
            if len(kp) not in [2, 3]:
                raise ValueError("Each keypoint must have 2 or 3 values [x, y] or [x, y, visibility]")
        return v


class MaskGeometry(BaseModel):
    """Segmentation mask geometry (RLE format)."""
    rle: Dict[str, Any] = Field(..., description="Run-length encoded mask")
    size: List[int] = Field(..., description="Image size [height, width]")

    @field_validator('size')
    @classmethod
    def validate_size(cls, v):
        if len(v) != 2:
            raise ValueError("Size must be [height, width]")
        return v


# Annotation schemas

class AnnotationBase(BaseModel):
    """Base annotation schema."""
    type: AnnotationType
    label_id: Optional[int] = None
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    attributes: Optional[Dict[str, Any]] = {}
    source: Optional[str] = "manual"
    notes: Optional[str] = None


class AnnotationCreate(AnnotationBase):
    """Schema for creating annotation."""
    image_id: int
    geometry: Dict[str, Any]  # Flexible geometry


class AnnotationUpdate(BaseModel):
    """Schema for updating annotation."""
    label_id: Optional[int] = None
    geometry: Optional[Dict[str, Any]] = None
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    attributes: Optional[Dict[str, Any]] = None
    notes: Optional[str] = None


class AnnotationResponse(AnnotationBase):
    """Schema for annotation response."""
    id: int
    image_id: int
    geometry: Dict[str, Any]
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


# Batch operations

class BatchAnnotationCreate(BaseModel):
    """Schema for batch annotation creation."""
    annotations: List[AnnotationCreate]


class BatchAnnotationResponse(BaseModel):
    """Response for batch annotation creation."""
    created: int
    failed: int
    annotation_ids: List[int]
    errors: List[str] = []
