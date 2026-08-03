from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum


class ModelType(str, Enum):
    """Types of ML models."""
    DETECTION = "detection"
    SEGMENTATION = "segmentation"
    CLASSIFICATION = "classification"
    KEYPOINT = "keypoint"


class ModelFramework(str, Enum):
    """ML frameworks."""
    PYTORCH = "pytorch"
    ONNX = "onnx"
    TENSORFLOW = "tensorflow"
    OPENVINO = "openvino"


class MLModelBase(BaseModel):
    """Base ML model schema."""
    model_config = ConfigDict(protected_namespaces=())
    
    name: str = Field(..., min_length=1, max_length=255)
    display_name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    model_type: ModelType
    framework: ModelFramework
    version: Optional[str] = None


class MLModelCreate(MLModelBase):
    """Schema for creating ML model."""
    model_config = ConfigDict(protected_namespaces=())
    
    model_path: str
    config_path: Optional[str] = None
    input_size: Optional[Dict[str, int]] = None
    confidence_threshold: float = Field(0.25, ge=0.0, le=1.0)
    parameters: Optional[Dict[str, Any]] = {}
    is_default: bool = False


class MLModelUpdate(BaseModel):
    """Schema for updating ML model."""
    model_config = ConfigDict(protected_namespaces=())
    
    display_name: Optional[str] = None
    description: Optional[str] = None
    confidence_threshold: Optional[float] = Field(None, ge=0.0, le=1.0)
    parameters: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None


class MLModelResponse(MLModelBase):
    """Schema for ML model response."""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    
    id: int
    model_path: str
    config_path: Optional[str] = None
    input_size: Optional[Dict[str, int]] = None
    confidence_threshold: float
    parameters: Dict[str, Any]
    is_active: bool
    is_default: bool
    created_at: datetime
    updated_at: Optional[datetime] = None


class NetworkExportRequest(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    
    target_url: str = Field(..., description="Target URL or IP:PORT to send the weights")
