import uuid
import aiofiles
from pathlib import Path
from typing import Optional
from fastapi import UploadFile

from backend.app.core.config import settings


class StorageService:
    """Service for managing file storage."""

    def __init__(self):
        self.storage_root = Path(settings.STORAGE_PATH)
        self.storage_root.mkdir(parents=True, exist_ok=True)

        # Create subdirectories
        (self.storage_root / "datasets").mkdir(exist_ok=True)
        (self.storage_root / "models").mkdir(exist_ok=True)
        (self.storage_root / "exports").mkdir(exist_ok=True)

    def get_dataset_path(self, dataset_id: int) -> Path:
        """Get storage path for a specific datasets."""
        dataset_path = self.storage_root / "datasets" / str(dataset_id) / "images"
        dataset_path.mkdir(parents=True, exist_ok=True)
        return dataset_path

    def generate_unique_filename(self, original_filename: str) -> str:
        """Generate unique filename preserving extension."""
        ext = Path(original_filename).suffix
        unique_name = f"{uuid.uuid4()}{ext}"
        return unique_name

    async def save_image(
            self,
            file: UploadFile,
            dataset_id: int,
            unique_filename: Optional[str] = None
    ) -> tuple[str, str, int]:
        """
        Save uploaded image to storage.

        Returns:
            tuple: (stored_filename, relative_path, file_size)
        """
        if unique_filename is None:
            unique_filename = self.generate_unique_filename(file.filename)

        # Get datasets storage path
        dataset_path = self.get_dataset_path(dataset_id)
        file_path = dataset_path / unique_filename

        # Save file asynchronously
        file_size = 0
        async with aiofiles.open(file_path, 'wb') as f:
            while chunk := await file.read(1024 * 1024):  # Read in 1MB chunks
                await f.write(chunk)
                file_size += len(chunk)

        # Calculate relative path from storage root
        relative_path = str(file_path.relative_to(self.storage_root))

        return unique_filename, relative_path, file_size

    def get_image_full_path(self, relative_path: str) -> Path:
        """Get full filesystem path for image."""
        return self.storage_root / relative_path

    async def delete_image(self, relative_path: str) -> bool:
        """Delete image file from storage."""
        try:
            file_path = self.get_image_full_path(relative_path)
            if file_path.exists():
                file_path.unlink()
                return True
            return False
        except Exception:
            return False

    def get_dataset_storage_info(self, dataset_id: int) -> dict:
        """Get storage statistics for a datasets."""
        dataset_path = self.get_dataset_path(dataset_id)

        total_size = 0
        file_count = 0

        if dataset_path.exists():
            for file in dataset_path.iterdir():
                if file.is_file():
                    total_size += file.stat().st_size
                    file_count += 1

        return {
            "total_files": file_count,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "path": str(dataset_path)
        }

    def get_export_path(self, export_id: int) -> Path:
        """Get export directory path."""
        export_path = self.storage_root / "exports" / f"export_{export_id}"
        export_path.mkdir(parents=True, exist_ok=True)
        return export_path

    def cleanup_old_exports(self, days: int = 7) -> int:
        """
        Remove export files older than specified days.
        Returns count of deleted exports.
        """
        import time
        from datetime import timedelta

        exports_dir = self.storage_root / "exports"
        if not exports_dir.exists():
            return 0

        cutoff_time = time.time() - timedelta(days=days).total_seconds()
        deleted_count = 0

        for export_path in exports_dir.iterdir():
            if export_path.stat().st_mtime < cutoff_time:
                if export_path.is_file():
                    export_path.unlink()
                elif export_path.is_dir():
                    import shutil
                    shutil.rmtree(export_path)
                deleted_count += 1

        return deleted_count