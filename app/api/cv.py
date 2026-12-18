from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi import Path as PathParam
from fastapi.concurrency import run_in_threadpool

from app.core.exceptions import (
    DocumentParseError,
    EmptyDocumentError,
    SessionNotFoundError,
    UnsupportedFileTypeError,
)
from app.models.cv import CVUploadResponse
from app.models.retrieval import SESSION_ID_PATTERN
from app.services.ingestion import IngestionService, get_ingestion_service
from app.services.retrieval import RetrievalService, get_retrieval_service

router = APIRouter(tags=["cv"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


@router.post("/cv", response_model=CVUploadResponse, status_code=201)
async def upload_cv(
    file: Annotated[UploadFile, File()],
    ingestion: Annotated[IngestionService, Depends(get_ingestion_service)],
    retrieval: Annotated[RetrievalService, Depends(get_retrieval_service)],
) -> CVUploadResponse:
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 5 MB).")

    filename = Path(file.filename or "").name
    try:
        result = await run_in_threadpool(ingestion.ingest, filename, data)
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    except (DocumentParseError, EmptyDocumentError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await run_in_threadpool(retrieval.index, result.session_id, result.chunks)

    return CVUploadResponse(
        session_id=result.session_id,
        filename=result.filename,
        characters=len(result.text),
        sections=sorted({chunk.section for chunk in result.chunks}),
        chunks=result.chunks,
    )


@router.delete("/cv/{session_id}", status_code=204)
async def delete_cv(
    session_id: Annotated[str, PathParam(pattern=SESSION_ID_PATTERN)],
    retrieval: Annotated[RetrievalService, Depends(get_retrieval_service)],
) -> None:
    try:
        await run_in_threadpool(retrieval.delete, session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
