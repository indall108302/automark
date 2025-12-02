from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.repositories.dataset import DatasetRepository
from backend.app.schemas.dataset import DatasetCreate, DatasetUpdate, DatasetResponse
from backend.app.models.dataset import Dataset


class DatasetService:
    """Business logic for datasets."""

    def __init__(self, session: AsyncSession):
        self.repository = DatasetRepository(Dataset, session)

    async def create_dataset(self, dataset_in: DatasetCreate) -> DatasetResponse:
        """Create new datasets."""
        dataset = await self.repository.create(dataset_in.model_dump())
        return DatasetResponse.model_validate(dataset)

    async def get_dataset(self, dataset_id: int) -> Optional[DatasetResponse]:
        """Get datasets by ID."""
        dataset = await self.repository.get(dataset_id)
        if dataset:
            return DatasetResponse.model_validate(dataset)
        return None

    async def get_datasets(
            self, skip: int = 0, limit: int = 100
    ) -> List[DatasetResponse]:
        """Get list of datasets with pagination."""
        datasets = await self.repository.get_multi(skip=skip, limit=limit)
        return [DatasetResponse.model_validate(d) for d in datasets]

    async def update_dataset(
            self, dataset_id: int, dataset_in: DatasetUpdate
    ) -> Optional[DatasetResponse]:
        """Update datasets."""
        dataset = await self.repository.get(dataset_id)
        if not dataset:
            return None

        updated_dataset = await self.repository.update(
            dataset, dataset_in.model_dump(exclude_unset=True)
        )
        return DatasetResponse.model_validate(updated_dataset)

    async def delete_dataset(self, dataset_id: int) -> bool:
        """Delete datasets."""
        return await self.repository.delete(dataset_id)
