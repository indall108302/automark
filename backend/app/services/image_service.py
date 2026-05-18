from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import UploadFile

from backend.app.repositories.image import ImageRepository
from backend.app.repositories.dataset import DatasetRepository
from backend.app.repositories.annotation import AnnotationRepository
from backend.app.models.image import Image
from backend.app.models.dataset import Dataset
from backend.app.models.annotation import Annotation
from backend.app.schemas.image import ImageCreate, ImageResponse, ImageUploadResponse
from backend.app.services.storage_service import StorageService
from backend.app.utils.image_validator import ImageValidator


class ImageService:
    """Business logic for images."""

    def __init__(self, session: AsyncSession):
        self.image_repo = ImageRepository(Image, session)
        self.dataset_repo = DatasetRepository(Dataset, session)
        self.annotation_repo = AnnotationRepository(Annotation, session)
        self.storage = StorageService()
        self.validator = ImageValidator()

    async def upload_image(
            self,
            dataset_id: int,
            file: UploadFile
    ) -> ImageUploadResponse:
        """Upload single image to datasets."""

        # Check if datasets exists
        dataset = await self.dataset_repo.get(dataset_id)
        if not dataset:
            return ImageUploadResponse(
                success=False,
                filename=file.filename,
                errors=[f"Dataset with id {dataset_id} not found"]
            )

        # Validate image
        validation = await self.validator.validate_image(file)
        if not validation["valid"]:
            return ImageUploadResponse(
                success=False,
                filename=file.filename,
                errors=validation["errors"]
            )

        try:
            # Save file to storage
            stored_filename, relative_path, file_size = await self.storage.save_image(
                file, dataset_id
            )

            # Create database record
            metadata = validation["metadata"]
            image_data = ImageCreate(
                dataset_id=dataset_id,
                original_filename=file.filename,
                stored_filename=stored_filename,
                file_path=relative_path,
                file_size=file_size,
                width=metadata.get("width"),
                height=metadata.get("height"),
                format=metadata.get("format"),
                color_mode=metadata.get("color_mode")
            )

            db_image = await self.image_repo.create(image_data.model_dump())

            return ImageUploadResponse(
                success=True,
                image_id=db_image.id,
                filename=file.filename,
                message=f"Image uploaded successfully"
            )

        except Exception as e:
            # Cleanup file if database insert fails
            try:
                await self.storage.delete_image(relative_path)
            except:
                pass

            return ImageUploadResponse(
                success=False,
                filename=file.filename,
                errors=[f"Failed to save image: {str(e)}"]
            )

    async def get_dataset_images(
            self,
            dataset_id: int,
            skip: int = 0,
            limit: int = 100
    ) -> List[ImageResponse]:
        """Get images for a datasets."""
        images = await self.image_repo.get_by_dataset(dataset_id, skip, limit)
        return [ImageResponse.model_validate(img) for img in images]

    async def get_image(self, image_id: int) -> Optional[ImageResponse]:
        """Get single image by ID."""
        image = await self.image_repo.get(image_id)
        if image:
            return ImageResponse.model_validate(image)
        return None

    async def delete_image(self, image_id: int) -> bool:
        """Delete image."""
        image = await self.image_repo.get(image_id)
        if not image:
            return False

        # Delete file from storage
        await self.storage.delete_image(image.file_path)

        # Delete from database
        return await self.image_repo.delete(image_id)

    async def get_dataset_stats(self, dataset_id: int) -> dict:
        """Get statistics for datasets images and annotations."""
        image_count = await self.image_repo.count_by_dataset(dataset_id)
        annotated_count = await self.image_repo.count_annotated_by_dataset(dataset_id)
        label_distribution = await self.annotation_repo.get_label_distribution(dataset_id)
        total_size = await self.image_repo.get_total_size_by_dataset(dataset_id)

        return {
            "dataset_id": dataset_id,
            "image_count": image_count,
            "annotated_count": annotated_count,
            "label_distribution": label_distribution,
            "total_size": total_size,
            "total_size_human": self._format_size(total_size)
        }

    def _format_size(self, size_bytes: int) -> str:
        """Format bytes to human readable string."""
        if not size_bytes or size_bytes == 0:
            return "0 B"
        
        # SQL sum might return Decimal, convert to float for math operations
        size_bytes = float(size_bytes)
        
        size_name = ("B", "KB", "MB", "GB", "TB")
        import math
        i = int(math.floor(math.log(size_bytes, 1024)))
        p = math.pow(1024, i)
        s = round(size_bytes / p, 2)
        return "%s %s" % (s, size_name[i])
