from fastapi import APIRouter
from backend.app.api.v1 import (
    annotations, analysis, users, export, 
    ml_models, labels, tasks, datasets, ml_inference,
    training, images
)

api_router = APIRouter()

api_router.include_router(datasets.router)
api_router.include_router(images.router)
api_router.include_router(annotations.router)
api_router.include_router(labels.router)
api_router.include_router(users.router)
api_router.include_router(tasks.router)
api_router.include_router(ml_models.router)
api_router.include_router(analysis.router)
api_router.include_router(export.router)
api_router.include_router(ml_inference.router)
api_router.include_router(training.router)