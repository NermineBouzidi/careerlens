from io import BytesIO
from pathlib import Path
from typing import Protocol

from docx import Document
from pypdf import PdfReader

from app.core.exceptions import DocumentParseError, UnsupportedFileTypeError


class DocumentParser(Protocol):
    def parse(self, data: bytes) -> str: ...


class PdfParser:
    def parse(self, data: bytes) -> str:
        try:
            reader = PdfReader(BytesIO(data))
            pages = [page.extract_text() or "" for page in reader.pages]
        except Exception as exc:
            raise DocumentParseError(
                "Could not read this PDF (corrupted or password-protected)."
            ) from exc
        return "\n".join(pages)


class DocxParser:
    def parse(self, data: bytes) -> str:
        try:
            doc = Document(BytesIO(data))
            parts = [p.text for p in doc.paragraphs]
            for table in doc.tables:
                for row in table.rows:
                    parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        except Exception as exc:
            raise DocumentParseError("Could not read this DOCX file.") from exc
        return "\n".join(parts)


_PARSERS: dict[str, DocumentParser] = {
    ".pdf": PdfParser(),
    ".docx": DocxParser(),
}


def get_parser(filename: str) -> DocumentParser:
    extension = Path(filename).suffix.lower()
    parser = _PARSERS.get(extension)
    if parser is None:
        raise UnsupportedFileTypeError("Only .pdf and .docx files are supported.")
    return parser
