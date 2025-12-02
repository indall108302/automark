from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from backend.app.db.session import get_db
from backend.app.services.export_service import ExportService
from backend.app.schemas.export import (
    ExportRequest,
    ExportJobResponse,
    ExportProgress,
    ExportStatus,
    ExportFormat
)

router = APIRouter(prefix="/export", tags=["export"])


@router.post("/", response_model=ExportJobResponse, status_code=status.HTTP_201_CREATED)
async def create_export(
        request: ExportRequest,
        db: AsyncSession = Depends(get_db),
):
    """
    Create export job for datasets annotations.

    Example request for COCO format:
    ```
    {
      "format": "coco",
      "dataset_id": 1,
      "include_images": false,
      "label_ids":,[1][2][3]
      "annotation_types": ["bbox", "polygon"]
    }
    ```

    Example request for YOLO format with split:
    ```
    {
      "format": "yolo",
      "dataset_id": 1,
      "include_images": true,
      "split": {
        "train": 0.8,
        "val": 0.1,
        "test": 0.1
      }
    }
    ```
    """
    service = ExportService(db)
    try:
        return await service.create_export(request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/", response_model=List[ExportJobResponse])
async def list_exports(
        dataset_id: Optional[int] = Query(None, description="Filter by datasets"),
        status: Optional[ExportStatus] = Query(None, description="Filter by status"),
        format: Optional[ExportFormat] = Query(None, description="Filter by format"),
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=500),
        db: AsyncSession = Depends(get_db),
):
    """Get list of export jobs."""
    service = ExportService(db)
    return await service.get_exports(dataset_id, status, format, skip, limit)


@router.get("/{export_id}", response_model=ExportJobResponse)
async def get_export(
        export_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Get export job by ID."""
    service = ExportService(db)
    export_job = await service.get_export(export_id)
    if not export_job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Export job with id {export_id} not found"
        )
    return export_job


@router.get("/{export_id}/progress", response_model=ExportProgress)
async def get_export_progress(
        export_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Get export job progress."""
    service = ExportService(db)
    progress = await service.get_export_progress(export_id)
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Export job with id {export_id} not found"
        )
    return progress


@router.get("/{export_id}/download")
async def download_export(
        export_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Download exported file."""
    service = ExportService(db)
    file_path = await service.download_export(export_id)

    if not file_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Export file not found or export not completed"
        )

    return FileResponse(
        path=file_path,
        filename=file_path.name,
        media_type="application/zip"
    )


@router.delete("/{export_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_export(
        export_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Delete export job and associated files."""
    service = ExportService(db)
    deleted = await service.delete_export(export_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Export job with id {export_id} not found"
        )


@router.post("/{export_id}/cancel", status_code=status.HTTP_200_OK)
async def cancel_export(
        export_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Cancel running export job."""
    service = ExportService(db)
    cancelled = await service.cancel_export(export_id)
    if not cancelled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Export job cannot be cancelled (not found or already completed)"
        )
    return {"message": "Export job cancelled successfully"}


@router.get("/formats/supported")
async def get_supported_formats():
    """Get list of supported export formats."""
    return {
        "formats": [
            {
                "name": "coco",
                "display_name": "COCO JSON",
                "description": "COCO format for object detection and instance segmentation",
                "supports": ["bbox", "polygon", "keypoints"],
                "file_extension": ".json"
            },
            {
                "name": "yolo",
                "display_name": "YOLO",
                "description": "YOLO format for object detection",
                "supports": ["bbox"],
                "file_extension": ".txt"
            },
            {
                "name": "pascal_voc",
                "display_name": "Pascal VOC",
                "description": "Pascal VOC XML format for object detection",
                "supports": ["bbox"],
                "file_extension": ".xml"
            },
            {
                "name": "csv",
                "display_name": "CSV",
                "description": "Universal CSV format for all annotation types",
                "supports": ["bbox", "polygon", "keypoints"],
                "file_extension": ".csv"
            }
        ]
    }
