from app.repositories.base import BaseRepository
from app.models.dataset import Dataset


class DatasetRepository(BaseRepository[Dataset]):
    """Dataset-specific repository methods."""
    pass
