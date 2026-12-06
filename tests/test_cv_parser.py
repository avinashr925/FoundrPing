"""Tests for CV parsing, skills taxonomy, and upload limits."""

import io
from docx import Document

from backend.services.cv_parser import ALL_SKILLS, extract_skills, extract_text_from_bytes, get_sample_profile, parse_cv_text


def test_taxonomy_has_300_plus_skills():
    assert len(ALL_SKILLS) >= 300


def test_skill_aliases_and_normalization():
    skills = extract_skills("Built microservices in py, ts, k8s, postgres, and sklearn with reactjs.")
    assert "Python" in skills
    assert "TypeScript" in skills
    assert "Kubernetes" in skills
    assert "PostgreSQL" in skills
    assert "scikit-learn" in skills
    assert "React" in skills


def test_parse_cv_text_extracts_structured_fields():
    sample_cv = """
    Priya Nair
    priya@example.edu | Bengaluru

    Education
    IIT Bombay - B.Tech in Computer Science (2027)

    Skills
    Python, FastAPI, Docker, PostgreSQL, PyTorch, LLM, React, TypeScript

    Projects
    VectorVault | Python, FastAPI, PostgreSQL
    - Built a hybrid vector search engine with pgvector and async indexing.

    Experience
    Backend Intern at AcmeTech
    """
    profile, notes = parse_cv_text(sample_cv)
    assert profile.name == "Priya Nair"
    assert profile.college and "IIT Bombay" in profile.college
    assert profile.grad_year == 2027
    assert "Python" in profile.skills
    assert "FastAPI" in profile.skills
    assert len(profile.projects) >= 1
    assert profile.projects[0].name == "VectorVault"
    assert "Bengaluru" in profile.preferred_cities
    assert len(notes) >= 1


def test_docx_bytes_extraction():
    doc = Document()
    doc.add_paragraph("Rohan Verma")
    doc.add_paragraph("Skills: Go, Kubernetes, ClickHouse, OpenTelemetry")
    buf = io.BytesIO()
    doc.save(buf)

    text = extract_text_from_bytes(buf.getvalue(), "rohan_cv.docx")
    assert "Rohan Verma" in text
    assert "ClickHouse" in text


def test_sample_profile_is_complete():
    sp = get_sample_profile()
    assert sp.name == "Aarav Mehta"
    assert len(sp.skills) >= 8
    assert len(sp.projects) >= 2
