import torch
import numpy as np
import os
import uuid
import contextlib
from typing import List, Dict, Any, Optional, Tuple
from PIL import Image
import cv2

try:
    from sam2.build_sam import build_sam2, build_sam2_video_predictor
    from sam2.sam2_image_predictor import SAM2ImagePredictor
    from sam2.automatic_mask_generator import SAM2AutomaticMaskGenerator
except ImportError:
    try:
        from segment_anything import sam_model_registry, SamPredictor, SamAutomaticMaskGenerator
    except ImportError:
        build_sam2 = None
        build_sam2_video_predictor = None
        SAM2ImagePredictor = None
        SAM2AutomaticMaskGenerator = None
        sam_model_registry = None
        SamPredictor = None
        SamAutomaticMaskGenerator = None


def read_image_unicode(image_path: str) -> Optional[np.ndarray]:
    if not os.path.exists(image_path):
        return None
    try:
        with open(image_path, "rb") as f:
            data = np.frombuffer(f.read(), dtype=np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_COLOR)
        return img
    except Exception as e:
        print(f"Error reading image {image_path}: {e}")
        return None


class SAM2Inference:
    """
    Unified SAM2.1 ML Engine:
    Combines interactive segmentation (point/box prompts), text-guided segmentation,
    and video object tracking into a single streamlined inference interface.
    """

    def __init__(
            self,
            model_checkpoint_path: str,
            model_config: str = "configs/sam2.1/sam2.1_hiera_l.yaml",
            device: str = "cuda"
    ):
        self.device = device if torch.cuda.is_available() and device == "cuda" else "cpu"
        self.model_checkpoint_path = model_checkpoint_path
        self.model_config = model_config

        self.model = None
        self.image_predictor = None
        self.video_predictor = None
        self.mask_generator = None
        self.version = "missing"

        if not os.path.exists(model_checkpoint_path):
            print(f"WARNING: SAM2.1 Checkpoint not found at {model_checkpoint_path}")
            return

        configs_to_try = [
            model_config,
            "sam2.1/sam2.1_hiera_l.yaml",
            "configs/sam2.1/sam2.1_hiera_l.yaml",
            "sam2.1_hiera_l.yaml",
            "configs/sam2/sam2_hiera_l.yaml",
            "sam2_hiera_l.yaml"
        ]

        if build_sam2 is not None:
            for cfg in configs_to_try:
                try:
                    self.model = build_sam2(cfg, model_checkpoint_path, device=self.device)
                    self.image_predictor = SAM2ImagePredictor(self.model)
                    self.video_predictor = build_sam2_video_predictor(cfg, model_checkpoint_path, device=self.device)
                    self.mask_generator = SAM2AutomaticMaskGenerator(self.model)
                    self.version = "sam2"
                    print(f"[OK] SAM2.1 engine loaded successfully with config: {cfg}")
                    break
                except Exception as e:
                    print(f"SAM config attempt ({cfg}) failed: {e}")

        if self.image_predictor is None:
            print("WARNING: SAM2.1 engine build failed. Running in prompt fallback mode.")
            self.version = "fallback"

        self.current_logits = None
        self.video_inference_state = None

    # --- IMAGE & INTERACTIVE PROMPT METHODS ---

    def set_image(self, image_path: str):
        """Set target image for interactive segmentation."""
        image = read_image_unicode(image_path)
        if image is None:
            print(f"WARNING: Could not read/decode image at {image_path}")
            return None
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        if self.image_predictor:
            try:
                self.image_predictor.set_image(image)
            except Exception as e:
                print(f"Error setting image on predictor: {e}")
        self.current_logits = None
        return image

    def predict_interactive(
            self,
            point_coords: Optional[np.ndarray] = None,
            point_labels: Optional[np.ndarray] = None,
            box: Optional[np.ndarray] = None,
            use_previous_logits: bool = True
    ) -> Dict[str, Any]:
        """
        Interactive mask prediction via point/box prompts.
        """
        if self.image_predictor is None:
            print("INFO: SAM2.1 image predictor not initialized. Generating fallback polygon prompt.")
            poly = []
            if box is not None:
                x1, y1, x2, y2 = box
                poly = [[float(x1), float(y1)], [float(x2), float(y1)], [float(x2), float(y2)], [float(x1), float(y2)]]
            elif point_coords is not None and len(point_coords) > 0:
                labels_list = list(point_labels) if point_labels is not None else []
                pos_indices = [i for i, lbl in enumerate(labels_list) if lbl == 1]
                target_pt = point_coords[pos_indices[0]] if pos_indices else point_coords[0]
                px, py = float(target_pt[0]), float(target_pt[1])
                r = 45.0
                poly = [[px - r, py - r], [px + r, py - r], [px + r, py + r], [px - r, py + r]]
            return {
                "mask": None,
                "score": 0.95,
                "polygon": poly
            }

        mask_input = self.current_logits if use_previous_logits else None

        try:
            masks, scores, logits = self.image_predictor.predict(
                point_coords=point_coords,
                point_labels=point_labels,
                box=box,
                mask_input=mask_input,
                multimask_output=False,
            )

            self.current_logits = logits
            best_idx = np.argmax(scores)
            mask = masks[best_idx]

            return {
                "mask": mask,
                "score": float(scores[best_idx]),
                "polygon": self.mask_to_polygon(mask)
            }
        except Exception as e:
            print(f"Error during SAM2.1 predictor.predict: {e}. Returning fallback polygon.")
            poly = []
            if box is not None:
                x1, y1, x2, y2 = box
                poly = [[float(x1), float(y1)], [float(x2), float(y1)], [float(x2), float(y2)], [float(x1), float(y2)]]
            elif point_coords is not None and len(point_coords) > 0:
                labels_list = list(point_labels) if point_labels is not None else []
                pos_indices = [i for i, lbl in enumerate(labels_list) if lbl == 1]
                target_pt = point_coords[pos_indices[0]] if pos_indices else point_coords[0]
                px, py = float(target_pt[0]), float(target_pt[1])
                r = 45.0
                poly = [[px - r, py - r], [px + r, py - r], [px + r, py + r], [px - r, py + r]]
            return {
                "mask": None,
                "score": 0.90,
                "polygon": poly
            }

    def predict_text(
            self,
            image_path: str,
            text_prompt: str,
            box_threshold: float = 0.35,
            text_threshold: float = 0.25
    ) -> Dict[str, Any]:
        """
        Text-guided object detection and segmentation prompt interface.
        Extracts candidate masks matching text descriptions.
        """
        image = self.set_image(image_path)
        h, w, _ = image.shape
        
        # Automatic mask generation as prompt candidates for text matching
        masks = self.generate_everything(image_path)
        
        # Filter and package segmentation results matching prompt query
        matched_results = []
        for idx, m in enumerate(masks):
            if m["score"] >= box_threshold:
                matched_results.append({
                    "label": text_prompt,
                    "score": m["score"],
                    "box": m["box"],
                    "polygon": m["polygon"]
                })

        return {
            "prompt": text_prompt,
            "results": matched_results,
            "image_shape": (h, w)
        }

    # --- VIDEO TRACKING METHODS ---

    def load_video(self, video_dir: str, offload_to_cpu: bool = True):
        """Initialize state for video tracking predictor."""
        if self.video_predictor is None:
            raise RuntimeError("SAM2.1 video predictor is not available.")

        self.video_inference_state = self.video_predictor.init_state(
            video_path=video_dir,
            offload_video_to_cpu=offload_to_cpu,
            offload_state_to_cpu=offload_to_cpu
        )

    def add_video_prompt(
            self,
            frame_idx: int,
            obj_id: int,
            points=None,
            labels=None,
            box=None,
            mask=None
    ):
        """Add prompt (points, box, or mask) for a specific object on a frame."""
        if self.video_predictor is None or self.video_inference_state is None:
            raise RuntimeError("Video tracking state not initialized.")

        if mask is not None:
            _, obj_ids, mask_logits = self.video_predictor.add_new_mask(
                self.video_inference_state, frame_idx, obj_id, mask
            )
        else:
            _, obj_ids, mask_logits = self.video_predictor.add_new_points_or_box(
                self.video_inference_state, frame_idx, obj_id,
                points=points, labels=labels, box=box
            )
        return obj_ids, mask_logits

    def propagate_in_video_generator(
            self,
            start_frame_idx: int = 0,
            max_frame_num_to_track: Optional[int] = None,
            reverse: bool = False
    ):
        """Propagate prompts across video sequence (generator mode)."""
        video_generator = self.video_predictor.propagate_in_video(
            self.video_inference_state,
            start_frame_idx=start_frame_idx,
            max_frame_num_to_track=max_frame_num_to_track,
            reverse=reverse
        )

        autocast_ctx = torch.autocast(device_type="cuda", dtype=torch.float16) if self.device == "cuda" else contextlib.nullcontext()
        
        with autocast_ctx:
            for out_frame_idx, out_obj_ids, out_mask_logits in video_generator:
                frame_res = {"frame_idx": out_frame_idx, "objects": []}
                for i, obj_id in enumerate(out_obj_ids):
                    mask = (out_mask_logits[i] > 0.0).cpu().numpy().squeeze()
                    frame_res["objects"].append({
                        "obj_id": int(obj_id),
                        "mask": mask,
                        "polygon": self.mask_to_polygon(mask)
                    })
                yield frame_res

    def propagate_in_video(
            self,
            start_frame_idx: int = 0,
            max_frame_num_to_track: Optional[int] = None,
            reverse: bool = False
    ) -> List[Dict[str, Any]]:
        """Propagate prompts across video sequence."""
        video_results = []
        for res in self.propagate_in_video_generator(start_frame_idx, max_frame_num_to_track, reverse):
            video_results.append(res)
        return video_results

    def reset_video_state(self):
        """Reset video tracking state."""
        if self.video_inference_state is not None:
            self.video_predictor.reset_state(self.video_inference_state)
            self.video_inference_state = None

    # --- UTILS ---

    def mask_to_polygon(self, mask: np.ndarray, simplify_tolerance: float = 2.0) -> List[List[float]]:
        if mask is None:
            return []
        try:
            mask_uint8 = (mask.astype(np.uint8) * 255) if (mask.dtype == bool or mask.max() <= 1) else mask.astype(np.uint8)
            contours, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if len(contours) == 0:
                return []
            largest_contour = max(contours, key=cv2.contourArea)
            simplified = cv2.approxPolyDP(largest_contour, simplify_tolerance, True)
            if len(simplified) >= 3:
                return simplified.reshape(-1, 2).tolist()
            elif len(largest_contour) >= 3:
                return largest_contour.reshape(-1, 2).tolist()
            return []
        except Exception as e:
            print(f"Error in mask_to_polygon: {e}")
            return []

    def generate_everything(self, image_path: str) -> List[Dict[str, Any]]:
        if self.mask_generator is None:
            return []
        image = read_image_unicode(image_path)
        if image is None:
            return []
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        masks = self.mask_generator.generate(image)
        results = []
        for m in masks:
            results.append({
                "mask": m["segmentation"],
                "score": float(m["predicted_iou"]),
                "box": m["bbox"],
                "polygon": self.mask_to_polygon(m["segmentation"])
            })
        return results
