from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from backend.app.db.base import Base


class AnnotationType(str, enum.Enum):
    """Types of annotations."""
    BBOX = "bbox"  # Bounding box
    POLYGON = "polygon"  # Polygon segmentation
    KEYPOINTS = "keypoints"  # Keypoint detection
    MASK = "mask"  # Segmentation mask (RLE or binary)


class Annotation(Base):
    """Annotation for images."""
    __tablename__ = "annotations"

    id = Column(Integer, primary_key=True, index=True)
    image_id = Column(Integer, ForeignKey("images.id", ondelete="CASCADE"), nullable=False, index=True)
    label_id = Column(Integer, ForeignKey("labels.id", ondelete="SET NULL"), nullable=True, index=True)

    # Annotation type
    type = Column(SQLEnum(AnnotationType), nullable=False, index=True)

    # Geometry data (flexible JSON storage)
    # For BBOX: {"x": float, "y": float, "width": float, "height": float}
    # For POLYGON: {"points": [[x1, y1], [x2, y2], ...]}
    # For KEYPOINTS: {"keypoints": [[x1, y1, v1], [x2, y2, v2], ...], "skeleton": [...]}
    # For MASK: {"rle": {...}, "size": [height, width]}
    geometry = Column(JSONB, nullable=False)

    # Confidence score (for auto-annotations)
    confidence = Column(Float, nullable=True)

    # Additional attributes (flexible storage)
    # Example: {"occluded": true, "truncated": false, "difficult": false}
    attributes = Column(JSONB, nullable=True, default={})

    # Metadata
    source = Column(String(50), nullable=True)  # "manual", "auto", "model_name"
    notes = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    image = relationship("Image", back_populates="annotations")
    label = relationship("Label", back_populates="annotations")
