import torch
from typing import Dict, Any, Optional
from backend.app.ml.sam2_inference import SAM2Inference


class ModelManager:
    """Manages loading and caching of SAM2.1 ML models to avoid redundant VRAM usage."""

    def __init__(self):
        self._sam2_models: Dict[int, SAM2Inference] = {}

    def load_sam2(self, model_id: int, checkpoint_path: str, device: str = "cuda") -> SAM2Inference:
        """Load or return cached SAM2.1 model."""
        if model_id not in self._sam2_models:
            print(f"Loading SAM2.1 model {model_id} from {checkpoint_path}...")
            self._sam2_models[model_id] = SAM2Inference(checkpoint_path, device=device)
        return self._sam2_models[model_id]

    def clear_cache(self):
        """Clear cached models from memory/VRAM."""
        self._sam2_models.clear()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


# Global instance
model_manager = ModelManager()
