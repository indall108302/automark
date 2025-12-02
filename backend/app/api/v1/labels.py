from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from backend.app.db.session import get_db
from backend.app.services.label_service import LabelService
from backend.app.schemas.label import LabelCreate, LabelUpdate, LabelResponse

router = APIRouter(prefix="/labels", tags=["labels"])


@router.post("/", response_model=LabelResponse, status_code=status.HTTP_201_CREATED)
async def create_label(
    label_in: LabelCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create new label/category."""
    service = LabelService(db)
    try:
        return await service.create_label(label_in)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/datasets/{dataset_id}", response_model=List[LabelResponse])
async def get_dataset_labels(
    dataset_id: int,
    with_stats: bool = Query(False, description="Include annotation counts"),
    db: AsyncSession = Depends(get_db),
):
    """Get all labels for a datasets."""
    service = LabelService(db)
    return await service.get_dataset_labels(dataset_id, with_stats)


@router.get("/{label_id}", response_model=LabelResponse)
async def get_label(
    label_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get label by ID."""
    service = LabelService(db)
    label = await service.get_label(label_id)
    if not label:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Label with id {label_id} not found"
        )
    return label


@router.patch("/{label_id}", response_model=LabelResponse)
async def update_label(
    label_id: int,
    label_in: LabelUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update label."""
    service = LabelService(db)
    try:
        label = await service.update_label(label_id, label_in)
        if not label:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Label with id {label_id} not found"
            )
        return label
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{label_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_label(
    label_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete label."""
    service = LabelService(db)
    deleted = await service.delete_label(label_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Label with id {label_id} not found"
        )
