import torch
import numpy as np
from typing import List, Tuple, Dict, Any
from PIL import Image
import supervision as sv
from groundingdino.util.inference import load_model, load_image, predict


class GroundingDINOInference:
    """Grounding DINO inference engine."""

    def __init__(
            self,
            model_config_path: str,
            model_checkpoint_path: str,
            device: str = "cuda"
    ):
        """
        Initialize Grounding DINO model.

        Args:
            model_config_path: Path to model config file
            model_checkpoint_path: Path to model checkpoint
            device: Device to use ('cuda' or 'cpu')
        """
        self.device = device if torch.cuda.is_available() and device == "cuda" else "cpu"
        self.model = load_model(model_config_path, model_checkpoint_path, device=self.device)

    def predict(
            self,
            image_path: str,
            text_prompt: str,
            box_threshold: float = 0.35,
            text_threshold: float = 0.25
    ) -> Dict[str, Any]:
        """
        Run inference on an image.

        Args:
            image_path: Path to image file
            text_prompt: Text prompt (e.g., "car . person . bicycle")
            box_threshold: Confidence threshold for boxes
            text_threshold: Confidence threshold for text

        Returns:
            Dictionary with boxes, logits, and phrases
        """
        # Load image
        image_source, image_tensor = load_image(image_path)

        # Run inference
        boxes, logits, phrases = predict(
            model=self.model,
            image=image_tensor,
            caption=text_prompt,
            box_threshold=box_threshold,
            text_threshold=text_threshold,
            device=self.device
        )

        # Convert to numpy
        h, w, _ = image_source.shape
        boxes_xyxy = boxes * torch.Tensor([w, h, w, h])
        boxes_xyxy = boxes_xyxy.cpu().numpy()

        return {
            "boxes": boxes_xyxy,  # [N, 4] in xyxy format
            "confidences": logits.cpu().numpy(),  # [N]
            "labels": phrases,  # List[str]
            "image_shape": (h, w)
        }

    def batch_predict(
            self,
            image_paths: List[str],
            text_prompt: str,
            box_threshold: float = 0.35,
            text_threshold: float = 0.25
    ) -> List[Dict[str, Any]]:
        """Run inference on multiple images."""
        results = []
        for image_path in image_paths:
            try:
                result = self.predict(image_path, text_prompt, box_threshold, text_threshold)
                results.append({"success": True, "result": result, "image_path": image_path})
            except Exception as e:
                results.append({"success": False, "error": str(e), "image_path": image_path})
        return results


def download_grounding_dino_model() -> Tuple[str, str]:
    """
    Download Grounding DINO model weights and config.
    Returns paths to config and checkpoint.
    """
    import os
    from huggingface_hub import hf_hub_download

    cache_dir = "./storage/models/grounding_dino"
    os.makedirs(cache_dir, exist_ok=True)

    # Download from HuggingFace
    config_path = hf_hub_download(
        repo_id="ShilongLiu/GroundingDINO",
        filename="GroundingDINO_SwinT_OGC.cfg.py",
        cache_dir=cache_dir
    )

    checkpoint_path = hf_hub_download(
        repo_id="ShilongLiu/GroundingDINO",
        filename="groundingdino_swint_ogc.pth",
        cache_dir=cache_dir
    )

    return config_path, checkpoint_path
