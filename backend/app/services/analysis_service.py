from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.repositories.ml_model import MLModelRepository, AnalysisJobRepository
from backend.app.repositories.image import ImageRepository
from backend.app.repositories.dataset import DatasetRepository
from backend.app.repositories.task import TaskRepository, TaskImageRepository
from backend.app.models.ml_model import MLModel, AnalysisJob, AnalysisJobStatus, ModelType
from backend.app.models.image import Image
from backend.app.models.dataset import Dataset
from backend.app.models.task import Task, TaskImage
from backend.app.schemas.ml_model import MLModelCreate, MLModelUpdate, MLModelResponse
from backend.app.schemas.analysis import (
    AutoAnnotateRequest,
    AnalysisJobResponse,
    AnalysisJobProgress
)
from backend.app.workers.analysis_worker import auto_annotate_task


class MLModelService:
    """Business logic for ML models."""

    def __init__(self, session: AsyncSession):
        self.model_repo = MLModelRepository(MLModel, session)

    async def create_model(self, model_in: MLModelCreate) -> MLModelResponse:
        """Register new ML model."""
        # Check if name exists
        existing = await self.model_repo.get_by_name(model_in.name)
        if existing:
            raise ValueError(f"Model with name '{model_in.name}' already exists")

        model = await self.model_repo.create(model_in.model_dump())
        return MLModelResponse.model_validate(model)

    async def get_models(
            self,
            model_type: Optional[ModelType] = None,
            active_only: bool = True,
            skip: int = 0,
            limit: int = 100
    ) -> List[MLModelResponse]:
        """Get list of models."""
        if model_type:
            models = await self.model_repo.get_by_type(model_type, active_only)
        else:
            models = await self.model_repo.get_multi(skip, limit)

        return [MLModelResponse.model_validate(m) for m in models]

    async def get_model(self, model_id: int) -> Optional[MLModelResponse]:
        """Get model by ID."""
        model = await self.model_repo.get(model_id)
        if model:
            return MLModelResponse.model_validate(model)
        return None

    async def update_model(
            self,
            model_id: int,
            model_in: MLModelUpdate
    ) -> Optional[MLModelResponse]:
        """Update model."""
        model = await self.model_repo.get(model_id)
        if not model:
            return None

        updated_model = await self.model_repo.update(
            model, model_in.model_dump(exclude_unset=True)
        )
        return MLModelResponse.model_validate(updated_model)

    async def delete_model(self, model_id: int) -> bool:
        """Delete model."""
        return await self.model_repo.delete(model_id)


class AnalysisService:
    """Business logic for ML analysis."""

    def __init__(self, session: AsyncSession):
        self.job_repo = AnalysisJobRepository(AnalysisJob, session)
        self.model_repo = MLModelRepository(MLModel, session)
        self.image_repo = ImageRepository(Image, session)
        self.dataset_repo = DatasetRepository(Dataset, session)
        self.task_repo = TaskRepository(Task, session)
        self.task_image_repo = TaskImageRepository(TaskImage, session)

    async def start_auto_annotation(
            self,
            request: AutoAnnotateRequest
    ) -> AnalysisJobResponse:
        """Start automatic annotation job."""

        # Validate model exists
        model = await self.model_repo.get(request.model_id)
        if not model:
            raise ValueError(f"Model {request.model_id} not found")

        # Get image IDs
        image_ids = []
        dataset_id = None
        task_id = None

        if request.image_ids:
            # Use specific images
            image_ids = request.image_ids
        elif request.task_id:
            # Get images from task
            task_images = await self.task_image_repo.get_by_task(request.task_id, limit=10000)
            image_ids = [ti.image_id for ti in task_images]
            task_id = request.task_id
        elif request.dataset_id:
            # Get images from datasets
            images = await self.image_repo.get_by_dataset(request.dataset_id, limit=10000)
            image_ids = [img.id for img in images]
            dataset_id = request.dataset_id
        else:
            raise ValueError("Must specify image_ids, task_id, or dataset_id")

        if not image_ids:
            raise ValueError("No images found to annotate")

        # Create analysis job
        job_data = {
            "job_type": "auto_annotate",
            "status": AnalysisJobStatus.PENDING,
            "model_id": request.model_id,
            "dataset_id": dataset_id,
            "task_id": task_id,
            "parameters": request.model_dump(),
            "total_items": len(image_ids)
        }

        job = await self.job_repo.create(job_data)

        # Start Celery task
        celery_task = auto_annotate_task.delay(
            job.id,
            request.model_id,
            image_ids,
            request.model_dump()
        )

        # Update job with Celery task ID
        job.celery_task_id = celery_task.id
        await self.job_repo.session.commit()

        return AnalysisJobResponse.model_validate(job)

    async def get_job(self, job_id: int) -> Optional[AnalysisJobResponse]:
        """Get analysis job by ID."""
        job = await self.job_repo.get(job_id)
        if job:
            return AnalysisJobResponse.model_validate(job)
        return None

    async def get_job_progress(self, job_id: int) -> Optional[AnalysisJobProgress]:
        """Get job progress."""
        job = await self.job_repo.get(job_id)
        if not job:
            return None

        progress = 0.0
        if job.total_items > 0:
            progress = (job.processed_items / job.total_items) * 100

        # Estimate time remaining
        estimated_time = None
        if job.status == AnalysisJobStatus.RUNNING and job.processed_items > 0:
            from datetime import datetime, timezone
            now = datetime.now(timezone.utc)
            # Ensure job.started_at is also aware or both are naive
            started_at = job.started_at
            if started_at.tzinfo is None:
                started_at = started_at.replace(tzinfo=timezone.utc)
            
            elapsed = (now - started_at).total_seconds()
            rate = job.processed_items / elapsed if elapsed > 0 else 0
            remaining_items = job.total_items - job.processed_items
            estimated_time = int(remaining_items / rate) if rate > 0 else None

        return AnalysisJobProgress(
            job_id=job_id,
            status=job.status,
            progress_percentage=round(progress, 2),
            processed_items=job.processed_items,
            total_items=job.total_items,
            estimated_time_remaining=estimated_time,
            current_action=job.current_action
        )

    async def get_jobs(
            self,
            status: Optional[AnalysisJobStatus] = None,
            skip: int = 0,
            limit: int = 100
    ) -> List[AnalysisJobResponse]:
        """Get list of jobs."""
        if status:
            jobs = await self.job_repo.get_by_status(status, skip, limit)
        else:
            jobs = await self.job_repo.get_multi(skip, limit)

        return [AnalysisJobResponse.model_validate(job) for job in jobs]

    async def cancel_job(self, job_id: int) -> bool:
        """Cancel running job."""
        job = await self.job_repo.get(job_id)
        if not job or job.status not in [AnalysisJobStatus.PENDING, AnalysisJobStatus.RUNNING]:
            return False

        # Revoke Celery task
        if job.celery_task_id:
            from backend.app.workers.celery_app import celery_app
            celery_app.control.revoke(job.celery_task_id, terminate=True)

        # Update job status
        job.status = AnalysisJobStatus.CANCELLED
        from datetime import datetime, timezone
        job.completed_at = datetime.now(timezone.utc)
        await self.job_repo.session.commit()

        return True
