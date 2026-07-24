import asyncio
import os
import sys
import urllib.request
from pathlib import Path

# Добавляем корень проекта в sys.path, чтобы работал импорт 'backend.X'
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Устанавливаем переменные окружения ДО импорта модулей приложения
os.environ["POSTGRES_USER"] = os.environ.get("POSTGRES_USER", "user")
os.environ["POSTGRES_PASSWORD"] = os.environ.get("POSTGRES_PASSWORD", "password")
os.environ["POSTGRES_HOST"] = os.environ.get("POSTGRES_HOST", "localhost")
os.environ["POSTGRES_DB"] = os.environ.get("POSTGRES_DB", "db")
os.environ["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev_secret_key_123")

# Теперь можно импортировать
from backend.app.db.session import SessionManager
from backend.app.models.ml_model import MLModel
from backend.app.db.base import Base

async def download_weights():
    weights_url = "https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_large.pt"
    # Путь относительно корня проекта
    weights_path = Path("storage/models/sam2/sam2.1_hiera_large.pt")
    
    if not weights_path.exists():
        print(f"Downloading SAM2.1 weights to {weights_path}...")
        weights_path.parent.mkdir(parents=True, exist_ok=True)
        
        def progress(count, block_size, total_size):
            percent = int(count * block_size * 100 / total_size)
            print(f"\rProgress: {percent}%", end="")

        try:
            urllib.request.urlretrieve(weights_url, str(weights_path), reporthook=progress)
            print("\nDownload complete.")
        except Exception as e:
            print(f"\nWarning: Could not download weights automatically ({e}).")
    else:
        print("Weights already exist.")

async def setup():
    print("=== Automark 2.0 SAM2.1 Dev Setup ===")
    
    # 1. Загрузка весов
    await download_weights()
    
    # 2. Инициализация БД
    session_manager = SessionManager()
    session_manager.init_db()
    
    async with session_manager.engine.begin() as conn:
        print("Creating tables...")
        await conn.run_sync(Base.metadata.create_all)
    
    async with session_manager.session_factory() as session:
        print("Checking default SAM2.1 model entry in DB...")
        from sqlalchemy import select
        res = await session.execute(select(MLModel).where(MLModel.name == "SAM2.1-Hiera-Large"))
        model = res.scalar_one_or_none()
        
        if not model:
            print("Adding SAM2.1-Hiera-Large model entry...")
            new_model = MLModel(
                name="SAM2.1-Hiera-Large",
                display_name="SAM2.1 Unified Engine",
                model_type="segmentation",
                framework="pytorch",
                model_path="storage/models/sam2/sam2.1_hiera_large.pt",
                config_path="configs/sam2.1/sam2.1_hiera_l.yaml",
                is_active=True,
                is_default=True,
                parameters={"text_prompt_supported": True, "video_tracking_supported": True}
            )
            session.add(new_model)
            await session.commit()
            print("SAM2.1 model entry added.")
        else:
            model.model_path = "storage/models/sam2/sam2.1_hiera_large.pt"
            model.config_path = "configs/sam2.1/sam2.1_hiera_l.yaml"
            model.is_default = True
            model.is_active = True
            await session.commit()
            print("Default SAM2.1 model entry updated.")
            
    print("\n[SUCCESS] Setup complete. SAM2.1 System is ready to work.")

if __name__ == "__main__":
    asyncio.run(setup())
