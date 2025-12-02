from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from backend.app.db.session import get_db
from backend.app.services.dataset_service import DatasetService
from backend.app.services.image_service import ImageService
from backend.app.schemas.dataset import DatasetCreate, DatasetUpdate, DatasetResponse
from backend.app.schemas.image import ImageResponse, ImageUploadResponse, BulkUploadResponse

router = APIRouter(prefix="/datasets", tags=["datasets"])


# ========== Dataset endpoints (existing) ==========

@router.post("/", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def create_dataset(
        dataset_in: DatasetCreate,
        db: AsyncSession = Depends(get_db),
):
    """Create new datasets."""
    service = DatasetService(db)
    return await service.create_dataset(dataset_in)


@router.get("/", response_model=List[DatasetResponse])
async def list_datasets(
        skip: int = 0,
        limit: int = 100,
        db: AsyncSession = Depends(get_db),
):
    """Get list of datasets."""
    service = DatasetService(db)
    return await service.get_datasets(skip=skip, limit=limit)


@router.get("/{dataset_id}", response_model=DatasetResponse)
async def get_dataset(
        dataset_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Get datasets by ID."""
    service = DatasetService(db)
    dataset = await service.get_dataset(dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset with id {dataset_id} not found"
        )
    return dataset


@router.patch("/{dataset_id}", response_model=DatasetResponse)
async def update_dataset(
        dataset_id: int,
        dataset_in: DatasetUpdate,
        db: AsyncSession = Depends(get_db),
):
    """Update datasets."""
    service = DatasetService(db)
    dataset = await service.update_dataset(dataset_id, dataset_in)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset with id {dataset_id} not found"
        )
    return dataset


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(
        dataset_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Delete datasets."""
    service = DatasetService(db)
    deleted = await service.delete_dataset(dataset_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset with id {dataset_id} not found"
        )


# Image upload endpoints

@router.post("/{dataset_id}/upload", response_model=ImageUploadResponse)
async def upload_single_image(
        dataset_id: int,
        file: UploadFile = File(...),
        db: AsyncSession = Depends(get_db),
):
    """Upload single image to datasets."""
    service = ImageService(db)
    result = await service.upload_image(dataset_id, file)

    if not result.success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Image upload failed", "errors": result.errors}
        )

    return result


@router.post("/{dataset_id}/upload/bulk", response_model=BulkUploadResponse)
async def upload_multiple_images(
        dataset_id: int,
        files: List[UploadFile] = File(...),
        db: AsyncSession = Depends(get_db),
):
    """Upload multiple images to datasets."""
    if len(files) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Too many files. Maximum 100 files per request."
        )

    service = ImageService(db)
    results = []

    for file in files:
        result = await service.upload_image(dataset_id, file)
        results.append(result)

    successful = sum(1 for r in results if r.success)
    failed = len(results) - successful

    return BulkUploadResponse(
        total_files=len(files),
        successful=successful,
        failed=failed,
        results=results
    )


@router.get("/{dataset_id}/images", response_model=List[ImageResponse])
async def get_dataset_images(
        dataset_id: int,
        skip: int = 0,
        limit: int = 100,
        db: AsyncSession = Depends(get_db),
):
    """Get list of images in datasets."""
    service = ImageService(db)
    return await service.get_dataset_images(dataset_id, skip, limit)


@router.get("/{dataset_id}/stats")
async def get_dataset_stats(
        dataset_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Get storage statistics for datasets."""
    service = ImageService(db)
    return await service.get_dataset_stats(dataset_id)
