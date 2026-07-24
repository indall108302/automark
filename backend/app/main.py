from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import settings
from backend.app.db.session import sessionmanager
from backend.app.api.v1.router import api_router


# Create FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Image Annotation Platform with ML Auto-Annotation",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware - ВАЖНО для Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for images - DYNAMIC SERVING
@app.get("/storage/{file_path:path}")
async def serve_storage_file(file_path: str):
    from backend.app.services.storage_service import storage_service
    
    if settings.STORAGE_TYPE == "local":
        full_path = Path(settings.STORAGE_PATH) / file_path
        if not full_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        return FileResponse(full_path)
    else:
        # S3 Proxy logic - READ INTO MEMORY to avoid context closure issues
        try:
            async with storage_service._get_s3_client() as s3:
                response = await s3.get_object(Bucket=settings.S3_BUCKET, Key=file_path)
                content = await response['Body'].read()
                return Response(
                    content=content,
                    media_type=response.get('ContentType', 'application/octet-stream')
                )
        except Exception as e:
            print(f"Error proxying S3 file: {e}")
            raise HTTPException(status_code=404, detail="File not found in S3")

# Include API router
app.include_router(api_router, prefix=settings.API_V1_STR)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database connection pool and storage."""
    sessionmanager.init_db()
    from backend.app.services.storage_service import storage_service
    await storage_service.ensure_bucket_exists()
    print(f"[OK] Database initialized")
    print(f"[OK] Storage path: {settings.STORAGE_PATH}")

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "AutoMark API",
        "version": settings.VERSION,
        "docs": "/docs",
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}