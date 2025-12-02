from typing import List, Optional
from sqlalchemy import select

from backend.app.repositories.base import BaseRepository
from backend.app.models.export import ExportJob, ExportStatus, ExportFormat


class ExportJobRepository(BaseRepository[ExportJob]):
    """Repository for ExportJob model."""

    async def get_by_dataset(
            self,
            dataset_id: int,
            skip: int = 0,
            limit: int = 100
    ) -> List[ExportJob]:
        """Get export jobs for a datasets."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.dataset_id == dataset_id)
            .offset(skip)
            .limit(limit)
            .order_by(self.model.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_by_status(
            self,
            status: ExportStatus,
            skip: int = 0,
            limit: int = 100
    ) -> List[ExportJob]:
        """Get jobs by status."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.status == status)
            .offset(skip)
            .limit(limit)
            .order_by(self.model.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_by_format(
            self,
            format: ExportFormat,
            skip: int = 0,
            limit: int = 100
    ) -> List[ExportJob]:
        """Get jobs by export format."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.format == format)
            .offset(skip)
            .limit(limit)
            .order_by(self.model.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_by_celery_id(self, celery_task_id: str) -> Optional[ExportJob]:
        """Get job by Celery task ID."""
        result = await self.session.execute(
            select(self.model).where(self.model.celery_task_id == celery_task_id)
        )
        return result.scalar_one_or_none()
