from pydantic import BaseModel, Field

SESSION_ID_PATTERN = r"^[0-9a-f]{32}$"


class RetrievedChunk(BaseModel):
    index: int
    section: str
    text: str
    score: float


class SearchRequest(BaseModel):
    session_id: str = Field(pattern=SESSION_ID_PATTERN)
    query: str = Field(min_length=3, max_length=10_000)
    top_k: int = Field(default=6, ge=1, le=20)


class SearchResponse(BaseModel):
    session_id: str
    query: str
    results: list[RetrievedChunk]
