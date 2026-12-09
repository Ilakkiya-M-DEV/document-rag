from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_retrieval_service
from app.api.schemas.retrieval import RetrievalRequest, RetrievalResponseSchema
from app.retrieval.service import RetrievalService

router = APIRouter(prefix="/documents", tags=["semantic retrieval"])


@router.post(
    "/{document_id}/search",
    response_model=RetrievalResponseSchema,
    summary="Search one document's chunks by semantic similarity",
    description=(
        "Embeds the query with the document's compatible pinned embedding model, "
        "searches its Chroma collection, and resolves source text from SQLite. "
        "Distances are raw metric values, not percentages."
    ),
)
def search_document(
    document_id: str,
    request: RetrievalRequest,
    service: Annotated[RetrievalService, Depends(get_retrieval_service)],
) -> RetrievalResponseSchema:
    return RetrievalResponseSchema.from_result(
        service.search(document_id, request.query, request.top_k)
    )
