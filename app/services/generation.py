from typing import Annotated, TypeVar

from fastapi import Depends
from pydantic import BaseModel, ValidationError

from app.core.exceptions import LLMOutputError
from app.models.generation import (
    CoverLetterResponse,
    Evidence,
    InterviewResponse,
    InterviewResult,
    MatchResponse,
    MatchResult,
)
from app.services.job_parsing import split_requirements
from app.services.llm import LLMProvider, get_llm_provider
from app.services.llm_output import parse_json_object
from app.services.prompts import escape_untrusted, load_system_prompt, render_prompt
from app.services.retrieval import RetrievalService, get_retrieval_service

LANGUAGE_NAMES = {"en": "English", "fr": "French"}
TONE_DESCRIPTIONS = {
    "formal": "formal and professional",
    "friendly": "warm and personable, while staying professional",
    "concise": "direct and concise, no filler, under 200 words",
}
MAX_JSON_ATTEMPTS = 2

T = TypeVar("T", bound=BaseModel)


class GenerationService:
    def __init__(self, retrieval: RetrievalService, llm: LLMProvider) -> None:
        self._retrieval = retrieval
        self._llm = llm

    # ---- public features -------------------------------------------------
    def match(
        self, session_id: str, job_description: str, language: str
    ) -> MatchResponse:
        evidence = self._gather_evidence(session_id, job_description)
        result = self._complete_json(
            "match",
            MatchResult,
            evidence,
            job_description=job_description,
            language=language,
            max_tokens=1500,
        )
        valid_ids = {item.id for item in evidence}
        for item in result.matched:
            item.evidence_ids = [i for i in item.evidence_ids if i in valid_ids]
        # A "match" that cites no real evidence is ungrounded: drop it.
        result.matched = [item for item in result.matched if item.evidence_ids]
        return MatchResponse(result=result, evidence=evidence)

    def cover_letter(
        self, session_id: str, job_description: str, language: str, tone: str
    ) -> CoverLetterResponse:
        evidence = self._gather_evidence(session_id, job_description)
        prompt = render_prompt(
            "cover_letter",
            job_description=escape_untrusted(job_description),
            evidence=self._evidence_block(evidence),
            language_name=LANGUAGE_NAMES[language],
            tone_description=TONE_DESCRIPTIONS[tone],
        )
        letter = self._llm.generate(load_system_prompt(), prompt, max_tokens=1200)
        return CoverLetterResponse(letter=letter.strip(), evidence=evidence)

    def interview_prep(
        self, session_id: str, job_description: str, language: str, num_questions: int
    ) -> InterviewResponse:
        evidence = self._gather_evidence(session_id, job_description)
        result = self._complete_json(
            "interview",
            InterviewResult,
            evidence,
            job_description=job_description,
            language=language,
            max_tokens=3000,
            num_questions=str(num_questions),
        )
        valid_ids = {item.id for item in evidence}
        for question in result.questions:
            question.evidence_ids = [i for i in question.evidence_ids if i in valid_ids]
        return InterviewResponse(result=result, evidence=evidence)

    # ---- helpers ---------------------------------------------------------
    def _gather_evidence(self, session_id: str, job_description: str) -> list[Evidence]:
        chunks = self._retrieval.search_many(
            session_id, split_requirements(job_description)
        )
        return [
            Evidence(
                id=f"E{rank}", section=chunk.section, text=chunk.text, score=chunk.score
            )
            for rank, chunk in enumerate(chunks, start=1)
        ]

    @staticmethod
    def _evidence_block(evidence: list[Evidence]) -> str:
        return "\n".join(
            f'<evidence id="{item.id}" section="{item.section}">\n'
            f"{escape_untrusted(item.text)}\n</evidence>"
            for item in evidence
        )

    def _complete_json(
        self,
        template: str,
        model: type[T],
        evidence: list[Evidence],
        *,
        job_description: str,
        language: str,
        max_tokens: int,
        **extra: str,
    ) -> T:
        prompt = render_prompt(
            template,
            job_description=escape_untrusted(job_description),
            evidence=self._evidence_block(evidence),
            language_name=LANGUAGE_NAMES[language],
            **extra,
        )
        for _ in range(MAX_JSON_ATTEMPTS):
            raw = self._llm.generate(
                load_system_prompt(), prompt, max_tokens=max_tokens
            )
            try:
                return model.model_validate(parse_json_object(raw))
            except (LLMOutputError, ValidationError):
                continue
        raise LLMOutputError("The model returned an invalid answer. Please try again.")


def get_generation_service(
    retrieval: Annotated[RetrievalService, Depends(get_retrieval_service)],
    llm: Annotated[LLMProvider, Depends(get_llm_provider)],
) -> GenerationService:
    return GenerationService(retrieval, llm)
