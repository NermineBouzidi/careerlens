import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories.vector_store import ChromaVectorStore
from app.services.retrieval import RetrievalService, get_retrieval_service
from tests.fakes import FakeEmbedder


@pytest.fixture
def client(tmp_path):
    service = RetrievalService(
        FakeEmbedder(), ChromaVectorStore(str(tmp_path / "chroma"))
    )
    app.dependency_overrides[get_retrieval_service] = lambda: service
    yield TestClient(app)
    app.dependency_overrides.clear()
