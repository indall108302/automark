from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional, Dict, Any
from backend.app.models.training import TrainingStatus

class TrainingCreate(BaseModel):
    dataset_id: int
    model_name: str = "yolo11n-seg.pt"
    epochs: int = 10
    imgsz: int = 640
    batch_size: int = 16

class TrainingResponse(BaseModel):
    id: int
    dataset_id: int
    status: TrainingStatus
    model_name: str
    epochs: int
    progress: float
    current_epoch: int
    weights_path: Optional[str] = None
    onnx_path: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
