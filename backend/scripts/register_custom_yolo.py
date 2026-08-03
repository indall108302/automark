import requests
import json
import argparse
import os

API_BASE = "http://localhost:8000/api/v1"

def register_custom_yolo(model_path: str, name: str, display_name: str):
    if not os.path.exists(model_path):
        print(f"✗ Error: File not found at {model_path}")
        return None

    # Determine if it's a segmentation model by name or ask the user, but we'll default to detection
    # We can handle both in the worker
    model_type = "segmentation" if "-seg" in model_path.lower() else "detection"
    
    data = {
        "name": name,
        "display_name": display_name,
        "description": "Custom YOLO model for auto-annotation",
        "model_type": model_type,
        "framework": "pytorch",
        "model_path": model_path,
        "confidence_threshold": 0.25,
        "is_default": False,
        "parameters": {"is_yolo": True}
    }

    response = requests.post(f"{API_BASE}/ml-models/", json=data)
    if response.status_code == 201:
        model = response.json()
        print(f"✓ Custom YOLO registered (ID: {model['id']})")
        return model['id']
    else:
        print(f"✗ Failed to register model: {response.text}")
        return None

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Register a custom YOLO model for auto-annotation.")
    parser.add_argument("--path", type=str, required=True, help="Absolute path to the .pt file (e.g. C:/models/best.pt)")
    parser.add_argument("--name", type=str, default="custom_yolo", help="Internal name for the model (default: custom_yolo)")
    parser.add_argument("--display", type=str, default="Custom YOLO Model", help="Display name in UI")
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("Registering Custom YOLO Model")
    print("=" * 60)
    
    try:
        model_id = register_custom_yolo(args.path, args.name, args.display)
        if model_id:
            print("\nModel registered successfully! You can now use it for Auto-Annotation in the UI.")
    except Exception as e:
        print(f"✗ Error: {e}")
