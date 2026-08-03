import os
import sys
import cv2
import numpy as np
import torch
import warnings
from pathlib import Path

# Add backend directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
# Create mock environment
os.environ["STORAGE_TYPE"] = "local"
os.environ["S3_BUCKET"] = "mock"

from backend.app.ml.sam2_inference import SAM2Inference

def test_sam2_inference():
    print("=== Testing SAM2.1 Model Initialization ===")
    model_path = Path("storage/models/sam3/sam2.1_hiera_large.pt")
    
    # Check if we can build it directly to test for Missing Keys
    from sam2.build_sam import build_sam2
    from sam2.sam2_image_predictor import SAM2ImagePredictor
    
    # Try the new config
    cfg = "configs/sam2.1/sam2.1_hiera_l.yaml"
    try:
        model = build_sam2(cfg, str(model_path.absolute()), device="cuda" if torch.cuda.is_available() else "cpu")
        print(f"[SUCCESS] build_sam2 loaded {cfg} without errors!")
    except Exception as e:
        print(f"[FAIL] build_sam2 failed for {cfg}: {e}")
        return False
        
    print("\n=== Testing Image Prediction ===")
    # Create dummy image
    img = np.zeros((1080, 1920, 3), dtype=np.uint8)
    # Draw a white square in the center
    cv2.rectangle(img, (800, 400), (1100, 700), (255, 255, 255), -1)
    
    # Initialize wrapper
    sam_infer = SAM2Inference(
        model_checkpoint_path=str(model_path.absolute()),
        model_config="configs/sam2.1/sam2.1_hiera_l.yaml"
    )
    
    # Use predictor directly
    sam_infer.image_predictor.set_image(img)
    # Click in the center of the square
    pts = np.array([[950, 550]], dtype=np.float32)
    labels = np.array([1], dtype=np.int32)
    
    masks, scores, logits = sam_infer.image_predictor.predict(
        point_coords=pts,
        point_labels=labels,
        multimask_output=False
    )
    
    best_idx = np.argmax(scores)
    mask = (masks[best_idx] > 0.0).astype(np.uint8)
    
    # Check if mask is mostly the square
    area = mask.sum()
    print(f"Predicted mask area: {area} pixels (expected around 300x300 = 90000)")
    
    print("\n=== Testing Video Tracking Init ===")
    # Create temp video dir
    import tempfile
    import shutil
    with tempfile.TemporaryDirectory() as td:
        img_path1 = Path(td) / "00000.jpg"
        img_path2 = Path(td) / "00001.jpg"
        cv2.imwrite(str(img_path1), img)
        # Second frame: square moves slightly right
        img2 = np.zeros((1080, 1920, 3), dtype=np.uint8)
        cv2.rectangle(img2, (850, 400), (1150, 700), (255, 255, 255), -1)
        cv2.imwrite(str(img_path2), img2)
        
        try:
            sam_infer.load_video(td, offload_to_cpu=True)
            print("[SUCCESS] Video predictor initialized")
            
            sam_infer.add_video_prompt(
                frame_idx=0,
                obj_id=1,
                points=pts,
                labels=labels
            )
            print("[SUCCESS] Video prompt added")
            
            gen = sam_infer.propagate_in_video_generator(start_frame_idx=0)
            res1 = next(gen)
            has_poly1 = len(res1['objects'][0].get('polygon', [])) > 0
            print(f"Frame {res1['frame_idx']} tracking object found: {has_poly1}")
            res2 = next(gen)
            has_poly2 = len(res2['objects'][0].get('polygon', [])) > 0
            print(f"Frame {res2['frame_idx']} tracking object found: {has_poly2}")
            
            if has_poly2:
                print("[SUCCESS] Object tracked on second frame!")
            else:
                print("[FAIL] Object lost on second frame!")
        except Exception as e:
            print(f"[FAIL] Tracking failed: {e}")

if __name__ == '__main__':
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        test_sam2_inference()
