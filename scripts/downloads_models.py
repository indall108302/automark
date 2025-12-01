import os
from pathlib import Path
from huggingface_hub import hf_hub_download


def download_grounding_dino():
    """Download Grounding DINO model."""
    print("Downloading Grounding DINO...")

    cache_dir = "./storage/models/grounding_dino"
    os.makedirs(cache_dir, exist_ok=True)

    # Download config
    config_path = hf_hub_download(
        repo_id="ShilongLiu/GroundingDINO",
        filename="GroundingDINO_SwinT_OGC.cfg.py",
        cache_dir=cache_dir,
        local_dir=cache_dir,
        local_dir_use_symlinks=False
    )

    # Download checkpoint
    checkpoint_path = hf_hub_download(
        repo_id="ShilongLiu/GroundingDINO",
        filename="groundingdino_swint_ogc.pth",
        cache_dir=cache_dir,
        local_dir=cache_dir,
        local_dir_use_symlinks=False
    )

    print(f"✓ Grounding DINO downloaded to: {cache_dir}")
    print(f"  Config: {config_path}")
    print(f"  Checkpoint: {checkpoint_path}")

    return config_path, checkpoint_path


def download_sam2():
    """Download SAM2 model."""
    print("\nDownloading SAM2...")

    cache_dir = "./storage/models/sam2"
    os.makedirs(cache_dir, exist_ok=True)

    # Download SAM2 Large model
    checkpoint_path = hf_hub_download(
        repo_id="facebook/sam2-hiera-large",
        filename="sam2_hiera_large.pt",
        cache_dir=cache_dir,
        local_dir=cache_dir,
        local_dir_use_symlinks=False
    )

    print(f"✓ SAM2 downloaded to: {cache_dir}")
    print(f"  Checkpoint: {checkpoint_path}")

    return checkpoint_path


def main():
    """Download all models."""
    print("=" * 60)
    print("Downloading ML Models for Auto-Annotation")
    print("=" * 60)

    try:
        gdino_config, gdino_checkpoint = download_grounding_dino()
        sam2_checkpoint = download_sam2()

        print("\n" + "=" * 60)
        print("✓ All models downloaded successfully!")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Register models via API:")
        print("\n   Grounding DINO:")
        print(f"""
   POST /api/v1/ml-models/
   {{
     "name": "grounding_dino_swint",
     "display_name": "Grounding DINO SwinT",
     "description": "Zero-shot object detection with text prompts",
     "model_type": "detection",
     "framework": "pytorch",
     "model_path": "models/grounding_dino/groundingdino_swint_ogc.pth",
     "config_path": "models/grounding_dino/GroundingDINO_SwinT_OGC.cfg.py",
     "confidence_threshold": 0.35,
     "is_default": true
   }}
        """)

        print("\n   SAM2:")
        print(f"""
   POST /api/v1/ml-models/
   {{
     "name": "sam2_hiera_large",
     "display_name": "SAM2 Hiera Large",
     "description": "Segment Anything Model 2",
     "model_type": "segmentation",
     "framework": "pytorch",
     "model_path": "models/sam2/sam2_hiera_large.pt",
     "confidence_threshold": 0.5,
     "is_default": true
   }}
        """)

        print("\n2. Start auto-annotation via API:")
        print("""
   POST /api/v1/analysis/auto-annotate
   {
     "model_id": 1,
     "dataset_id": 1,
     "text_prompt": "car . person . bicycle",
     "label_mapping": {"car": 1, "person": 2, "bicycle": 3}
   }
        """)

    except Exception as e:
        print(f"\n✗ Error downloading models: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
