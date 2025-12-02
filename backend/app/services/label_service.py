from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.repositories.label import LabelRepository
from backend.app.repositories.dataset import DatasetRepository
from backend.app.models.label import Label
from backend.app.models.dataset import Dataset
from backend.app.schemas.label import LabelCreate, LabelUpdate, LabelResponse, LabelWithStats


class LabelService:
    """Business logic for labels."""

    def __init__(self, session: AsyncSession):
        self.label_repo = LabelRepository(Label, session)
        self.dataset_repo = DatasetRepository(Dataset, session)

    async def create_label(self, label_in: LabelCreate) -> LabelResponse:
        """Create new label."""
        # Check if datasets exists
        dataset = await self.dataset_repo.get(label_in.dataset_id)
        if not dataset:
            raise ValueError(f"Dataset with id {label_in.dataset_id} not found")

        # Check if label name already exists in datasets
        existing = await self.label_repo.get_by_name(label_in.dataset_id, label_in.name)
        if existing:
            raise ValueError(f"Label '{label_in.name}' already exists in datasets")

        label = await self.label_repo.create(label_in.model_dump())
        return LabelResponse.model_validate(label)

    async def get_dataset_labels(self, dataset_id: int, with_stats: bool = False) -> List[LabelResponse]:
        """Get all labels for a datasets."""
        labels = await self.label_repo.get_by_dataset(dataset_id)

        if with_stats:
            result = []
            for label in labels:
                count = await self.label_repo.count_annotations(label.id)
                label_data = LabelWithStats.model_validate(label)
                label_data.annotation_count = count
                result.append(label_data)
            return result

        return [LabelResponse.model_validate(label) for label in labels]

    async def get_label(self, label_id: int) -> Optional[LabelResponse]:
        """Get label by ID."""
        label = await self.label_repo.get(label_id)
        if label:
            return LabelResponse.model_validate(label)
        return None

    async def update_label(self, label_id: int, label_in: LabelUpdate) -> Optional[LabelResponse]:
        """Update label."""
        label = await self.label_repo.get(label_id)
        if not label:
            return None

        # Check name uniqueness if name is being updated
        if label_in.name and label_in.name != label.name:
            existing = await self.label_repo.get_by_name(label.dataset_id, label_in.name)
            if existing:
                raise ValueError(f"Label '{label_in.name}' already exists in datasets")

        updated_label = await self.label_repo.update(
            label, label_in.model_dump(exclude_unset=True)
        )
        return LabelResponse.model_validate(updated_label)

    async def delete_label(self, label_id: int) -> bool:
        """Delete label."""
        return await self.label_repo.delete(label_id)
