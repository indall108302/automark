from backend.app.workers.celery_app import celery_app
from backend.app.services.storage_service import StorageService


@celery_app.task(name="maintenance.cleanup_exports")
def cleanup_old_exports_task(days: int = 7):
    """Celery task to cleanup old export files."""
    storage = StorageService()
    deleted_count = storage.cleanup_old_exports(days)

    return {
        "status": "completed",
        "deleted_count": deleted_count,
        "days": days
    }
