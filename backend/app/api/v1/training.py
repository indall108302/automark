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

@router.post("/auto-label/{dataset_id}", response_model=TrainingResponse, status_code=status.HTTP_201_CREATED)
async def create_auto_label(
    dataset_id: int,
    db: AsyncSession = Depends(get_db)
):
    service = TrainingService(db)
    return await service.create_auto_label_job(dataset_id)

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
        media_type="application/octet-stream",
        content_disposition_type="attachment"
    )

@router.get("/{job_id}/chart/{chart_name}")
async def get_training_chart(
    job_id: int,
    chart_name: str,
    db: AsyncSession = Depends(get_db)
):
    service = TrainingService(db)
    job = await service.get_job(job_id)
    if not job or not job.metrics or not job.metrics.get("charts"):
        raise HTTPException(status_code=404, detail="Charts not available")
    
    if chart_name not in job.metrics["charts"]:
        raise HTTPException(status_code=404, detail="Chart not found")
        
    storage = StorageService()
    rel_path = f"models/job_{job_id}/{chart_name}"
    abs_path = Path(storage.storage_root) / rel_path
    
    if not abs_path.exists():
         raise HTTPException(status_code=404, detail="File not found on disk")
         
    return FileResponse(
        path=abs_path,
        filename=abs_path.name
    )

from backend.app.schemas.ml_model import MLModelCreate, ModelType
from backend.app.services.analysis_service import MLModelService

@router.post("/{job_id}/register")
async def register_trained_model(
    job_id: int,
    db: AsyncSession = Depends(get_db)
):
    service = TrainingService(db)
    job = await service.get_job(job_id)
    if not job or not job.completed_at or not job.weights_path:
        raise HTTPException(status_code=404, detail="Trained weights not ready")
        
    storage = StorageService()
    abs_path = Path(storage.storage_root) / job.weights_path
    
    if not abs_path.exists():
         raise HTTPException(status_code=404, detail="Weights file not found on disk")
         
    # Generate unique name
    model_name = f"trained_job_{job_id}_{job.dataset_id}"
    display_name = f"Job {job_id} Model (Dataset {job.dataset_id})"
    
    ml_model_service = MLModelService(db)
    
    model_in = MLModelCreate(
        name=model_name,
        display_name=display_name,
        description=f"Auto-registered YOLO model from training job {job_id}",
        model_type=ModelType.DETECTION,
        framework="pytorch", # type: ignore
        model_path=str(abs_path),
        confidence_threshold=0.25,
        parameters={"is_yolo": True}
    )
    
    try:
        model = await ml_model_service.create_model(model_in)
        return {"status": "success", "model_id": model.id}
    except ValueError as e:
        # If it already exists, just return success
        if "already exists" in str(e):
            return {"status": "already_registered"}
        raise HTTPException(status_code=400, detail=str(e))
