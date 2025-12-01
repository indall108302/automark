import torch
import numpy as np
from typing import List, Dict, Any, Optional
from PIL import Image
import cv2

try:
    from sam2.build_sam import build_sam2
    from sam2.sam2_image_predictor import SAM2ImagePredictor
except ImportError:
    # Fallback to SAM1 if SAM2 not available
    from segment_anything import sam_model_registry, SamPredictor


class SAM2Inference:
    """SAM2 inference engine."""

    def __init__(
            self,
            model_checkpoint_path: str,
            model_config: str = "sam2_hiera_l.yaml",
            device: str = "cuda"
    ):
        """
        Initialize SAM2 model.

        Args:
            model_checkpoint_path: Path to SAM2 checkpoint
            model_config: Model config name
            device: Device to use
        """
        self.device = device if torch.cuda.is_available() and device == "cuda" else "cpu"

        try:
            # SAM2
            self.model = build_sam2(model_config, model_checkpoint_path, device=self.device)
            self.predictor = SAM2ImagePredictor(self.model)
            self.version = "sam2"
        except:
            # Fallback to SAM1
            self.model = sam_model_registry["vit_h"](checkpoint=model_checkpoint_path)
            self.model.to(device=self.device)
            self.predictor = SamPredictor(self.model)
            self.version = "sam1"

    def set_image(self, image_path: str):
        """Load and set image for prediction."""
        image = cv2.imread(image_path)
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        self.predictor.set_image(image)
        self.current_image_shape = image.shape[:2]
        return image

    def predict_from_boxes(
            self,
            image_path: str,
            boxes: np.ndarray,
            multimask_output: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Generate segmentation masks from bounding boxes.

        Args:
            image_path: Path to image
            boxes: Array of boxes in xyxy format [N, 4]
            multimask_output: Whether to output multiple masks per box

        Returns:
            List of mask dictionaries
        """
        self.set_image(image_path)

        results = []
        for box in boxes:
            try:
                masks, scores, _ = self.predictor.predict(
                    point_coords=None,
                    point_labels=None,
                    box=box,
                    multimask_output=multimask_output
                )

                # Get best mask
                best_idx = np.argmax(scores)
                mask = masks[best_idx]
                score = scores[best_idx]

                results.append({
                    "mask": mask,
                    "score": float(score),
                    "box": box.tolist()
                })
            except Exception as e:
                results.append({
                    "mask": None,
                    "score": 0.0,
                    "box": box.tolist(),
                    "error": str(e)
                })

        return results

    def mask_to_polygon(self, mask: np.ndarray, simplify_tolerance: float = 1.0) -> List[List[float]]:
        """
        Convert binary mask to polygon points.

        Args:
            mask: Binary mask [H, W]
            simplify_tolerance: Tolerance for polygon simplification

        Returns:
            List of [x, y] points
        """
        # Find contours
        contours, _ = cv2.findContours(
            mask.astype(np.uint8),
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        if len(contours) == 0:
            return []

        # Get largest contour
        largest_contour = max(contours, key=cv2.contourArea)

        # Simplify polygon
        epsilon = simplify_tolerance
        simplified = cv2.approxPolyDP(largest_contour, epsilon, True)

        # Convert to list of points
        points = simplified.reshape(-1, 2).tolist()

        return points

    def mask_to_rle(self, mask: np.ndarray) -> Dict[str, Any]:
        """
        Convert binary mask to RLE (Run-Length Encoding) format.

        Args:
            mask: Binary mask [H, W]

        Returns:
            RLE dictionary
        """
        from pycocotools import mask as mask_utils

        # Convert to Fortran order for COCO RLE
        rle = mask_utils.encode(np.asfortranarray(mask.astype(np.uint8)))
        rle['counts'] = rle['counts'].decode('utf-8')  # Convert bytes to string

        return rle


def download_sam2_model() -> str:
    """
    Download SAM2 model checkpoint.
    Returns path to checkpoint.
    """
    import os
    from huggingface_hub import hf_hub_download

    cache_dir = "./storage/models/sam2"
    os.makedirs(cache_dir, exist_ok=True)

    # Download SAM2 Large model
    checkpoint_path = hf_hub_download(
        repo_id="facebook/sam2-hiera-large",
        filename="sam2_hiera_large.pt",
        cache_dir=cache_dir
    )

    return checkpoint_path
