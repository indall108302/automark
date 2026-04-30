from sqlalchemy import Column, Integer, String, DateTime, Boolean, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from backend.app.db.base import Base


class UserRole(str, enum.Enum):
    """User roles."""
    ADMIN = "admin"
    MANAGER = "manager"
    ANNOTATOR = "annotator"
    REVIEWER = "reviewer"


class User(Base):
    """User model for task assignments."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    # User info
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=True)

    # Role and status
    role = Column(SQLEnum(UserRole), default=UserRole.ANNOTATOR, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    # Password hash (for future authentication)
    hashed_password = Column(String(255), nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    task_assignments = relationship(
        "TaskAssignment",
        back_populates="user",
        foreign_keys="[TaskAssignment.user_id]",
        cascade="all, delete-orphan"
    )
