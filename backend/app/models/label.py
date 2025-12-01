from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from backend.app.db.base import Base


class Label(Base):
    """Label/Category for annotations."""
    __tablename__ = "labels"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)

    # Label info
    name = Column(String(100), nullable=False)
    color = Column(String(7), nullable=True)  # Hex color code, e.g., #FF5733
    description = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    dataset = relationship("Dataset", back_populates="labels")
    annotations = relationship("Annotation", back_populates="label", cascade="all, delete-orphan")
