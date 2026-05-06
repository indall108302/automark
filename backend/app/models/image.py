from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, BigInteger, Boolean, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from backend.app.db.base import Base


class Image(Base):
    __tablename__ = "images"
    __table_args__ = (UniqueConstraint('dataset_id', 'stored_filename', name='_dataset_image_uc'),)

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)

    # File info
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)  # Sequential or UUID name
    file_path = Column(String(512), nullable=False)  # Relative path from storage root
    file_size = Column(BigInteger, nullable=False)  # Size in bytes

    # Image metadata
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    format = Column(String(10), nullable=True)  # JPEG, PNG, etc.
    color_mode = Column(String(10), nullable=True)  # RGB, RGBA, L, etc.

    # Status
    is_annotated = Column(Boolean, default=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    dataset = relationship("Dataset", back_populates="images")
    annotations = relationship("Annotation", back_populates="image", cascade="all, delete-orphan") 
