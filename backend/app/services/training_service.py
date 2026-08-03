from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.repositories.training import TrainingJobRepository
from backend.app.models.training import TrainingJob, TrainingStatus
from backend.app.schemas.training import TrainingCreate, TrainingResponse
from backend.app.workers.training_worker import run_training_task, run_auto_label_task

class TrainingService:
    def __init__(self, session: AsyncSession):
        self.repo = TrainingJobRepository(TrainingJob, session)

    async def create_training_job(self, data: TrainingCreate) -> TrainingJob:
        job_data = data.model_dump()
        job = await self.repo.create(job_data)
        
        # Start Celery task
        celery_task = run_training_task.delay(job.id)
        job.celery_task_id = celery_task.id
        await self.repo.session.commit()
        
        return job

    async def create_auto_label_job(self, dataset_id: int) -> TrainingJob:
        job_data = {
            "dataset_id": dataset_id,
            "model_name": "auto-label-yolo",
            "epochs": 30,
            "batch_size": 8,
            "imgsz": 640
        }
        job = await self.repo.create(job_data)
        
        # Start Celery task
        celery_task = run_auto_label_task.delay(job.id)
        job.celery_task_id = celery_task.id
        await self.repo.session.commit()
        
        return job

    async def get_job(self, job_id: int) -> Optional[TrainingJob]:
        return await self.repo.get(job_id)

    async def get_dataset_jobs(self, dataset_id: int) -> List[TrainingJob]:
        return await self.repo.get_by_dataset(dataset_id)
