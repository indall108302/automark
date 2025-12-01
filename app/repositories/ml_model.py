from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.repositories.base import BaseRepository
from app.models.ml_model import MLModel, ModelType, AnalysisJob, AnalysisJobStatus


class MLModelRepository(BaseRepository[MLModel]):
    """Repository for MLModel."""

    async def get_by_name(self, name: str) -> Optional[MLModel]:
        """Get model by name."""
        result = await self.session.execute(
            select(self.model).where(self.model.name == name)
        )
        return result.scalar_one_or_none()

    async def get_by_type(
            self,
            model_type: ModelType,
            active_only: bool = True
    ) -> List[MLModel]:
        """Get models by type."""
        query = select(self.model).where(self.model.model_type == model_type)

        if active_only:
            query = query.where(self.model.is_active == True)

        result = await self.session.execute(query.order_by(self.model.name))
        return list(result.scalars().all())

    async def get_default(self, model_type: ModelType) -> Optional[MLModel]:
        """Get default model for a type."""
        result = await self.session.execute(
            select(self.model).where(
                self.model.model_type == model_type,
                self.model.is_default == True,
                self.model.is_active == True
            )
        )
        return result.scalar_one_or_none()


class AnalysisJobRepository(BaseRepository[AnalysisJob]):
    """Repository for AnalysisJob."""

    async def get_by_status(
            self,
            status: AnalysisJobStatus,
            skip: int = 0,
            limit: int = 100
    ) -> List[AnalysisJob]:
        """Get jobs by status."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.status == status)
            .offset(skip)
            .limit(limit)
            .order_by(self.model.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_by_celery_id(self, celery_task_id: str) -> Optional[AnalysisJob]:
        """Get job by Celery task ID."""
        result = await self.session.execute(
            select(self.model).where(self.model.celery_task_id == celery_task_id)
        )
        return result.scalar_one_or_none()
