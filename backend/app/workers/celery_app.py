from celery import Celery
from celery.schedules import crontab
from backend.app.core.config import settings

celery_app = Celery(
    "automark_worker",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "backend.app.workers.analysis_worker",
        "backend.app.workers.export_worker",
        "backend.app.workers.maintenance_worker",
        "backend.app.workers.video_worker",
        "backend.app.workers.training_worker",
    ]
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=43200,  # 12 hours
    task_soft_time_limit=42000,  # ~11.5 hours

    beat_schedule={
        'cleanup-old-exports': {
            'task': 'maintenance.cleanup_exports',
            'schedule': crontab(hour=2, minute=0),  # Daily at 2 AM
            'args': (7,)  # 7 days
        },
    }
)
