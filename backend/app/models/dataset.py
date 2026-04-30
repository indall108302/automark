from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from backend.app.db.base import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Metadata for sequence handling
    is_sequence = Column(Boolean, default=False)  # True if images are from a video
    source_path = Column(String(512), nullable=True) # Path to original video if applicable
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    images = relationship("Image", back_populates="dataset", cascade="all, delete-orphan")
    labels = relationship("Label", back_populates="dataset", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="dataset", cascade="all, delete-orphan")
