from fastapi import APIRouter

from app.api.routes.documents import router as documents_router
from app.api.routes.embeddings import router as embeddings_router
from app.api.routes.embeddings import storage_router as vector_storage_router
from app.api.routes.health import router as health_router
from app.api.routes.retrieval import router as retrieval_router

api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)
api_router.include_router(documents_router)
api_router.include_router(embeddings_router)
api_router.include_router(vector_storage_router)
api_router.include_router(retrieval_router)
