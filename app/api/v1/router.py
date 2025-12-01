from fastapi import APIRouter
from app.api.v1 import datasets, labels, annotations, users, tasks, ml_models, analysis 

api_router = APIRouter()

api_router.include_router(datasets.router)
api_router.include_router(annotations.router)
api_router.include_router(labels.router)
api_router.include_router(users.router)
api_router.include_router(tasks.router)
api_router.include_router(ml_models.router)
api_router.include_router(analysis.router)