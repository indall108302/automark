import sys
import os
from pathlib import Path

# Add backend to sys.path
sys.path.append(str(Path(__file__).parent.parent))

try:
    from backend.app.core.config import settings
    print("OK: Configuration loaded")
    
    from backend.app.main import app
    print("OK: FastAPI app imported successfully")
    
    from backend.app.services.storage_service import storage_service
    print("OK: StorageService initialized")
    
    from backend.app.db.session import sessionmanager
    print("OK: SessionManager imported")
    
    print("\n[SUCCESS] Basic imports and initializations are working.")
except Exception as e:
    print(f"\n[ERROR] Smoke test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
