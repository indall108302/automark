"""
Register downloaded models in database via API.
Run: python scripts/register_models.py
"""

import requests
import json

API_BASE = "http://localhost:8000/api/v1"


def register_grounding_dino():
    """Register Grounding DINO model."""
    data = {
        "name": "grounding_dino_swint",
        "display_name": "Grounding DINO SwinT",
        "description": "Zero-shot object detection with text prompts",
        "model_type": "detection",
        "framework": "pytorch",
        "model_path": "models/grounding_dino/groundingdino_swint_ogc.pth",
        "config_path": "models/grounding_dino/GroundingDINO_SwinT_OGC.cfg.py",
        "confidence_threshold": 0.35,
        "is_default": True,
        "parameters": {
            "box_threshold": 0.35,
            "text_threshold": 0.25
        }
    }

    response = requests.post(f"{API_BASE}/ml-models/", json=data)
    if response.status_code == 201:
        model = response.json()
        print(f"✓ Grounding DINO registered (ID: {model['id']})")
        return model['id']
    else:
        print(f"✗ Failed to register Grounding DINO: {response.text}")
        return None


def register_sam2():
    """Register SAM2 model."""
    data = {
        "name": "sam2_hiera_large",
        "display_name": "SAM2 Hiera Large",
        "description": "Segment Anything Model 2 for instance segmentation",
        "model_type": "segmentation",
        "framework": "pytorch",
        "model_path": "models/sam2/sam2_hiera_large.pt",
        "confidence_threshold": 0.5,
        "is_default": True,
        "parameters": {
            "model_config": "sam2_hiera_l.yaml"
        }
    }

    response = requests.post(f"{API_BASE}/ml-models/", json=data)
    if response.status_code == 201:
        model = response.json()
        print(f"✓ SAM2 registered (ID: {model['id']})")
        return model['id']
    else:
        print(f"✗ Failed to register SAM2: {response.text}")
        return None


def main():
    print("=" * 60)
    print("Registering ML Models")
    print("=" * 60)
    print("\nMake sure the FastAPI server is running on http://localhost:8000\n")

    try:
        gdino_id = register_grounding_dino()
        sam2_id = register_sam2()

        if gdino_id and sam2_id:
            print("\n" + "=" * 60)
            print("✓ All models registered successfully!")
            print("=" * 60)
            print(f"\nGrounding DINO ID: {gdino_id}")
            print(f"SAM2 ID: {sam2_id}")
            print("\nYou can now use these models for auto-annotation!")
        else:
            print("\n✗ Some models failed to register")
            return 1

    except requests.exceptions.ConnectionError:
        print("✗ Error: Cannot connect to API. Is the server running?")
        return 1
    except Exception as e:
        print(f"✗ Error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
