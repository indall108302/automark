from typing import List, Optional
from sqlalchemy import select, func

from backend.app.repositories.base import BaseRepository
from backend.app.models.image import Image


class ImageRepository(BaseRepository[Image]):
    """Repository for Image model."""

    async def get_by_dataset(
            self,
            dataset_id: int,
            skip: int = 0,
            limit: int = 100
    ) -> List[Image]:
        """Get images for a specific datasets."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.dataset_id == dataset_id)
            .offset(skip)
            .limit(limit)
            .order_by(self.model.original_filename.asc())
        )
        return list(result.scalars().all())

    async def count_by_dataset(self, dataset_id: int) -> int:
        """Count images in a datasets."""
        result = await self.session.execute(
            select(func.count(self.model.id))
            .where(self.model.dataset_id == dataset_id)
        )
        return result.scalar_one()

    async def count_annotated_by_dataset(self, dataset_id: int) -> int:
        """Count annotated images in a datasets."""
        result = await self.session.execute(
            select(func.count(self.model.id))
            .where(self.model.dataset_id == dataset_id)
            .where(self.model.is_annotated == True)
        )
        return result.scalar_one()

    async def get_total_size_by_dataset(self, dataset_id: int) -> int:
        """Get total file size for all images in a datasets."""
        result = await self.session.execute(
            select(func.sum(self.model.file_size))
            .where(self.model.dataset_id == dataset_id)
        )
        return result.scalar() or 0

    async def get_by_stored_filename(self, filename: str) -> Optional[Image]:
        """Get image by stored filename."""
        result = await self.session.execute(
            select(self.model).where(self.model.stored_filename == filename)
        )
        return result.scalar_one_or_none()

    async def delete_by_dataset(self, dataset_id: int) -> int:
        """Delete all images for a datasets."""
        images = await self.get_by_dataset(dataset_id, limit=10000)
        count = len(images)
        for image in images:
            await self.session.delete(image)
        await self.session.commit()
        return count
