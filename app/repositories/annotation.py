from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.repositories.base import BaseRepository
from app.models.annotation import Annotation, AnnotationType


class AnnotationRepository(BaseRepository[Annotation]):
    """Repository for Annotation model."""

    async def get_by_image(
            self,
            image_id: int,
            annotation_type: Optional[AnnotationType] = None
    ) -> List[Annotation]:
        """Get annotations for an image, optionally filtered by type."""
        query = select(self.model).where(self.model.image_id == image_id)

        if annotation_type:
            query = query.where(self.model.type == annotation_type)

        result = await self.session.execute(query.order_by(self.model.created_at))
        return list(result.scalars().all())

    async def get_by_label(self, label_id: int, skip: int = 0, limit: int = 100) -> List[Annotation]:
        """Get annotations for a specific label."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.label_id == label_id)
            .offset(skip)
            .limit(limit)
            .order_by(self.model.created_at.desc())
        )
        return list(result.scalars().all())

    async def count_by_image(self, image_id: int) -> int:
        """Count annotations for an image."""
        result = await self.session.execute(
            select(func.count(self.model.id))
            .where(self.model.image_id == image_id)
        )
        return result.scalar_one()

    async def delete_by_image(self, image_id: int) -> int:
        """Delete all annotations for an image."""
        annotations = await self.get_by_image(image_id)
        count = len(annotations)
        for annotation in annotations:
            await self.session.delete(annotation)
        await self.session.commit()
        return count

    async def get_dataset_annotations(
            self,
            dataset_id: int,
            skip: int = 0,
            limit: int = 100
    ) -> List[Annotation]:
        """Get all annotations for a dataset."""
        from app.models.image import Image

        result = await self.session.execute(
            select(self.model)
            .join(Image, Image.id == self.model.image_id)
            .where(Image.dataset_id == dataset_id)
            .offset(skip)
            .limit(limit)
            .order_by(self.model.created_at.desc())
        )
        return list(result.scalars().all())
