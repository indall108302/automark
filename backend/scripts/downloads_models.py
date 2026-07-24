import os
from pathlib import Path
from huggingface_hub import hf_hub_download


def download_sam2():
    """Download SAM2.1 model."""
    print("Downloading SAM2.1...")

    cache_dir = "./storage/models/sam2"
    os.makedirs(cache_dir, exist_ok=True)

    # Download SAM2.1 Large model
    checkpoint_path = hf_hub_download(
        repo_id="facebook/sam2-hiera-large",
        filename="sam2_hiera_large.pt",
        cache_dir=cache_dir,
        local_dir=cache_dir,
        local_dir_use_symlinks=False
    )

    print(f"✓ SAM2.1 downloaded to: {cache_dir}")
    print(f"  Checkpoint: {checkpoint_path}")

    return checkpoint_path


def main():
    """Download SAM2.1 model."""
    print("=" * 60)
    print("Downloading ML Models for Auto-Annotation")
    print("=" * 60)

    try:
        sam2_checkpoint = download_sam2()

        print("\n" + "=" * 60)
        print("✓ SAM2.1 model downloaded successfully!")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Register SAM2.1 via API:")
        print(f"""
   POST /api/v1/ml-models/
   {{
     "name": "sam2_hiera_large",
     "display_name": "SAM2.1 Unified Engine",
     "description": "Segment Anything Model 3",
     "model_type": "segmentation",
     "framework": "pytorch",
     "model_path": "models/sam2/sam2_hiera_large.pt",
     "confidence_threshold": 0.35,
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

