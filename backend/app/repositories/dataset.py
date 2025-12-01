from backend.app.repositories.base import BaseRepository
from backend.app.models.dataset import Dataset


class DatasetRepository(BaseRepository[Dataset]):
    """Dataset-specific repository methods."""
    pass
