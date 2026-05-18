from typing import List, Optional
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.repositories.export import ExportJobRepository
from backend.app.repositories.dataset import DatasetRepository
from backend.app.repositories.task import TaskRepository
from backend.app.models.export import ExportJob, ExportStatus, ExportFormat
from backend.app.models.dataset import Dataset
from backend.app.models.task import Task
from backend.app.schemas.export import (
    ExportRequest,
    ExportJobResponse,
    ExportProgress
)
from backend.app.workers.export_worker import create_export_task
from backend.app.services.storage_service import StorageService


class ExportService:
    """Business logic for data export."""

    def __init__(self, session: AsyncSession):
        self.export_repo = ExportJobRepository(ExportJob, session)
        self.dataset_repo = DatasetRepository(Dataset, session)
        self.task_repo = TaskRepository(Task, session)
        self.storage = StorageService()

    async def create_export(self, request: ExportRequest) -> ExportJobResponse:
        """Create new export job."""

        # Validate datasets exists
        dataset = await self.dataset_repo.get(request.dataset_id)
        if not dataset:
            raise ValueError(f"Dataset {request.dataset_id} not found")

        # Validate task if specified
        if request.task_id:
            task = await self.task_repo.get(request.task_id)
            if not task:
                raise ValueError(f"Task {request.task_id} not found")

        # Validate split ratios
        if request.split:
            total = request.split.train + request.split.val + request.split.test
            if abs(total - 1.0) > 0.01:
                raise ValueError(f"Split ratios must sum to 1.0, got {total}")

        # Create export job
        job_data = {
            "format": request.format,
            "status": ExportStatus.PENDING,
            "dataset_id": request.dataset_id,
            "task_id": request.task_id,
            "parameters": request.model_dump(exclude={"format", "dataset_id", "task_id"})
        }

        job = await self.export_repo.create(job_data)

        # Start Celery task
        celery_task = create_export_task.delay(job.id)

        # Update job with Celery task ID
        job.celery_task_id = celery_task.id
        await self.export_repo.session.commit()

        return ExportJobResponse.model_validate(job)

    async def get_export(self, export_id: int) -> Optional[ExportJobResponse]:
        """Get export job by ID."""
        job = await self.export_repo.get(export_id)
        if job:
            return ExportJobResponse.model_validate(job)
        return None

    async def get_exports(
            self,
            dataset_id: Optional[int] = None,
            status: Optional[ExportStatus] = None,
            format: Optional[ExportFormat] = None,
            skip: int = 0,
            limit: int = 100
    ) -> List[ExportJobResponse]:
        """Get list of export jobs with filters."""

        if dataset_id:
            jobs = await self.export_repo.get_by_dataset(dataset_id, skip, limit)
        elif status:
            jobs = await self.export_repo.get_by_status(status, skip, limit)
        elif format:
            jobs = await self.export_repo.get_by_format(format, skip, limit)
        else:
            jobs = await self.export_repo.get_multi(skip, limit)

        return [ExportJobResponse.model_validate(job) for job in jobs]

    async def get_export_progress(self, export_id: int) -> Optional[ExportProgress]:
        """Get export job progress."""
        job = await self.export_repo.get(export_id)
        if not job:
            return None

        progress = 0.0
        if job.total_images > 0:
            # For exports, we don't track image-by-image progress in the worker
            # So we estimate based on status
            if job.status == ExportStatus.COMPLETED:
                progress = 100.0
            elif job.status == ExportStatus.RUNNING:
                progress = 50.0  # Arbitrary midpoint
            elif job.status == ExportStatus.PENDING:
                progress = 0.0

        return ExportProgress(
            job_id=export_id,
            status=job.status,
            progress_percentage=progress,
            processed_images=job.total_images if job.status == ExportStatus.COMPLETED else 0,
            total_images=job.total_images
        )

    async def download_export(self, export_id: int) -> Optional[Path]:
        """Get path to exported file for download."""
        job = await self.export_repo.get(export_id)

        if not job or job.status != ExportStatus.COMPLETED or not job.file_path:
            return None

        file_path = self.storage.storage_root / job.file_path

        if not file_path.exists():
            return None

        return file_path

    async def delete_export(self, export_id: int) -> bool:
        """Delete export job and associated files."""
        job = await self.export_repo.get(export_id)
        if not job:
            return False

        # Delete exported file if exists
        if job.file_path:
            file_path = self.storage.storage_root / job.file_path
            if file_path.exists():
                file_path.unlink()

            # Delete export directory
            export_dir = file_path.parent / file_path.stem
            if export_dir.exists():
                import shutil
                shutil.rmtree(export_dir)

        # Delete job record
        return await self.export_repo.delete(export_id)

    async def cancel_export(self, export_id: int) -> bool:
        """Cancel running export job."""
        job = await self.export_repo.get(export_id)
        if not job or job.status not in [ExportStatus.PENDING, ExportStatus.RUNNING]:
            return False

        # Revoke Celery task
        if job.celery_task_id:
            from backend.app.workers.celery_app import celery_app
            celery_app.control.revoke(job.celery_task_id, terminate=True)

        # Update job status
        job.status = ExportStatus.CANCELLED
        job.completed_at = datetime.now(timezone.utc)
        await self.export_repo.session.commit()

        return True
