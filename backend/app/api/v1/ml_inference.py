from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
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
    try:
        # 1. Get image info
        image = await db.get(Image, request.image_id)
        if not image:
            raise HTTPException(status_code=404, detail=f"Image ID {request.image_id} not found")

        # 2. Get model info
        ml_model_db = await db.get(MLModel, request.model_id)
        if not ml_model_db:
            # Fallback: if model_id 1 is requested but default is missing, try getting any active model
            from sqlalchemy import select
            res = await db.execute(select(MLModel).where(MLModel.is_active == True))
            ml_model_db = res.scalars().first()
            if not ml_model_db:
                raise HTTPException(status_code=404, detail=f"Model ID {request.model_id} not found in database")

        # 3. Load model via manager
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        sam_model = model_manager.load_sam2(
            ml_model_db.id,
            ml_model_db.model_path,
            device=device
        )

        # 4. Prepare inputs
        point_coords = None
        point_labels = None
        if request.points:
            point_coords = np.array([[p.x, p.y] for p in request.points], dtype=np.float32)
            point_labels = np.array([p.label for p in request.points], dtype=np.int32)

        box = None
        if request.boxes and len(request.boxes) > 0:
            b = request.boxes[0]
            box = np.array([b.x1, b.y1, b.x2, b.y2], dtype=np.float32)

        # 5. Get local image path
        local_path = await storage_service.get_image_full_path_local(image.file_path)
        
        # 6. Run SAM2.1 prediction
        if request.text_prompt:
            res = sam_model.predict_text(str(local_path), request.text_prompt)
            results = res.get("results", [])
            if results:
                best = max(results, key=lambda x: x["score"])
                return PredictResponse(
                    mask_polygon=best["polygon"],
                    confidence=best["score"]
                )
            return PredictResponse(mask_polygon=[], confidence=0.0)

        sam_model.set_image(str(local_path))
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

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print("=" * 60)
        print("ERROR IN PREDICT_INTERACTIVE:")
        traceback.print_exc()
        print("=" * 60)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {type(e).__name__}: {str(e)}"
        )


@router.post("/track", response_model=TrackResponse)
async def start_video_tracking(
        request: TrackRequest,
        background_tasks: BackgroundTasks,
        db: AsyncSession = Depends(get_db)
):
    """
    Start asynchronous video tracking across a dataset sequence.
    """
    from backend.app.workers.analysis_worker import auto_annotate_task, auto_annotate_async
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
    
    params = {
        "mode": "tracking",
        "prompts": request.prompts,
        "start_frame_idx": request.start_frame_idx,
        "max_frame_num_to_track": request.max_frame_num_to_track
    }

    # 3. Trigger Task via BackgroundTasks (or Celery fallback)
    try:
        task = auto_annotate_task.delay(
            job_id=job.id,
            model_id=request.model_id,
            image_ids=image_ids,
            parameters=params
        )
        job.celery_task_id = task.id
    except Exception as cel_err:
        print(f"Celery queue dispatch notice ({cel_err}). Processing tracking via FastAPI BackgroundTasks.")
        
        class DummyTask:
            request = type("Req", (), {"id": f"bg_track_{job.id}"})()

        async def run_tracking_bg():
            await auto_annotate_async(
                DummyTask(),
                job.id,
                request.model_id,
                image_ids,
                params
            )

        background_tasks.add_task(lambda: asyncio.run(run_tracking_bg()))
        job.celery_task_id = f"bg_track_{job.id}"
    
    await db.commit()
    
    return TrackResponse(
        job_id=job.id,
        message="Tracking task started"
    )
