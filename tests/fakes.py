import math
import re
import zlib


class FakeEmbedder:
    """Deterministic bag-of-words embedder: no model download, texts sharing words are close."""

    DIM = 64

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * self.DIM
        for word in re.findall(r"\w+", text.lower()):
            vector[zlib.crc32(word.encode()) % self.DIM] += 1.0
        norm = math.sqrt(sum(x * x for x in vector)) or 1.0
        return [x / norm for x in vector]

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


class FakeLLM:
    """Returns queued answers and records every prompt it receives."""

    def __init__(self) -> None:
        self.responses: list[str] = []
        self.calls: list[tuple[str, str]] = []

    def generate(self, system: str, user: str, max_tokens: int = 2000) -> str:
        self.calls.append((system, user))
        if not self.responses:
            raise AssertionError("FakeLLM has no queued response")
        return self.responses.pop(0)
