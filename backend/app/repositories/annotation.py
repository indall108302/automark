from typing import List, Optional
from sqlalchemy import select, func

from backend.app.repositories.base import BaseRepository
from backend.app.models.annotation import Annotation, AnnotationType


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
        """Get all annotations for a datasets."""
        from backend.app.models.image import Image

        result = await self.session.execute(
            select(self.model)
            .join(Image, Image.id == self.model.image_id)
            .where(Image.dataset_id == dataset_id)
            .offset(skip)
            .limit(limit)
            .order_by(self.model.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_label_distribution(self, dataset_id: int) -> List[dict]:
        """Get annotation counts grouped by label for a datasets."""
        from backend.app.models.image import Image
        from backend.app.models.label import Label

        query = (
            select(
                Label.id,
                Label.name,
                Label.color,
                func.count(self.model.id).label("count")
            )
            .join(self.model, self.model.label_id == Label.id)
            .join(Image, Image.id == self.model.image_id)
            .where(Image.dataset_id == dataset_id)
            .group_by(Label.id, Label.name, Label.color)
        )
        
        result = await self.session.execute(query)
        return [
            {"id": row[0], "name": row[1], "color": row[2], "count": row[3]}
            for row in result.all()
        ]
