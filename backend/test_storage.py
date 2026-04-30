import sys
import os

# Mock settings for bypass validation
os.environ["POSTGRES_USER"] = "test"
os.environ["POSTGRES_PASSWORD"] = "test"
os.environ["POSTGRES_HOST"] = "localhost"
os.environ["POSTGRES_DB"] = "test"
os.environ["SECRET_KEY"] = "test"

import asyncio
import shutil
from pathlib import Path
from fastapi import UploadFile
import io

sys.path.append(str(Path(__file__).parent.parent))

from backend.app.services.storage_service import storage_service
from backend.app.core.config import settings

async def test_storage():
    print("Testing StorageService (LOCAL mode)...")
    
    # Force local mode for test
    storage_service.storage_type = "local"
    storage_service.storage_root = Path("./test_storage")
    storage_service.storage_root.mkdir(exist_ok=True)
    
    try:
        # Create a dummy file
        content = b"test image content"
        dummy_file = UploadFile(
            filename="test.png",
            file=io.BytesIO(content),
            headers={"content-type": "image/png"}
        )
        
        # Save it
        dataset_id = 999
        stored_name, rel_path, size = await storage_service.save_image(dummy_file, dataset_id)
        
        print(f"File saved: {stored_name}")
        print(f"Relative path: {rel_path}")
        print(f"Size: {size}")
        
        # Check if exists
        full_path = storage_service.storage_root / rel_path
        if full_path.exists():
            print("OK: File exists on disk")
        else:
            print("ERROR: File NOT found on disk")
            return
            
        # Get URL
        url = await storage_service.get_image_url(rel_path)
        print(f"Generated URL: {url}")
        
        # Delete it
        deleted = await storage_service.delete_image(rel_path)
        if deleted:
            print("OK: File deleted")
        else:
            print("ERROR: Deletion failed")
            
        print("\n[SUCCESS] StorageService basic functions verified.")
        
    finally:
        # Cleanup test dir
        if Path("./test_storage").exists():
            shutil.rmtree("./test_storage")

if __name__ == "__main__":
    # Mock settings for bypass validation
    os.environ["POSTGRES_USER"] = "test"
    os.environ["POSTGRES_PASSWORD"] = "test"
    os.environ["POSTGRES_HOST"] = "localhost"
    os.environ["POSTGRES_DB"] = "test"
    os.environ["SECRET_KEY"] = "test"
    
    asyncio.run(test_storage())
