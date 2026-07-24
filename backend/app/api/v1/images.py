from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.db.session import get_db
from backend.app.models.image import Image
from backend.app.models.annotation import Annotation
from backend.app.services.storage_service import storage_service
from sqlalchemy import select

router = APIRouter(prefix="/images", tags=["images"])

@router.delete("/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_image(image_id: int, db: AsyncSession = Depends(get_db)):
    """Delete an image and its annotations."""
    image = await db.get(Image, image_id)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
        
    # Delete annotations associated with this image
    # Note: If there are foreign key cascades, this might happen automatically,
    # but let's do it explicitly or rely on SQLAlchemy delete.
    annotations_query = select(Annotation).where(Annotation.image_id == image_id)
    annotations_result = await db.execute(annotations_query)
    for ann in annotations_result.scalars().all():
        await db.delete(ann)
        
    # Delete physical file from storage
    try:
        await storage_service.delete_file(image.file_path)
    except Exception as e:
        print(f"Failed to delete file {image.file_path}: {e}")
        # Proceed with DB deletion even if file removal fails

    await db.delete(image)
    await db.commit()
