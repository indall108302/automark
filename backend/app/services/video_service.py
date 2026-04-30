import cv2
import os
import tempfile
from pathlib import Path
from typing import Optional, List
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
import aiofiles

from backend.app.services.storage_service import storage_service
from backend.app.models.image import Image
from backend.app.models.dataset import Dataset
from backend.app.repositories.image import ImageRepository


class VideoService:
    """Service for processing video files into image datasets."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.image_repo = ImageRepository(Image, session)

    async def process_video_to_dataset(
        self,
        dataset_id: int,
        video_path: str,
        fps: Optional[float] = None,
        max_frames: Optional[int] = None
    ) -> int:
        """
        Extract frames from video and save them as images in a dataset.
        Returns the number of frames extracted.
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")

        video_fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Calculate step
        step = 1
        if fps and fps < video_fps:
            step = int(round(video_fps / fps))
        
        count = 0
        frame_idx = 0
        
        # Create a temporary directory for frames if needed, or save directly
        # SAM2 needs sequential naming
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_idx % step == 0:
                    # Generate filename: 000001.jpg
                    filename = f"{count:06d}.jpg"
                    
                    # Convert BGR to RGB (OpenCV uses BGR)
                    # Actually cv2.imencode/imwrite uses BGR
                    
                    # Encode frame to memory
                    is_success, buffer = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
                    if not is_success:
                        continue
                    
                    # Save to storage (S3 or Local)
                    # Use a mock UploadFile-like object or just bytes
                    # I'll update StorageService to accept bytes directly
                    
                    # For now, let's use a temporary file to interface with existing save_image
                    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                        tmp.write(buffer.tobytes())
                        tmp_path = tmp.name
                    
                    # Update storage_service to save this
                    # We need a wrapper for storage_service.save_image that takes a file path
                    stored_filename, relative_path, file_size = await self._save_extracted_frame(
                        tmp_path, filename, dataset_id
                    )
                    
                    # Cleanup tmp
                    os.unlink(tmp_path)
                    
                    # Save to DB
                    h, w = frame.shape[:2]
                    image_data = {
                        "dataset_id": dataset_id,
                        "original_filename": filename,
                        "stored_filename": stored_filename,
                        "file_path": relative_path,
                        "file_size": file_size,
                        "width": w,
                        "height": h,
                        "format": "JPEG",
                        "color_mode": "RGB"
                    }
                    await self.image_repo.create(image_data)
                    
                    count += 1
                    if max_frames and count >= max_frames:
                        break
                
                frame_idx += 1
                
            await self.session.commit()
            return count
            
        finally:
            cap.release()

    async def _save_extracted_frame(self, file_path: str, filename: str, dataset_id: int):
        """Helper to save a frame from a local file to storage."""
        # This is a bit inefficient but works with current storage_service
        # Ideally storage_service should have a save_data(bytes, ...) method
        
        # Open and save
        async with aiofiles.open(file_path, 'rb') as f:
            content = await f.read()
            
        # We need to simulate UploadFile or similar
        # Or I will add save_bytes to storage_service
        from fastapi import UploadFile
        import io
        
        dummy_file = UploadFile(
            filename=filename,
            file=io.BytesIO(content),
            headers={"content-type": "image/jpeg"}
        )
        
        return await storage_service.save_image(dummy_file, dataset_id, unique_filename=filename)
