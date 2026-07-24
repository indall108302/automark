import uuid
import aiofiles
import aioboto3
from pathlib import Path
from typing import Optional, Any
from fastapi import UploadFile
from contextlib import asynccontextmanager

from backend.app.core.config import settings


class StorageService:
    """Service for managing file storage (Local or S3)."""

    def __init__(self):
        self.storage_type = settings.STORAGE_TYPE.lower()
        self.storage_root = Path(settings.STORAGE_PATH)
        
        if self.storage_type == "local":
            self.storage_root.mkdir(parents=True, exist_ok=True)
            (self.storage_root / "datasets").mkdir(exist_ok=True)
            (self.storage_root / "models").mkdir(exist_ok=True)
            (self.storage_root / "exports").mkdir(exist_ok=True)
        
        self.session = aioboto3.Session()

    @asynccontextmanager
    async def _get_s3_client(self):
        """Get S3 client for async operations."""
        async with self.session.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT,
            aws_access_key_id=settings.S3_ACCESS_KEY,
            aws_secret_access_key=settings.S3_SECRET_KEY,
            use_ssl=settings.S3_USE_SSL,
        ) as client:
            yield client

    async def ensure_bucket_exists(self):
        """Check if bucket exists and create it if not (only for S3)."""
        if self.storage_type != "s3":
            return
            
        async with self._get_s3_client() as s3:
            try:
                await s3.head_bucket(Bucket=settings.S3_BUCKET)
            except Exception:
                print(f"DEBUG: Bucket {settings.S3_BUCKET} not found. Creating...")
                await s3.create_bucket(Bucket=settings.S3_BUCKET)
                print(f"DEBUG: Bucket {settings.S3_BUCKET} created.")

    def get_dataset_path(self, dataset_id: int) -> str:
        """Get relative storage path for a specific datasets."""
        return f"datasets/{dataset_id}/images"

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
        Returns: tuple: (stored_filename, relative_path, file_size)
        """
        if unique_filename is None:
            unique_filename = self.generate_unique_filename(file.filename)

        relative_dir = self.get_dataset_path(dataset_id)
        relative_path = f"{relative_dir}/{unique_filename}"
        file_size = 0

        if self.storage_type == "s3":
            async with self._get_s3_client() as s3:
                # S3 Direct Upload
                content = await file.read()
                file_size = len(content)
                await s3.put_object(
                    Bucket=settings.S3_BUCKET,
                    Key=relative_path,
                    Body=content,
                    ContentType=file.content_type
                )
        else:
            # Local Storage
            full_dir = self.storage_root / relative_dir
            full_dir.mkdir(parents=True, exist_ok=True)
            full_path = full_dir / unique_filename
            
            async with aiofiles.open(full_path, 'wb') as f:
                while chunk := await file.read(1024 * 1024):
                    await f.write(chunk)
                    file_size += len(chunk)
            
            relative_path = str(full_path.relative_to(self.storage_root))

        return unique_filename, relative_path, file_size

    async def get_image_url(self, relative_path: str) -> str:
        """Get public URL or pre-signed URL for image."""
        if self.storage_type == "s3":
            async with self._get_s3_client() as s3:
                return await s3.generate_presigned_url(
                    'get_object',
                    Params={'Bucket': settings.S3_BUCKET, 'Key': relative_path},
                    ExpiresIn=3600
                )
        return f"/storage/{relative_path}"

    async def get_image_full_path_local(self, relative_path: str) -> Path:
        """
        Get local filesystem path. 
        If storage is S3, downloads the file to a temporary cache.
        """
        if self.storage_type == "local":
            return self.storage_root / relative_path
        
        # S3 case: download to temp
        cache_dir = self.storage_root / "cache"
        
        local_path = cache_dir / relative_path
        local_path.parent.mkdir(parents=True, exist_ok=True)
        if not local_path.exists():
            try:
                async with self._get_s3_client() as s3:
                    await s3.download_file(settings.S3_BUCKET, relative_path, str(local_path))
            except Exception as e:
                print(f"WARNING: S3 download_file failed for {relative_path}: {e}. Checking local filesystem fallback.")
                fallback_path = self.storage_root / relative_path
                if fallback_path.exists():
                    return fallback_path
        
        return local_path

    async def download_dataset_images(self, dataset_id: int, target_dir: Path) -> int:
        """
        Download all images for a dataset from S3 to a local directory.
        Returns the number of downloaded files.
        """
        if self.storage_type == "local":
            return 0 # No need to download
            
        target_dir.mkdir(parents=True, exist_ok=True)
        prefix = self.get_dataset_path(dataset_id)
        
        count = 0
        async with self._get_s3_client() as s3:
            paginator = s3.get_paginator("list_objects_v2")
            async for page in paginator.paginate(Bucket=settings.S3_BUCKET, Prefix=prefix):
                for obj in page.get("Contents", []):
                    key = obj["Key"]
                    if key.lower().endswith(('.jpg', '.jpeg', '.png')):
                        local_path = target_dir / Path(key).name
                        if not local_path.exists():
                            await s3.download_file(settings.S3_BUCKET, key, str(local_path))
                        count += 1
        return count

    async def delete_image(self, relative_path: str) -> bool:
        """Delete image file from storage."""
        try:
            if self.storage_type == "s3":
                async with self._get_s3_client() as s3:
                    await s3.delete_object(Bucket=settings.S3_BUCKET, Key=relative_path)
                    return True
            else:
                full_path = self.storage_root / relative_path
                if full_path.exists():
                    full_path.unlink()
                    return True
            return False
        except Exception:
            return False

storage_service = StorageService()