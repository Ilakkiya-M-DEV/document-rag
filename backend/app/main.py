import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging_config import configure_logging
from app.ingestion.exceptions import DocumentError

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    logger.info("application_started", extra={"event": "application.startup"})
    yield
    logger.info("application_stopped", extra={"event": "application.shutdown"})


app = FastAPI(
    title=settings.app_title,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_allowed_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.exception_handler(DocumentError)
async def handle_document_error(
    _request: Request, exception: DocumentError
) -> JSONResponse:
    if exception.status_code >= 500:
        logger.error(
            "document_operation_failed",
            extra={
                "event": "documents.operation_failed",
                "error_type": type(exception).__name__,
            },
        )
    return JSONResponse(
        status_code=exception.status_code,
        content={"detail": exception.detail},
    )


@app.exception_handler(Exception)
async def handle_unexpected_exception(
    request: Request, _exception: Exception
) -> JSONResponse:
    """Log unexpected failures without returning internal details to clients."""
    logger.error(
        "unhandled_request_error",
        extra={
            "event": "http.unhandled_exception",
            "method": request.method,
            "path": request.url.path,
            "error_type": type(_exception).__name__,
        },
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )
