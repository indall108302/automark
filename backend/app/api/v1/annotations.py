from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from backend.app.db.session import get_db
from backend.app.services.annotation_service import AnnotationService
from backend.app.schemas.annotation import (
    AnnotationCreate,
    AnnotationUpdate,
    AnnotationResponse,
    BatchAnnotationCreate,
    BatchAnnotationResponse,
    AnnotationType
)

router = APIRouter(prefix="/annotations", tags=["annotations"])


@router.post("/", response_model=AnnotationResponse, status_code=status.HTTP_201_CREATED)
async def create_annotation(
    annotation_in: AnnotationCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create new annotation."""
    service = AnnotationService(db)
    try:
        return await service.create_annotation(annotation_in)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/batch", response_model=BatchAnnotationResponse)
async def create_batch_annotations(
    batch_in: BatchAnnotationCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create multiple annotations at once."""
    service = AnnotationService(db)
    return await service.create_batch(batch_in)


@router.get("/image/{image_id}", response_model=List[AnnotationResponse])
async def get_image_annotations(
    image_id: int,
    annotation_type: Optional[AnnotationType] = Query(None, description="Filter by annotation type"),
    db: AsyncSession = Depends(get_db),
):
    """Get all annotations for an image."""
    service = AnnotationService(db)
    return await service.get_image_annotations(image_id, annotation_type)


@router.get("/{annotation_id}", response_model=AnnotationResponse)
async def get_annotation(
    annotation_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get annotation by ID."""
    service = AnnotationService(db)
    annotation = await service.get_annotation(annotation_id)
    if not annotation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Annotation with id {annotation_id} not found"
        )
    return annotation


@router.put("/{annotation_id}", response_model=AnnotationResponse)
async def update_annotation(
    annotation_id: int,
    annotation_in: AnnotationUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update annotation."""
    service = AnnotationService(db)
    try:
        annotation = await service.update_annotation(annotation_id, annotation_in)
        if not annotation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Annotation with id {annotation_id} not found"
            )
        return annotation
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{annotation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_annotation(
    annotation_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete annotation."""
    service = AnnotationService(db)
    deleted = await service.delete_annotation(annotation_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Annotation with id {annotation_id} not found"
        )


@router.get("/datasets/{dataset_id}/all", response_model=List[AnnotationResponse])
async def get_dataset_annotations(
    dataset_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(10000, ge=1, le=10000),
    db: AsyncSession = Depends(get_db),
):
    """Get all annotations for a datasets."""
    service = AnnotationService(db)
    return await service.get_dataset_annotations(dataset_id, skip, limit)
