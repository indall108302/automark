from backend.app.db.session import sessionmanager
from sqlalchemy import text
import asyncio

async def list_datasets():
    sessionmanager.init_db()
    async with sessionmanager.session_factory() as s:
        res = await s.execute(text('SELECT id, name, is_sequence, created_at FROM datasets ORDER BY id DESC LIMIT 5'))
        print("Latest Datasets:")
        for row in res:
            print(f"ID: {row[0]}, Name: {row[1]}, Sequence: {row[2]}, Created: {row[3]}")

if __name__ == "__main__":
    asyncio.run(list_datasets())
