from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
import numpy as np

from backend.app.db.session import get_db
from backend.app.models.image import Image
from backend.app.models.ml_model import MLModel
from backend.app.schemas.ml_inference import PredictRequest, PredictResponse, TrackRequest, TrackResponse
from backend.app.services.storage_service import storage_service
from backend.app import model_manager

router = APIRouter(prefix="/ml", tags=["ml-inference"])


@router.post("/predict", response_model=PredictResponse)
async def predict_interactive(
        request: PredictRequest,
        db: AsyncSession = Depends(get_db)
):
    """
    Interactive prediction for a single image snapshot.
    Supports point clicks and bounding boxes.
    """
    # 1. Get image info
    image = await db.get(Image, request.image_id)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")

    # 2. Get model info
    ml_model_db = await db.get(MLModel, request.model_id)
    if not ml_model_db:
        raise HTTPException(status_code=404, detail="Model not found")

    # 3. Load model via manager
    sam_model = model_manager.load_sam2(
        request.model_id,
        ml_model_db.model_path,
        device="cuda"
    )

    # 4. Prepare inputs
    point_coords = None
    point_labels = None
    if request.points:
        point_coords = np.array([[p.x, p.y] for p in request.points], dtype=np.float32)
        point_labels = np.array([p.label for p in request.points], dtype=np.int32)

    box = None
    if request.boxes and len(request.boxes) > 0:
        # Currently SAM2 predictor handles one box or multiple, 
        # but for interactive we usually take the last/active one.
        b = request.boxes[0]
        box = np.array([b.x1, b.y1, b.x2, b.y2], dtype=np.float32)

    try:
        # 5. Get local image path
        local_path = await storage_service.get_image_full_path_local(image.file_path)
        
        # 6. Set image in predictor
        sam_model.set_image(str(local_path))
        
        # 7. Run prediction
        result = sam_model.predict_interactive(
            point_coords=point_coords,
            point_labels=point_labels,
            box=box,
            use_previous_logits=request.use_previous_logits
        )

        return PredictResponse(
            mask_polygon=result["polygon"],
            confidence=result["score"]
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}"
        )


@router.post("/track", response_model=TrackResponse)
async def start_video_tracking(
        request: TrackRequest,
        db: AsyncSession = Depends(get_db)
):
    """
    Start asynchronous video tracking across a dataset sequence.
    """
    from backend.app.workers.analysis_worker import auto_annotate_task
    from backend.app.repositories.image import ImageRepository
    from backend.app.repositories.ml_model import AnalysisJobRepository
    from backend.app.models.ml_model import AnalysisJob, AnalysisJobStatus
    
    # 1. Get ALL images for this dataset to ensure indices match frame numbers
    image_repo = ImageRepository(Image, db)
    all_images = await image_repo.get_by_dataset(request.dataset_id, limit=50000)
    
    if not all_images:
        raise HTTPException(status_code=400, detail="Dataset is empty")
        
    # Sort images exactly as the worker and UI do
    all_images = sorted(all_images, key=lambda x: x.original_filename)
    image_ids = [img.id for img in all_images]
    
    # Validate start_frame_idx
    if request.start_frame_idx >= len(image_ids):
        raise HTTPException(status_code=400, detail="start_frame_idx out of range")
    
    # 2. Create AnalysisJob
    actual_track_count = request.max_frame_num_to_track or (len(image_ids) - request.start_frame_idx)
    
    job_repo = AnalysisJobRepository(AnalysisJob, db)
    job_data = {
        "job_type": "tracking",
        "status": AnalysisJobStatus.PENDING,
        "model_id": request.model_id,
        "dataset_id": request.dataset_id,
        "parameters": request.model_dump(),
        "total_items": actual_track_count
    }
    job = await job_repo.create(job_data)
    
    # 3. Trigger Celery Task
    task = auto_annotate_task.delay(
        job_id=job.id,
        model_id=request.model_id,
        image_ids=image_ids,
        parameters={
            "mode": "tracking",
            "prompts": request.prompts,
            "start_frame_idx": request.start_frame_idx,
            "max_frame_num_to_track": request.max_frame_num_to_track
        }
    )
    
    # 4. Save Celery Task ID
    job.celery_task_id = task.id
    await db.commit()
    
    return TrackResponse(
        job_id=job.id,
        message="Tracking task started"
    )
