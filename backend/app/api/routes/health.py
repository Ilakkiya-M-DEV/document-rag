import logging

from fastapi import APIRouter

from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check backend health",
)
def health_check() -> HealthResponse:
    """Return a small status response when the backend is available."""
    logger.info("health_check_succeeded", extra={"event": "api.health"})
    return HealthResponse(
        status="healthy",
        message="Document RAG backend is running",
    )
