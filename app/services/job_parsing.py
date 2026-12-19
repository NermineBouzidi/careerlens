import re

_BULLET = re.compile(r"^\s*(?:[-*•·▪●]|\d+[.)])\s*")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_MIN_LENGTH = 25
_MAX_LENGTH = 300


def split_requirements(text: str, max_queries: int = 8) -> list[str]:
    """Turn a job posting into search queries: the whole text first, then its lines."""
    overall = text.strip()[:600]
    queries = [overall]
    seen = {overall.lower()}
    for raw_line in text.splitlines():
        line = _BULLET.sub("", raw_line).strip()
        for sentence in _SENTENCE_END.split(line):
            sentence = sentence.strip()[:_MAX_LENGTH]
            if len(sentence) >= _MIN_LENGTH and sentence.lower() not in seen:
                seen.add(sentence.lower())
                queries.append(sentence)
    return queries[: max_queries + 1]
