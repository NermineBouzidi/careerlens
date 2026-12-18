from typing import Protocol

import chromadb
from chromadb.errors import NotFoundError

from app.core.exceptions import SessionNotFoundError
from app.models.cv import Chunk
from app.models.retrieval import RetrievedChunk


class VectorStore(Protocol):
    def add_chunks(
        self, session_id: str, chunks: list[Chunk], embeddings: list[list[float]]
    ) -> None: ...

    def search(
        self, session_id: str, query_embedding: list[float], top_k: int
    ) -> list[RetrievedChunk]: ...

    def delete_session(self, session_id: str) -> None: ...


class ChromaVectorStore:
    """One ChromaDB collection per CV session: deleting a session = deleting a collection."""

    def __init__(self, path: str) -> None:
        self._client = chromadb.PersistentClient(path=path)

    @staticmethod
    def _name(session_id: str) -> str:
        return f"cv_{session_id}"

    def add_chunks(
        self, session_id: str, chunks: list[Chunk], embeddings: list[list[float]]
    ) -> None:
        collection = self._client.get_or_create_collection(
            name=self._name(session_id),
            configuration={"hnsw": {"space": "cosine"}},
        )
        collection.add(
            ids=[str(chunk.index) for chunk in chunks],
            documents=[chunk.text for chunk in chunks],
            embeddings=embeddings,
            metadatas=[
                {"section": chunk.section, "index": chunk.index} for chunk in chunks
            ],
        )

    def search(
        self, session_id: str, query_embedding: list[float], top_k: int
    ) -> list[RetrievedChunk]:
        try:
            collection = self._client.get_collection(name=self._name(session_id))
        except NotFoundError as exc:
            raise SessionNotFoundError("Unknown or expired session.") from exc

        count = collection.count()
        if count == 0:
            return []
        result = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, count),
            include=["documents", "metadatas", "distances"],
        )
        return [
            RetrievedChunk(
                index=int(metadata["index"]),
                section=str(metadata["section"]),
                text=document,
                score=round(1.0 - distance, 4),  # cosine distance -> similarity
            )
            for document, metadata, distance in zip(
                result["documents"][0], result["metadatas"][0], result["distances"][0]
            )
        ]

    def delete_session(self, session_id: str) -> None:
        try:
            self._client.delete_collection(name=self._name(session_id))
        except NotFoundError as exc:
            raise SessionNotFoundError("Unknown or expired session.") from exc
