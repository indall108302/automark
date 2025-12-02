from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from backend.app.db.base import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    images = relationship("Image", back_populates="datasets", cascade="all, delete-orphan")
    labels = relationship("Label", back_populates="datasets", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="datasets", cascade="all, delete-orphan")
