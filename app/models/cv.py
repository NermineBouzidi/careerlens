from pydantic import BaseModel


class Chunk(BaseModel):
    index: int
    section: str
    text: str


class CVUploadResponse(BaseModel):
    session_id: str
    filename: str
    characters: int
    sections: list[str]
    chunks: list[Chunk]
