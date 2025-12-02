from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.repositories.annotation import AnnotationRepository
from backend.app.repositories.image import ImageRepository
from backend.app.repositories.label import LabelRepository
from backend.app.models.annotation import Annotation, AnnotationType
from backend.app.models.image import Image
from backend.app.models.label import Label
from backend.app.schemas.annotation import (
    AnnotationCreate,
    AnnotationUpdate,
    AnnotationResponse,
    BatchAnnotationCreate,
    BatchAnnotationResponse
)
from backend.app.utils.annotation_validator import AnnotationValidator


class AnnotationService:
    """Business logic for annotations."""

    def __init__(self, session: AsyncSession):
        self.annotation_repo = AnnotationRepository(Annotation, session)
        self.image_repo = ImageRepository(Image, session)
        self.label_repo = LabelRepository(Label, session)
        self.validator = AnnotationValidator()

    async def create_annotation(self, annotation_in: AnnotationCreate) -> AnnotationResponse:
        """Create new annotation."""
        # Check if image exists
        image = await self.image_repo.get(annotation_in.image_id)
        if not image:
            raise ValueError(f"Image with id {annotation_in.image_id} not found")

        # Check if label exists (if provided)
        if annotation_in.label_id:
            label = await self.label_repo.get(annotation_in.label_id)
            if not label:
                raise ValueError(f"Label with id {annotation_in.label_id} not found")

        # Validate geometry
        is_valid, errors = self.validator.validate_geometry(
            annotation_in.type,
            annotation_in.geometry,
            image.width or 0,
            image.height or 0
        )

        if not is_valid:
            raise ValueError(f"Invalid geometry: {'; '.join(errors)}")

        # Create annotation
        annotation = await self.annotation_repo.create(annotation_in.model_dump())

        # Update image annotation status
        if not image.is_annotated:
            image.is_annotated = True
            await self.image_repo.session.commit()

        return AnnotationResponse.model_validate(annotation)

    async def create_batch(self, batch_in: BatchAnnotationCreate) -> BatchAnnotationResponse:
        """Create multiple annotations at once."""
        created_ids = []
        errors = []

        for ann_data in batch_in.annotations:
            try:
                annotation = await self.create_annotation(ann_data)
                created_ids.append(annotation.id)
            except Exception as e:
                errors.append(f"Failed to create annotation: {str(e)}")

        return BatchAnnotationResponse(
            created=len(created_ids),
            failed=len(errors),
            annotation_ids=created_ids,
            errors=errors
        )

    async def get_image_annotations(
            self,
            image_id: int,
            annotation_type: Optional[AnnotationType] = None
    ) -> List[AnnotationResponse]:
        """Get all annotations for an image."""
        annotations = await self.annotation_repo.get_by_image(image_id, annotation_type)
        return [AnnotationResponse.model_validate(ann) for ann in annotations]

    async def get_annotation(self, annotation_id: int) -> Optional[AnnotationResponse]:
        """Get annotation by ID."""
        annotation = await self.annotation_repo.get(annotation_id)
        if annotation:
            return AnnotationResponse.model_validate(annotation)
        return None

    async def update_annotation(
            self,
            annotation_id: int,
            annotation_in: AnnotationUpdate
    ) -> Optional[AnnotationResponse]:
        """Update annotation."""
        annotation = await self.annotation_repo.get(annotation_id)
        if not annotation:
            return None

        # Validate geometry if being updated
        if annotation_in.geometry:
            image = await self.image_repo.get(annotation.image_id)
            is_valid, errors = self.validator.validate_geometry(
                annotation.type,
                annotation_in.geometry,
                image.width or 0,
                image.height or 0
            )
            if not is_valid:
                raise ValueError(f"Invalid geometry: {'; '.join(errors)}")

        updated_annotation = await self.annotation_repo.update(
            annotation, annotation_in.model_dump(exclude_unset=True)
        )
        return AnnotationResponse.model_validate(updated_annotation)

    async def delete_annotation(self, annotation_id: int) -> bool:
        """Delete annotation."""
        annotation = await self.annotation_repo.get(annotation_id)
        if not annotation:
            return False

        image_id = annotation.image_id
        deleted = await self.annotation_repo.delete(annotation_id)

        # Update image annotation status if no more annotations
        if deleted:
            count = await self.annotation_repo.count_by_image(image_id)
            if count == 0:
                image = await self.image_repo.get(image_id)
                if image:
                    image.is_annotated = False
                    await self.image_repo.session.commit()

        return deleted

    async def get_dataset_annotations(
            self,
            dataset_id: int,
            skip: int = 0,
            limit: int = 100
    ) -> List[AnnotationResponse]:
        """Get all annotations for a datasets."""
        annotations = await self.annotation_repo.get_dataset_annotations(
            dataset_id, skip, limit
        )
        return [AnnotationResponse.model_validate(ann) for ann in annotations]
