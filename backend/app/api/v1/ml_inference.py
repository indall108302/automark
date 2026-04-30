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
    # This will trigger a Celery task similar to auto-annotate but for tracking
    from backend.app.workers.analysis_worker import auto_annotate_task
    
    # We use our refined Analysis Worker with tracking mode
    task = auto_annotate_task.delay(
        job_id=0, # Need to create a real Job record here in production
        model_id=request.model_id,
        image_ids=[], # Should be resolved from dataset_id
        parameters={
            "mode": "tracking",
            "prompts": request.prompts,
            "start_frame_idx": request.start_frame_idx,
            "max_frame_num_to_track": request.max_frame_num_to_track
        }
    )
    
    return TrackResponse(
        job_id=task.id,
        message="Tracking task started"
    )
