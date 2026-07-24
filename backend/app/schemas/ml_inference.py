from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any


class Point(BaseModel):
    x: float
    y: float
    label: int = Field(1, description="1 for positive, 0 for negative")


class Box(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float


class PredictRequest(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    
    image_id: int
    model_id: int
    points: Optional[List[Point]] = None
    boxes: Optional[List[Box]] = None
    text_prompt: Optional[str] = None
    use_previous_logits: bool = True


class PredictResponse(BaseModel):
    mask_polygon: List[List[float]]
    confidence: float
    # Optionally return RLE or small binary mask if needed


class TrackRequest(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    
    dataset_id: int
    model_id: int
    # Initial prompts for tracking
    # [{"frame_idx": 0, "obj_id": 1, "points": [[x,y]], "labels": [1]}]
    prompts: List[Dict[str, Any]]
    start_frame_idx: int = 0
    max_frame_num_to_track: Optional[int] = None


class TrackResponse(BaseModel):
    job_id: int  # AnalysisJob ID
    message: str
