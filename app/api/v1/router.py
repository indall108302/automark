from fastapi import APIRouter
from app.api.v1 import datasets, labels, annotations

api_router = APIRouter()

api_router.include_router(datasets.router)
api_router.include_router(annotations.router)
api_router.include_router(labels.router)
# api_router.include_router(tasks.router)
# api_router.include_router(analysis.router)
# api_router.include_router(export.router)
