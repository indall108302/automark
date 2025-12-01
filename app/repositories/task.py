from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.repositories.base import BaseRepository
from app.models.task import Task, TaskAssignment, TaskImage, TaskStatus


class TaskRepository(BaseRepository[Task]):
    """Repository for Task model."""

    async def get_by_dataset(
            self,
            dataset_id: int,
            status: Optional[TaskStatus] = None,
            skip: int = 0,
            limit: int = 100
    ) -> List[Task]:
        """Get tasks for a dataset."""
        query = select(self.model).where(self.model.dataset_id == dataset_id)

        if status:
            query = query.where(self.model.status == status)

        query = query.offset(skip).limit(limit).order_by(self.model.created_at.desc())

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_user_tasks(
            self,
            user_id: int,
            status: Optional[TaskStatus] = None,
            skip: int = 0,
            limit: int = 100
    ) -> List[Task]:
        """Get tasks assigned to a user."""
        query = (
            select(self.model)
            .join(TaskAssignment, TaskAssignment.task_id == self.model.id)
            .where(
                and_(
                    TaskAssignment.user_id == user_id,
                    TaskAssignment.is_active == True
                )
            )
        )

        if status:
            query = query.where(self.model.status == status)

        query = query.offset(skip).limit(limit).order_by(self.model.created_at.desc())

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def update_progress(self, task_id: int) -> None:
        """Recalculate and update task progress."""
        # Count annotated task images
        result = await self.session.execute(
            select(func.count(TaskImage.id))
            .where(
                and_(
                    TaskImage.task_id == task_id,
                    TaskImage.is_annotated == True
                )
            )
        )
        annotated_count = result.scalar_one()

        # Update task
        task = await self.get(task_id)
        if task:
            task.annotated_images = annotated_count
            await self.session.commit()


class TaskAssignmentRepository(BaseRepository[TaskAssignment]):
    """Repository for TaskAssignment model."""

    async def get_by_task(self, task_id: int) -> List[TaskAssignment]:
        """Get all assignments for a task."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.task_id == task_id)
            .order_by(self.model.assigned_at.desc())
        )
        return list(result.scalars().all())

    async def get_active_assignment(self, task_id: int, user_id: int) -> Optional[TaskAssignment]:
        """Check if user has active assignment for task."""
        result = await self.session.execute(
            select(self.model).where(
                and_(
                    self.model.task_id == task_id,
                    self.model.user_id == user_id,
                    self.model.is_active == True
                )
            )
        )
        return result.scalar_one_or_none()


class TaskImageRepository(BaseRepository[TaskImage]):
    """Repository for TaskImage model."""

    async def get_by_task(
            self,
            task_id: int,
            annotated_only: Optional[bool] = None,
            skip: int = 0,
            limit: int = 100
    ) -> List[TaskImage]:
        """Get images for a task."""
        query = select(self.model).where(self.model.task_id == task_id)

        if annotated_only is not None:
            query = query.where(self.model.is_annotated == annotated_only)

        query = query.offset(skip).limit(limit).order_by(self.model.added_at)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def mark_as_annotated(self, task_id: int, image_id: int) -> bool:
        """Mark image as annotated in task."""
        result = await self.session.execute(
            select(self.model).where(
                and_(
                    self.model.task_id == task_id,
                    self.model.image_id == image_id
                )
            )
        )
        task_image = result.scalar_one_or_none()

        if task_image and not task_image.is_annotated:
            task_image.is_annotated = True
            task_image.annotated_at = func.now()
            await self.session.commit()
            return True

        return False
