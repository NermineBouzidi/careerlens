from dataclasses import dataclass
from uuid import uuid4

from app.core.exceptions import EmptyDocumentError
from app.models.cv import Chunk
from app.services.chunking import chunk_cv, normalize_text
from app.services.parsing import get_parser

MIN_CHARACTERS = 50


@dataclass
class IngestionResult:
    session_id: str
    filename: str
    text: str
    chunks: list[Chunk]


class IngestionService:
    def ingest(self, filename: str, data: bytes) -> IngestionResult:
        parser = get_parser(filename)
        text = normalize_text(parser.parse(data))
        if len(text) < MIN_CHARACTERS:
            raise EmptyDocumentError(
                "No readable text found. Scanned (image-only) CVs are not supported yet."
            )
        return IngestionResult(
            session_id=uuid4().hex,
            filename=filename,
            text=text,
            chunks=chunk_cv(text),
        )


def get_ingestion_service() -> IngestionService:
    return IngestionService()
