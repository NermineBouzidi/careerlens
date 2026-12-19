from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool

from app.models.generation import (
    CoverLetterRequest,
    CoverLetterResponse,
    InterviewRequest,
    InterviewResponse,
    JobRequest,
    MatchResponse,
)
from app.services.generation import GenerationService, get_generation_service

router = APIRouter(tags=["generation"])

Service = Annotated[GenerationService, Depends(get_generation_service)]


@router.post("/match", response_model=MatchResponse)
async def match(request: JobRequest, service: Service) -> MatchResponse:
    return await run_in_threadpool(
        service.match, request.session_id, request.job_description, request.language
    )


@router.post("/cover-letter", response_model=CoverLetterResponse)
async def cover_letter(
    request: CoverLetterRequest, service: Service
) -> CoverLetterResponse:
    return await run_in_threadpool(
        service.cover_letter,
        request.session_id,
        request.job_description,
        request.language,
        request.tone,
    )


@router.post("/interview-prep", response_model=InterviewResponse)
async def interview_prep(
    request: InterviewRequest, service: Service
) -> InterviewResponse:
    return await run_in_threadpool(
        service.interview_prep,
        request.session_id,
        request.job_description,
        request.language,
        request.num_questions,
    )
