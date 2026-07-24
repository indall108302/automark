from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, BackgroundTasks, Query
import shutil
import os
import tempfile
import zipfile
import mimetypes
import uuid
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from backend.app.core.config import settings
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


@router.post("/with-file", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def create_dataset_with_file(
        background_tasks: BackgroundTasks,
        name: str = Form(...),
        description: str = Form(None),
        file: UploadFile = File(...),
        db: AsyncSession = Depends(get_db),
):
    """Create dataset and upload archive or video."""
    # Determine type
    filename = file.filename.lower()
    is_video = False
    content_type = file.content_type
    
    video_extensions = (".mp4", ".avi", ".mov", ".mkv", ".webm", ".mpeg", ".mpg")
    
    if content_type and content_type.startswith("video/"):
        is_video = True
    elif filename.endswith(video_extensions):
        is_video = True
        
    print(f"DEBUG: Uploaded file {file.filename}, content_type: {content_type}, is_video: {is_video}")
        
    dataset_in = DatasetCreate(
        name=name,
        description=description,
        is_sequence=is_video
    )
    
    # Create dataset
    dataset_service = DatasetService(db)
    dataset = await dataset_service.create_dataset(dataset_in)
    
    # Save file to shared storage for workers
    tmp_dir = Path(settings.STORAGE_PATH) / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    
    suffix = os.path.splitext(file.filename)[1].lower()
    tmp_path = str(tmp_dir / f"{uuid.uuid4()}{suffix}")
    
    with open(tmp_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    if is_video:
        print(f"DEBUG: Starting video processing task for dataset {dataset.id}")
        background_tasks.add_task(process_video_background, dataset.id, tmp_path)
    elif filename.endswith(".zip") or content_type == "application/zip":
        print(f"DEBUG: Starting ZIP processing task for dataset {dataset.id}")
        background_tasks.add_task(process_zip_archive, dataset.id, tmp_path)
    else:
        # If unknown type, cleanup and error
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {file.filename}. Please upload a Video or a ZIP archive."
        )

    return dataset

async def process_video_background(dataset_id: int, video_path: str):
    """Extract frames from video in background task."""
    from backend.app.db.session import sessionmanager
    from backend.app.services.video_service import VideoService
    from backend.app.models.dataset import Dataset
    
    if sessionmanager.session_factory is None:
        sessionmanager.init_db()
        
    async with sessionmanager.session_factory() as session:
        try:
            print(f"DEBUG: Extracting frames for dataset {dataset_id} from {video_path}")
            video_service = VideoService(session)
            frame_count = await video_service.process_video_to_dataset(
                dataset_id=dataset_id,
                video_path=video_path
            )
            dataset = await session.get(Dataset, dataset_id)
            if dataset:
                dataset.is_sequence = True
                await session.commit()
            print(f"DEBUG: Successfully extracted {frame_count} frames for dataset {dataset_id}")
        except Exception as e:
            print(f"ERROR: Failed to process video for dataset {dataset_id}: {e}")
        finally:
            if os.path.exists(video_path):
                os.unlink(video_path)

async def process_zip_archive(dataset_id: int, zip_path: str):
    """Extract zip and upload images."""
    from backend.app.db.session import sessionmanager
    
    if sessionmanager.session_factory is None:
        sessionmanager.init_db()
    
    async with sessionmanager.session_factory() as session:
        image_service = ImageService(session)
        
        with tempfile.TemporaryDirectory() as extract_dir:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
                
            for root, _, files in os.walk(extract_dir):
                for file_name in files:
                    file_path = os.path.join(root, file_name)
                    mime_type, _ = mimetypes.guess_type(file_path)
                    
                    if mime_type and mime_type.startswith('image/'):
                        with open(file_path, "rb") as f:
                            from fastapi import UploadFile
                            import io
                            file_obj = UploadFile(
                                filename=file_name,
                                file=io.BytesIO(f.read()),
                                headers={"content-type": mime_type}
                            )
                            await image_service.upload_image(dataset_id, file_obj)
                            
    if os.path.exists(zip_path):
        os.unlink(zip_path)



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
async def list_dataset_images(
        dataset_id: int,
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=10000),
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
