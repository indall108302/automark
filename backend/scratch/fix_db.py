from backend.app.db.session import sessionmanager
from sqlalchemy import text
import asyncio

async def fix_constraints():
    sessionmanager.init_db()
    async with sessionmanager.session_factory() as s:
        try:
            # Drop the unique constraint on stored_filename
            # The name in Postgres is usually 'images_stored_filename_key'
            await s.execute(text('ALTER TABLE images DROP CONSTRAINT IF EXISTS images_stored_filename_key'))
            print("Successfully dropped images_stored_filename_key constraint")
            
            # Add the new composite constraint if it doesn't exist
            # Note: UniqueConstraint in SQLAlchemy model will try to create it, but we can do it manually
            await s.execute(text('ALTER TABLE images ADD CONSTRAINT _dataset_image_uc UNIQUE (dataset_id, stored_filename)'))
            print("Successfully added composite constraint")
            
            await s.commit()
        except Exception as e:
            print(f"Error: {e}")
            await s.rollback()

if __name__ == "__main__":
    asyncio.run(fix_constraints())
