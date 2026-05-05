from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class ImageBase(BaseModel):
    original_filename: str
    width: Optional[int] = None
    height: Optional[int] = None
    format: Optional[str] = None


class ImageCreate(BaseModel):
    """Schema for image creation (internal use)"""
    dataset_id: int
    original_filename: str
    stored_filename: str
    file_path: str
    file_size: int
    width: Optional[int] = None
    height: Optional[int] = None
    format: Optional[str] = None
    color_mode: Optional[str] = None


class ImageResponse(BaseModel):
    id: int
    dataset_id: int
    original_filename: str
    stored_filename: str
    file_path: str
    file_size: int
    width: Optional[int] = None
    height: Optional[int] = None
    format: Optional[str] = None
    color_mode: Optional[str] = None
    is_annotated: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ImageUploadResponse(BaseModel):
    """Response for single image upload"""
    success: bool
    image_id: Optional[int] = None
    filename: str
    message: Optional[str] = None
    errors: list[str] = []


class BulkUploadResponse(BaseModel):
    """Response for multiple image uploads"""
    total_files: int
    successful: int
    failed: int
    results: list[ImageUploadResponse]
