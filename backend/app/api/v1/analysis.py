from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from backend.app.db.session import get_db
from backend.app.services.analysis_service import AnalysisService
from backend.app.schemas.analysis import (
    AutoAnnotateRequest,
    AnalysisJobResponse,
    AnalysisJobProgress,
    AnalysisJobStatus
)

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.post("/auto-annotate", response_model=AnalysisJobResponse, status_code=status.HTTP_201_CREATED)
async def start_auto_annotation(
        request: AutoAnnotateRequest,
        db: AsyncSession = Depends(get_db),
):
    """
    Start automatic annotation using Grounding DINO + SAM2.

    Example request:
    ```
    {
      "model_id": 1,
      "dataset_id": 1,
      "text_prompt": "car . person . bicycle",
      "box_threshold": 0.35,
      "text_threshold": 0.25,
      "use_sam": true,
      "label_mapping": {
        "car": 1,
        "person": 2,
        "bicycle": 3
      },
      "save_bboxes": true,
      "save_masks": true
    }
    ```
    """
    service = AnalysisService(db)
    try:
        return await service.start_auto_annotation(request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/jobs", response_model=List[AnalysisJobResponse])
async def list_analysis_jobs(
        status: Optional[AnalysisJobStatus] = Query(None, description="Filter by status"),
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=500),
        db: AsyncSession = Depends(get_db),
):
    """Get list of analysis jobs."""
    service = AnalysisService(db)
    return await service.get_jobs(status, skip, limit)


@router.get("/jobs/{job_id}", response_model=AnalysisJobResponse)
async def get_analysis_job(
        job_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Get analysis job by ID."""
    service = AnalysisService(db)
    job = await service.get_job(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job with id {job_id} not found"
        )
    return job


@router.get("/jobs/{job_id}/progress", response_model=AnalysisJobProgress)
async def get_job_progress(
        job_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Get real-time progress of analysis job."""
    service = AnalysisService(db)
    progress = await service.get_job_progress(job_id)
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job with id {job_id} not found"
        )
    return progress


@router.post("/jobs/{job_id}/cancel", status_code=status.HTTP_200_OK)
async def cancel_analysis_job(
        job_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Cancel running analysis job."""
    service = AnalysisService(db)
    cancelled = await service.cancel_job(job_id)
    if not cancelled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job cannot be cancelled (not found or already completed)"
        )
    return {"message": "Job cancelled successfully"}
