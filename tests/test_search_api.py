from tests.helpers import DOCX_TYPE, make_docx

CV_PARAGRAPHS = [
    "Jane Doe",
    "EXPERIENCE",
    "Backend developer building FastAPI services with PostgreSQL and Docker.",
    "EDUCATION",
    "Bachelor degree in biology and chemistry, laboratory work.",
    "SKILLS",
    "Photoshop, illustration, watercolor painting, graphic design.",
]


def upload(client) -> str:
    data = make_docx(CV_PARAGRAPHS)
    response = client.post("/api/v1/cv", files={"file": ("cv.docx", data, DOCX_TYPE)})
    assert response.status_code == 201
    return response.json()["session_id"]


def test_search_returns_most_relevant_chunk_first(client):
    session_id = upload(client)
    response = client.post(
        "/api/v1/search",
        json={
            "session_id": session_id,
            "query": "FastAPI backend developer with PostgreSQL",
        },
    )
    assert response.status_code == 200
    results = response.json()["results"]
    assert results[0]["section"] == "experience"
    scores = [r["score"] for r in results]
    assert scores == sorted(scores, reverse=True)


def test_search_respects_top_k(client):
    session_id = upload(client)
    response = client.post(
        "/api/v1/search",
        json={"session_id": session_id, "query": "backend developer", "top_k": 2},
    )
    assert len(response.json()["results"]) == 2


def test_search_unknown_session_returns_404(client):
    response = client.post(
        "/api/v1/search", json={"session_id": "a" * 32, "query": "backend developer"}
    )
    assert response.status_code == 404


def test_search_rejects_malformed_session_id(client):
    response = client.post(
        "/api/v1/search", json={"session_id": "../../etc", "query": "backend developer"}
    )
    assert response.status_code == 422


def test_delete_removes_session_data(client):
    session_id = upload(client)
    assert client.delete(f"/api/v1/cv/{session_id}").status_code == 204
    response = client.post(
        "/api/v1/search", json={"session_id": session_id, "query": "backend developer"}
    )
    assert response.status_code == 404
    assert client.delete(f"/api/v1/cv/{session_id}").status_code == 404
