from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.core.exceptions import SessionNotFoundError
from app.models.retrieval import SearchRequest, SearchResponse
from app.services.retrieval import RetrievalService, get_retrieval_service

router = APIRouter(tags=["search"])


@router.post("/search", response_model=SearchResponse)
async def search(
    request: SearchRequest,
    retrieval: Annotated[RetrievalService, Depends(get_retrieval_service)],
) -> SearchResponse:
    try:
        results = await run_in_threadpool(
            retrieval.search, request.session_id, request.query, request.top_k
        )
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return SearchResponse(
        session_id=request.session_id, query=request.query, results=results
    )
