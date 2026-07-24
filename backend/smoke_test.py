import sys
import os
from pathlib import Path

# Add backend to sys.path
sys.path.append(str(Path(__file__).parent.parent))

# Set default env vars for testing if missing
os.environ["POSTGRES_USER"] = os.environ.get("POSTGRES_USER", "user")
os.environ["POSTGRES_PASSWORD"] = os.environ.get("POSTGRES_PASSWORD", "password")
os.environ["POSTGRES_HOST"] = os.environ.get("POSTGRES_HOST", "localhost")
os.environ["POSTGRES_DB"] = os.environ.get("POSTGRES_DB", "db")
os.environ["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev_secret_key_123")

try:
    from backend.app.core.config import settings
    print("OK: Configuration loaded")
    
    from backend.app.main import app
    print("OK: FastAPI app imported successfully")
    
    from backend.app.services.storage_service import storage_service
    print("OK: StorageService initialized")
    
    from backend.app.db.session import SessionManager
    print("OK: SessionManager imported")
    
    from backend.app.ml.sam2_inference import SAM2Inference
    print("OK: SAM2Inference engine initialized")

    from backend.app.ml.model_manager import model_manager
    print("OK: ModelManager initialized")

    print("\n[SUCCESS] Basic imports and initializations for SAM2.1 architecture are working cleanly.")
except Exception as e:
    print(f"\n[ERROR] Smoke test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
