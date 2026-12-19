from typing import Literal

from pydantic import BaseModel, Field

from app.models.retrieval import SESSION_ID_PATTERN

Language = Literal["en", "fr"]
Tone = Literal["formal", "friendly", "concise"]


class JobRequest(BaseModel):
    session_id: str = Field(pattern=SESSION_ID_PATTERN)
    job_description: str = Field(min_length=50, max_length=15_000)
    language: Language = "en"


class CoverLetterRequest(JobRequest):
    tone: Tone = "formal"


class InterviewRequest(JobRequest):
    num_questions: int = Field(default=6, ge=3, le=10)


class Evidence(BaseModel):
    id: str
    section: str
    text: str
    score: float


class SkillMatch(BaseModel):
    requirement: str
    evidence_ids: list[str]


class MatchResult(BaseModel):
    score: int = Field(ge=0, le=100)
    summary: str
    matched: list[SkillMatch]
    gaps: list[str]


class MatchResponse(BaseModel):
    result: MatchResult
    evidence: list[Evidence]


class CoverLetterResponse(BaseModel):
    letter: str
    evidence: list[Evidence]


class InterviewQuestion(BaseModel):
    question: str
    category: str
    suggested_answer: str
    evidence_ids: list[str]
    preparation_tip: str | None = None


class InterviewResult(BaseModel):
    questions: list[InterviewQuestion]


class InterviewResponse(BaseModel):
    result: InterviewResult
    evidence: list[Evidence]
