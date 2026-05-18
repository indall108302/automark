from typing import List, Optional
from sqlalchemy import select
from backend.app.repositories.base import BaseRepository
from backend.app.models.training import TrainingJob

class TrainingJobRepository(BaseRepository[TrainingJob]):
    """Repository for TrainingJob operations."""
    
    async def get_by_dataset(self, dataset_id: int) -> List[TrainingJob]:
        query = select(self.model).where(self.model.dataset_id == dataset_id).order_by(self.model.created_at.desc())
        result = await self.session.execute(query)
        return list(result.scalars().all())
