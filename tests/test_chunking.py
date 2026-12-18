from app.services.chunking import chunk_cv

CV = """Jane Doe
jane@example.com

EXPERIENCE
Backend Developer at Acme (2022-2024)
Built REST APIs with FastAPI and PostgreSQL.

SKILLS
Python, FastAPI, Docker, SQL

Formation
Master en informatique, Université d'Alger
"""


def test_detects_sections_in_english_and_french():
    sections = {c.section for c in chunk_cv(CV)}
    assert {"header", "experience", "skills", "education"} <= sections


def test_text_before_first_heading_is_header():
    first = chunk_cv(CV)[0]
    assert first.section == "header"
    assert "Jane Doe" in first.text


def test_long_section_is_split_with_bounded_size():
    lines = "\n".join(
        f"Line {i} describing backend work with Python" for i in range(100)
    )
    chunks = chunk_cv("EXPERIENCE\n" + lines, max_chars=300)
    assert len(chunks) > 1
    assert all(len(c.text) <= 300 for c in chunks)
    assert [c.index for c in chunks] == list(range(len(chunks)))
