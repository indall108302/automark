from backend.app.db.session import sessionmanager
from sqlalchemy import text
import asyncio

async def check():
    sessionmanager.init_db()
    async with sessionmanager.session_factory() as s:
        res = await s.execute(text('SELECT id, original_filename, file_size FROM images WHERE dataset_id=45 LIMIT 5'))
        for row in res:
            print(f"ID: {row[0]}, File: {row[1]}, Size: {row[2]} bytes")

if __name__ == "__main__":
    asyncio.run(check())
