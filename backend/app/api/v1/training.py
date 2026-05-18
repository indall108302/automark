from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from backend.app.db.session import get_db
from backend.app.services.training_service import TrainingService
from backend.app.schemas.training import TrainingCreate, TrainingResponse
from backend.app.services.storage_service import StorageService
from fastapi.responses import FileResponse
from pathlib import Path

router = APIRouter(prefix="/training", tags=["training"])

@router.post("/", response_model=TrainingResponse, status_code=status.HTTP_201_CREATED)
async def create_training(
    data: TrainingCreate,
    db: AsyncSession = Depends(get_db)
):
    service = TrainingService(db)
    return await service.create_training_job(data)

@router.get("/dataset/{dataset_id}", response_model=List[TrainingResponse])
async def list_training_jobs(
    dataset_id: int,
    db: AsyncSession = Depends(get_db)
):
    service = TrainingService(db)
    return await service.get_dataset_jobs(dataset_id)

@router.get("/{job_id}", response_model=TrainingResponse)
async def get_training_job(
    job_id: int,
    db: AsyncSession = Depends(get_db)
):
    service = TrainingService(db)
    job = await service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@router.get("/{job_id}/download/{format}")
async def download_weights(
    job_id: int,
    format: str, # "pt" or "onnx"
    db: AsyncSession = Depends(get_db)
):
    service = TrainingService(db)
    job = await service.get_job(job_id)
    if not job or not job.completed_at:
        raise HTTPException(status_code=404, detail="Weights not ready")
    
    storage = StorageService()
    rel_path = job.onnx_path if format == "onnx" else job.weights_path
    if not rel_path:
        raise HTTPException(status_code=404, detail="File not found")
        
    abs_path = Path(storage.storage_root) / rel_path
    if not abs_path.exists():
         raise HTTPException(status_code=404, detail="File not found on disk")
         
    return FileResponse(
        path=abs_path,
        filename=abs_path.name,
        media_type="application/octet-stream"
    )
