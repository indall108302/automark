from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.repositories.base import BaseRepository
from app.models.label import Label


class LabelRepository(BaseRepository[Label]):
    """Repository for Label model."""

    async def get_by_dataset(self, dataset_id: int) -> List[Label]:
        """Get all labels for a dataset."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.dataset_id == dataset_id)
            .order_by(self.model.name)
        )
        return list(result.scalars().all())

    async def get_by_name(self, dataset_id: int, name: str) -> Optional[Label]:
        """Get label by name within a dataset."""
        result = await self.session.execute(
            select(self.model)
            .where(
                self.model.dataset_id == dataset_id,
                self.model.name == name
            )
        )
        return result.scalar_one_or_none()

    async def count_annotations(self, label_id: int) -> int:
        """Count annotations for a label."""
        from app.models.annotation import Annotation
        result = await self.session.execute(
            select(func.count(Annotation.id))
            .where(Annotation.label_id == label_id)
        )
        return result.scalar_one()
