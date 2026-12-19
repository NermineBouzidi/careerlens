from functools import lru_cache

from app.core.config import get_settings
from app.models.cv import Chunk
from app.models.retrieval import RetrievedChunk
from app.repositories.vector_store import ChromaVectorStore, VectorStore
from app.services.embedding import Embedder, get_embedder


class RetrievalService:
    def __init__(self, embedder: Embedder, store: VectorStore) -> None:
        self._embedder = embedder
        self._store = store

    def index(self, session_id: str, chunks: list[Chunk]) -> None:
        # The section label is embedded with the text: "skills\nPython, FastAPI" is
        # easier to match than the bare list of words.
        texts = [f"{chunk.section}\n{chunk.text}" for chunk in chunks]
        self._store.add_chunks(session_id, chunks, self._embedder.embed_passages(texts))

    def search(
        self, session_id: str, query: str, top_k: int = 6
    ) -> list[RetrievedChunk]:
        return self._store.search(session_id, self._embedder.embed_query(query), top_k)

    def search_many(
        self, session_id: str, queries: list[str], per_query_k: int = 3, limit: int = 6
    ) -> list[RetrievedChunk]:
        """Search with several queries; keep each chunk's best score, return the top ones."""
        best: dict[int, RetrievedChunk] = {}
        for query in queries:
            for chunk in self.search(session_id, query, per_query_k):
                current = best.get(chunk.index)
                if current is None or chunk.score > current.score:
                    best[chunk.index] = chunk
        return sorted(best.values(), key=lambda chunk: chunk.score, reverse=True)[
            :limit
        ]

    def delete(self, session_id: str) -> None:
        self._store.delete_session(session_id)


@lru_cache
def get_retrieval_service() -> RetrievalService:
    settings = get_settings()
    return RetrievalService(get_embedder(), ChromaVectorStore(settings.chroma_path))
