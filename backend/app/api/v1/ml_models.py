from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
import shutil
from pathlib import Path

from backend.app.db.session import get_db
from backend.app.services.analysis_service import MLModelService
from backend.app.schemas.ml_model import (
    MLModelCreate,
    MLModelUpdate,
    MLModelResponse,
    ModelType
)
from backend.app.core.config import settings

router = APIRouter(prefix="/ml-models", tags=["ml-models"])


@router.post("/", response_model=MLModelResponse, status_code=status.HTTP_201_CREATED)
async def create_ml_model(
        model_in: MLModelCreate,
        db: AsyncSession = Depends(get_db),
):
    """Register new ML model."""
    service = MLModelService(db)
    try:
        return await service.create_model(model_in)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/upload", response_model=MLModelResponse, status_code=status.HTTP_201_CREATED)
async def upload_ml_model(
        name: str,
        display_name: str,
        model_type: ModelType,
        framework: str,
        model_file: UploadFile = File(...),
        config_file: Optional[UploadFile] = File(None),
        description: Optional[str] = None,
        version: Optional[str] = None,
        confidence_threshold: float = 0.25,
        db: AsyncSession = Depends(get_db),
):
    """Upload ML model files and register."""

    # Create storage directory
    models_dir = Path(settings.STORAGE_PATH) / "models" / name
    models_dir.mkdir(parents=True, exist_ok=True)

    # Save model file
    model_path = models_dir / model_file.filename
    with model_path.open("wb") as buffer:
        shutil.copyfileobj(model_file.file, buffer)

    # Save config file if provided
    config_path = None
    if config_file:
        config_path = models_dir / config_file.filename
        with config_path.open("wb") as buffer:
            shutil.copyfileobj(config_file.file, buffer)

    # Create model record
    model_data = MLModelCreate(
        name=name,
        display_name=display_name,
        description=description,
        model_type=model_type,
        framework=framework,
        model_path=str(model_path.relative_to(settings.STORAGE_PATH)),
        config_path=str(config_path.relative_to(settings.STORAGE_PATH)) if config_path else None,
        version=version,
        confidence_threshold=confidence_threshold
    )

    service = MLModelService(db)
    try:
        return await service.create_model(model_data)
    except ValueError as e:
        # Cleanup uploaded files on error
        if model_path.exists():
            model_path.unlink()
        if config_path and config_path.exists():
            config_path.unlink()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/", response_model=List[MLModelResponse])
async def list_ml_models(
        model_type: Optional[ModelType] = Query(None, description="Filter by model type"),
        active_only: bool = Query(True, description="Show only active models"),
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=500),
        db: AsyncSession = Depends(get_db),
):
    """Get list of ML models."""
    service = MLModelService(db)
    return await service.get_models(model_type, active_only, skip, limit)


@router.get("/{model_id}", response_model=MLModelResponse)
async def get_ml_model(
        model_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Get ML model by ID."""
    service = MLModelService(db)
    model = await service.get_model(model_id)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with id {model_id} not found"
        )
    return model


@router.patch("/{model_id}", response_model=MLModelResponse)
async def update_ml_model(
        model_id: int,
        model_in: MLModelUpdate,
        db: AsyncSession = Depends(get_db),
):
    """Update ML model."""
    service = MLModelService(db)
    model = await service.update_model(model_id, model_in)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with id {model_id} not found"
        )
    return model


@router.delete("/{model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_ml_model(
        model_id: int,
        db: AsyncSession = Depends(get_db),
):
    """Delete ML model."""
    service = MLModelService(db)
    deleted = await service.delete_model(model_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with id {model_id} not found"
        )

from backend.app.schemas.ml_model import NetworkExportRequest
import httpx

@router.post("/{model_id}/export-network")
async def export_network(
        model_id: int,
        request: NetworkExportRequest,
        db: AsyncSession = Depends(get_db),
):
    """Send model file to another device via network."""
    service = MLModelService(db)
    model = await service.get_model(model_id)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with id {model_id} not found"
        )
    
    file_path = Path(settings.STORAGE_PATH) / model.model_path
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Model file not found on disk")
        
    try:
        # We assume the target accepts a multipart/form-data file upload.
        async with httpx.AsyncClient(timeout=300.0) as client:
            with open(file_path, "rb") as f:
                files = {'file': (file_path.name, f, 'application/octet-stream')}
                response = await client.post(request.target_url, files=files)
                response.raise_for_status()
                
        return {"message": f"Successfully sent weights to {request.target_url}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send to {request.target_url}: {str(e)}")
