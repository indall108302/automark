import torch
import numpy as np
import os
from typing import List, Dict, Any, Optional
from PIL import Image
import cv2

try:
    from sam2.build_sam import build_sam2, build_sam2_video_predictor
    from sam2.sam2_image_predictor import SAM2ImagePredictor
    from sam2.automatic_mask_generator import SAM2AutomaticMaskGenerator
except ImportError:
    from segment_anything import sam_model_registry, SamPredictor, SamAutomaticMaskGenerator


class SAM2Inference:
    """
    Улучшенный SAM2 Engine, объединяющий функционал сегментации изображений и видео.
    Включены идеи оптимизации VRAM и управления логитами из пользовательских файлов.
    """

    def __init__(
            self,
            model_checkpoint_path: str,
            model_config: str = "sam2_hiera_l.yaml",
            device: str = "cuda"
    ):
        self.device = device if torch.cuda.is_available() and device == "cuda" else "cpu"
        self.model_checkpoint_path = model_checkpoint_path
        self.model_config = model_config

        # Verify checkpoint exists
        if not os.path.exists(model_checkpoint_path):
            print(f"CRITICAL: SAM2 Checkpoint not found at {model_checkpoint_path}")
            print("Please run 'python scripts/downloads_models.py' inside the container.")
            self.model = None
            self.image_predictor = None
            self.video_predictor = None
            self.mask_generator = None
            self.version = "missing"
            return

        try:
            # Инициализация основной модели
            self.model = build_sam2(model_config, model_checkpoint_path, device=self.device)
            
            # Предикторы
            self.image_predictor = SAM2ImagePredictor(self.model)
            self.video_predictor = build_sam2_video_predictor(model_config, model_checkpoint_path, device=self.device)
            self.mask_generator = SAM2AutomaticMaskGenerator(self.model)
            
            self.version = "sam2"
        except Exception as e:
            print(f"Error loading SAM2: {e}. Falling back to SAM1.")
            try:
                self.model = sam_model_registry["vit_h"](checkpoint=model_checkpoint_path)
                self.model.to(device=self.device)
                self.image_predictor = SamPredictor(self.model)
                self.video_predictor = None
                self.mask_generator = SamAutomaticMaskGenerator(self.model)
                self.version = "sam1"
            except Exception as e2:
                print(f"Fallback to SAM1 failed: {e2}")
                self.version = "error"

        # Состояние для интерактивной правки (image mode)
        self.current_logits = None
        # Состояние для видео (video mode)
        self.video_inference_state = None

    # --- IMAGE METHODS ---

    def set_image(self, image_path: str):
        """Установить изображение и сбросить логиты."""
        image = cv2.imread(image_path)
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        self.image_predictor.set_image(image)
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
        Предсказание маски с поддержкой уточнения через логиты.
        """
        mask_input = self.current_logits if use_previous_logits else None
        
        masks, scores, logits = self.image_predictor.predict(
            point_coords=point_coords,
            point_labels=point_labels,
            box=box,
            mask_input=mask_input,
            multimask_output=False,
        )
        
        self.current_logits = logits
        
        # Получаем лучшую маску
        best_idx = np.argmax(scores)
        mask = masks[best_idx]
        
        return {
            "mask": mask,
            "score": float(scores[best_idx]),
            "polygon": self.mask_to_polygon(mask)
        }

    # --- VIDEO METHODS ---

    def load_video(self, video_dir: str, offload_to_cpu: bool = True):
        """Инициализация состояния видео-предиктора."""
        if self.video_predictor is None:
            raise RuntimeError("Video predictor is not available.")
        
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
        """Добавить промпт (точку, бокс или маску) для объекта в видео."""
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
        """Запуск распространения масок по видео (возвращает генератор)."""
        video_generator = self.video_predictor.propagate_in_video(
            self.video_inference_state,
            start_frame_idx=start_frame_idx,
            max_frame_num_to_track=max_frame_num_to_track,
            reverse=reverse
        )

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
        """Запуск распространения масок по видео."""
        video_results = []
        for res in self.propagate_in_video_generator(start_frame_idx, max_frame_num_to_track, reverse):
            video_results.append(res)
            
        return video_results

    def reset_video_state(self):
        """Сброс состояния видео-трекера."""
        if self.video_inference_state is not None:
            self.video_predictor.reset_state(self.video_inference_state)
            self.video_inference_state = None

    # --- UTILS ---

    def mask_to_polygon(self, mask: np.ndarray, simplify_tolerance: float = 2.5) -> List[List[float]]:
        contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if len(contours) == 0: return []
        largest_contour = max(contours, key=cv2.contourArea)
        simplified = cv2.approxPolyDP(largest_contour, simplify_tolerance, True)
        return simplified.reshape(-1, 2).tolist()

    def generate_everything(self, image_path: str) -> List[Dict[str, Any]]:
        image = cv2.imread(image_path)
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
