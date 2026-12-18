import re

from app.models.cv import Chunk

SECTION_ALIASES: dict[str, list[str]] = {
    "summary": [
        "summary",
        "profile",
        "about",
        "about me",
        "objective",
        "profil",
        "résumé",
    ],
    "experience": [
        "experience",
        "work experience",
        "professional experience",
        "employment",
        "expérience",
        "expériences",
        "expérience professionnelle",
        "expériences professionnelles",
    ],
    "education": ["education", "academic background", "formation", "études"],
    "skills": [
        "skills",
        "technical skills",
        "compétences",
        "compétences techniques",
        "competences",
    ],
    "projects": ["projects", "personal projects", "projets"],
    "languages": ["languages", "langues"],
    "certifications": ["certifications", "certificates", "certificats"],
}

_HEADINGS = {
    alias: name for name, aliases in SECTION_ALIASES.items() for alias in aliases
}
_MAX_HEADING_LENGTH = 40


def normalize_text(text: str) -> str:
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _match_heading(line: str) -> str | None:
    if len(line) > _MAX_HEADING_LENGTH:
        return None
    return _HEADINGS.get(line.rstrip(":").strip().lower())


def _split_sections(text: str) -> list[tuple[str, list[str]]]:
    sections: list[tuple[str, list[str]]] = []
    current = "header"
    buffer: list[str] = []
    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            continue
        heading = _match_heading(line)
        if heading:
            if buffer:
                sections.append((current, buffer))
            current, buffer = heading, []
        else:
            buffer.append(line)
    if buffer:
        sections.append((current, buffer))
    return sections


def _split_long_line(line: str, max_chars: int) -> list[str]:
    if len(line) <= max_chars:
        return [line]
    parts: list[str] = []
    current = ""
    for word in line.split():
        if current and len(current) + 1 + len(word) > max_chars:
            parts.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        parts.append(current)
    return parts


def _size(lines: list[str]) -> int:
    return sum(len(line) + 1 for line in lines)


def _pack_lines(lines: list[str], max_chars: int, overlap_lines: int) -> list[str]:
    pieces = [part for line in lines for part in _split_long_line(line, max_chars)]
    chunks: list[str] = []
    current: list[str] = []
    for piece in pieces:
        if current and _size(current) + len(piece) + 1 > max_chars:
            chunks.append("\n".join(current))
            carry = current[-overlap_lines:] if overlap_lines else []
            if _size(carry) + len(piece) + 1 > max_chars:
                carry = []
            current = carry
        current.append(piece)
    if current:
        chunks.append("\n".join(current))
    return chunks


def chunk_cv(text: str, max_chars: int = 1200, overlap_lines: int = 1) -> list[Chunk]:
    chunks: list[Chunk] = []
    for section, lines in _split_sections(text):
        for body in _pack_lines(lines, max_chars, overlap_lines):
            chunks.append(Chunk(index=len(chunks), section=section, text=body))
    return chunks
