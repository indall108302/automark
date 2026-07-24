"""
Register SAM2.1 model in database via API.
Run: python scripts/register_models.py
"""

import requests
import json

API_BASE = "http://localhost:8000/api/v1"


def register_sam2():
    """Register SAM2.1 model."""
    data = {
        "name": "sam2_hiera_large",
        "display_name": "SAM2.1 Unified Engine",
        "description": "Segment Anything Model 3 for text, points, boxes, and video tracking",
        "model_type": "segmentation",
        "framework": "pytorch",
        "model_path": "models/sam2/sam2_hiera_large.pt",
        "confidence_threshold": 0.35,
        "is_default": True,
        "parameters": {
            "model_config": "sam2_hiera_l.yaml"
        }
    }

    response = requests.post(f"{API_BASE}/ml-models/", json=data)
    if response.status_code == 201:
        model = response.json()
        print(f"✓ SAM2.1 registered (ID: {model['id']})")
        return model['id']
    else:
        print(f"✗ Failed to register SAM2.1: {response.text}")
        return None


def main():
    print("=" * 60)
    print("Registering ML Models")
    print("=" * 60)
    print("\nMake sure the FastAPI server is running on http://localhost:8000\n")

    try:
        sam2_id = register_sam2()

        if sam2_id:
            print("\n" + "=" * 60)
            print("✓ SAM2.1 model registered successfully!")
            print("=" * 60)
            print(f"\nSAM2.1 ID: {sam2_id}")
            print("\nYou can now use SAM2.1 for auto-annotation and tracking!")
        else:
            print("\n✗ Failed to register SAM2.1 model")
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

