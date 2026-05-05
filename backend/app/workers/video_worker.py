import asyncio
import os
from typing import Dict, Any, Optional

from backend.app.workers.celery_app import celery_app
from backend.app.db.session import SessionManager
from backend.app.services.video_service import VideoService
from backend.app.models.dataset import Dataset


@celery_app.task(bind=True, name="video.process_to_dataset")
def process_video_task(
    self,
    dataset_id: int,
    video_path: str,
    fps: Optional[float] = None,
    max_frames: Optional[int] = None
):
    """
    Celery task to extract frames from video and add them to a dataset.
    """
    return asyncio.run(process_video_async(self, dataset_id, video_path, fps, max_frames))


async def process_video_async(
    task,
    dataset_id: int,
    video_path: str,
    fps: Optional[float] = None,
    max_frames: Optional[int] = None
):
    """Async implementation of video processing."""
    from backend.app.db.session import sessionmanager
    if sessionmanager.session_factory is None:
        sessionmanager.init_db()

    async with sessionmanager.session_factory() as session:
        # Check dataset
        dataset = await session.get(Dataset, dataset_id)
        if not dataset:
            return {"error": "Dataset not found"}

        try:
            video_service = VideoService(session)
            
            # Start processing
            frame_count = await video_service.process_video_to_dataset(
                dataset_id=dataset_id,
                video_path=video_path,
                fps=fps,
                max_frames=max_frames
            )
            
            # Update dataset metadata
            dataset.is_sequence = True
            dataset.source_path = video_path
            await session.commit()
            
            # Cleanup source video
            if os.path.exists(video_path):
                os.unlink(video_path)

            return {
                "status": "completed",
                "dataset_id": dataset_id,
                "frames_extracted": frame_count
            }

        except Exception as e:
            await session.rollback()
            return {"status": "failed", "error": str(e)}
