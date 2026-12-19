import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories.vector_store import ChromaVectorStore
from app.services.llm import get_llm_provider
from app.services.retrieval import RetrievalService, get_retrieval_service
from tests.fakes import FakeEmbedder, FakeLLM


@pytest.fixture
def llm():
    return FakeLLM()


@pytest.fixture
def client(tmp_path, llm):
    service = RetrievalService(
        FakeEmbedder(), ChromaVectorStore(str(tmp_path / "chroma"))
    )
    app.dependency_overrides[get_retrieval_service] = lambda: service
    app.dependency_overrides[get_llm_provider] = lambda: llm
    yield TestClient(app)
    app.dependency_overrides.clear()
