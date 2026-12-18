from tests.helpers import DOCX_TYPE, make_docx


def test_upload_docx_returns_chunks(client):
    data = make_docx(
        [
            "Jane Doe",
            "EXPERIENCE",
            "Backend developer at Acme. Built REST APIs with FastAPI and PostgreSQL.",
            "SKILLS",
            "Python, FastAPI, Docker, SQL",
        ]
    )
    response = client.post("/api/v1/cv", files={"file": ("cv.docx", data, DOCX_TYPE)})
    assert response.status_code == 201
    body = response.json()
    assert len(body["session_id"]) == 32
    assert "experience" in body["sections"]
    assert len(body["chunks"]) >= 2


def test_unsupported_extension_is_rejected(client):
    response = client.post(
        "/api/v1/cv", files={"file": ("cv.txt", b"hello", "text/plain")}
    )
    assert response.status_code == 415


def test_empty_document_is_rejected(client):
    response = client.post(
        "/api/v1/cv", files={"file": ("cv.docx", make_docx([]), DOCX_TYPE)}
    )
    assert response.status_code == 422


def test_corrupted_pdf_is_rejected(client):
    response = client.post(
        "/api/v1/cv", files={"file": ("cv.pdf", b"not a real pdf", "application/pdf")}
    )
    assert response.status_code == 422


def test_oversized_file_is_rejected(client):
    big = b"x" * (5 * 1024 * 1024 + 1)
    response = client.post(
        "/api/v1/cv", files={"file": ("cv.pdf", big, "application/pdf")}
    )
    assert response.status_code == 413
