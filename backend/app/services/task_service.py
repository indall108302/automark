from typing import List, Optional
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.repositories.task import TaskRepository, TaskAssignmentRepository, TaskImageRepository
from backend.app.repositories.dataset import DatasetRepository
from backend.app.repositories.image import ImageRepository
from backend.app.repositories.user import UserRepository
from backend.app.models.task import Task, TaskAssignment, TaskImage, TaskStatus
from backend.app.models.dataset import Dataset
from backend.app.models.image import Image
from backend.app.models.user import User
from backend.app.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskWithProgress,
    TaskAssignmentCreate,
    TaskAssignmentResponse,
    TaskStatsResponse
)


class TaskService:
    """Business logic for tasks."""

    def __init__(self, session: AsyncSession):
        self.task_repo = TaskRepository(Task, session)
        self.assignment_repo = TaskAssignmentRepository(TaskAssignment, session)
        self.task_image_repo = TaskImageRepository(TaskImage, session)
        self.dataset_repo = DatasetRepository(Dataset, session)
        self.image_repo = ImageRepository(Image, session)
        self.user_repo = UserRepository(User, session)

    async def create_task(self, task_in: TaskCreate) -> TaskResponse:
        """Create new task."""
        # Check if datasets exists
        dataset = await self.dataset_repo.get(task_in.dataset_id)
        if not dataset:
            raise ValueError(f"Dataset with id {task_in.dataset_id} not found")

        # Create task
        task_data = task_in.model_dump(exclude={"image_ids"})
        task = await self.task_repo.create(task_data)

        # Add images to task
        if task_in.image_ids:
            # Add specific images
            for image_id in task_in.image_ids:
                image = await self.image_repo.get(image_id)
                if image and image.dataset_id == task_in.dataset_id:
                    await self.task_image_repo.create({
                        "task_id": task.id,
                        "image_id": image_id
                    })
        else:
            # Add all datasets images
            images = await self.image_repo.get_by_dataset(task_in.dataset_id, limit=10000)
            for image in images:
                await self.task_image_repo.create({
                    "task_id": task.id,
                    "image_id": image.id
                })

        # Update total_images count
        task_images = await self.task_image_repo.get_by_task(task.id, limit=10000)
        task.total_images = len(task_images)
        await self.task_repo.session.commit()

        return TaskResponse.model_validate(task)

    async def get_task(self, task_id: int, with_progress: bool = False) -> Optional[TaskResponse]:
        """Get task by ID."""
        task = await self.task_repo.get(task_id)
        if not task:
            return None

        if with_progress:
            # Get assigned users
            assignments = await self.assignment_repo.get_by_task(task_id)
            assigned_users = [a.user_id for a in assignments if a.is_active]

            # Calculate progress
            progress = 0.0
            if task.total_images > 0:
                progress = (task.annotated_images / task.total_images) * 100

            task_data = TaskWithProgress.model_validate(task)
            task_data.progress_percentage = round(progress, 2)
            task_data.assigned_users = assigned_users
            return task_data

        return TaskResponse.model_validate(task)

    async def get_tasks(
            self,
            dataset_id: Optional[int] = None,
            user_id: Optional[int] = None,
            status: Optional[TaskStatus] = None,
            skip: int = 0,
            limit: int = 100
    ) -> List[TaskResponse]:
        """Get list of tasks with filters."""
        if dataset_id:
            tasks = await self.task_repo.get_by_dataset(dataset_id, status, skip, limit)
        elif user_id:
            tasks = await self.task_repo.get_user_tasks(user_id, status, skip, limit)
        else:
            tasks = await self.task_repo.get_multi(skip, limit)

        return [TaskResponse.model_validate(task) for task in tasks]

    async def update_task(
            self,
            task_id: int,
            task_in: TaskUpdate
    ) -> Optional[TaskResponse]:
        """Update task."""
        task = await self.task_repo.get(task_id)
        if not task:
            return None

        # Handle status transitions
        if task_in.status:
            if task_in.status == TaskStatus.IN_PROGRESS and not task.started_at:
                task.started_at = datetime.now(timezone.utc)
            elif task_in.status == TaskStatus.COMPLETED and not task.completed_at:
                task.completed_at = datetime.now(timezone.utc)

        updated_task = await self.task_repo.update(
            task, task_in.model_dump(exclude_unset=True)
        )
        return TaskResponse.model_validate(updated_task)

    async def delete_task(self, task_id: int) -> bool:
        """Delete task."""
        return await self.task_repo.delete(task_id)

    async def assign_task(self, assignment_in: TaskAssignmentCreate) -> TaskAssignmentResponse:
        """Assign task to user."""
        # Check if task exists
        task = await self.task_repo.get(assignment_in.task_id)
        if not task:
            raise ValueError(f"Task with id {assignment_in.task_id} not found")

        # Check if user exists
        user = await self.user_repo.get(assignment_in.user_id)
        if not user:
            raise ValueError(f"User with id {assignment_in.user_id} not found")

        # Check if already assigned
        existing = await self.assignment_repo.get_active_assignment(
            assignment_in.task_id, assignment_in.user_id
        )
        if existing:
            raise ValueError("Task already assigned to this user")

        # Create assignment
        assignment = await self.assignment_repo.create(assignment_in.model_dump())

        # Update task status if it's new
        if task.status == TaskStatus.NEW:
            task.status = TaskStatus.IN_PROGRESS
            task.started_at = datetime.now(timezone.utc)
            await self.task_repo.session.commit()

        return TaskAssignmentResponse.model_validate(assignment)

    async def unassign_task(self, task_id: int, user_id: int) -> bool:
        """Unassign task from user."""
        assignment = await self.assignment_repo.get_active_assignment(task_id, user_id)
        if not assignment:
            return False

        assignment.is_active = False
        await self.assignment_repo.session.commit()
        return True

    async def get_task_stats(self, task_id: int) -> Optional[TaskStatsResponse]:
        """Get detailed statistics for a task."""
        task = await self.task_repo.get(task_id)
        if not task:
            return None

        # Get task images
        task_images = await self.task_image_repo.get_by_task(task_id, limit=10000)
        image_ids = [ti.image_id for ti in task_images]

        # Count annotations
        from backend.app.models.annotation import Annotation
        from sqlalchemy import select, func

        # Total annotations
        result = await self.task_repo.session.execute(
            select(func.count(Annotation.id))
            .where(Annotation.image_id.in_(image_ids))
        )
        total_annotations = result.scalar_one() if image_ids else 0

        # Annotations by type
        result = await self.task_repo.session.execute(
            select(Annotation.type, func.count(Annotation.id))
            .where(Annotation.image_id.in_(image_ids))
            .group_by(Annotation.type)
        )
        annotations_by_type = {row[0].value: row[1] for row in result.all()} if image_ids else {}

        # Annotations by label
        result = await self.task_repo.session.execute(
            select(Annotation.label_id, func.count(Annotation.id))
            .where(Annotation.image_id.in_(image_ids))
            .group_by(Annotation.label_id)
        )
        annotations_by_label = {row[0]: row[1] for row in result.all()} if image_ids else {}

        # Calculate progress
        progress = 0.0
        if task.total_images > 0:
            progress = (task.annotated_images / task.total_images) * 100

        return TaskStatsResponse(
            task_id=task_id,
            total_images=task.total_images,
            annotated_images=task.annotated_images,
            unannotated_images=task.total_images - task.annotated_images,
            progress_percentage=round(progress, 2),
            total_annotations=total_annotations,
            annotations_by_type=annotations_by_type,
            annotations_by_label=annotations_by_label
        )

    async def update_task_progress(self, task_id: int) -> bool:
        """Manually trigger task progress update."""
        await self.task_repo.update_progress(task_id)
        return True
