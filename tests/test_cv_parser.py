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


def _make_minimal_pdf(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("latin-1")
    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.extend(f"{off:010d} 00000 n \n".encode())
    out.extend(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(out)


def test_pdf_docx_and_validation_limits_via_api():
    from fastapi.testclient import TestClient
    from backend.main import app

    pdf_bytes = _make_minimal_pdf("Priya Nair IIT Bombay Python FastAPI Docker Bengaluru")
    doc = Document()
    doc.add_paragraph("Rohan Verma")
    doc.add_paragraph("BITS Pilani")
    doc.add_paragraph("Skills: Go, Kubernetes, ClickHouse, React")
    docx_buf = io.BytesIO()
    doc.save(docx_buf)

    with TestClient(app) as client:
        r_pdf = client.post("/api/profile/parse", files={"file": ("cv.pdf", pdf_bytes, "application/pdf")})
        assert r_pdf.status_code == 200
        assert "Python" in r_pdf.json()["extracted"]["skills"]
        assert "FastAPI" in r_pdf.json()["extracted"]["skills"]

        r_docx = client.post(
            "/api/profile/parse",
            files={"file": ("cv.docx", docx_buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        assert r_docx.status_code == 200
        assert "Kubernetes" in r_docx.json()["extracted"]["skills"]

        r_txt = client.post("/api/profile/parse-text", json={"raw_text": "Ananya Iyer\nIIT Madras\nSkills: PyTorch, RAG, Docker"})
        assert r_txt.status_code == 200
        assert "PyTorch" in r_txt.json()["extracted"]["skills"]

        # Reject bad extension, empty file, and >5MB payload
        assert client.post("/api/profile/parse", files={"file": ("cv.txt", b"hello", "text/plain")}).status_code == 400
        assert client.post("/api/profile/parse", files={"file": ("empty.pdf", b"", "application/pdf")}).status_code == 400
        assert client.post("/api/profile/parse", files={"file": ("huge.pdf", b"x" * (5 * 1024 * 1024 + 10), "application/pdf")}).status_code == 400


def test_cv_upload_security_edge_cases():
    import zipfile
    from fastapi.testclient import TestClient
    from pypdf import PdfWriter
    from backend.main import app
    from backend.services import cv_parser

    with TestClient(app) as client:
        # 1. Fake PDF & fake DOCX
        r1 = client.post("/api/profile/parse", files={"file": ("fake.pdf", b"not a pdf %%EOF", "application/pdf")})
        assert r1.status_code == 400
        r2 = client.post("/api/profile/parse", files={"file": ("fake.docx", b"not a zip", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
        assert r2.status_code == 400

        # 2. Truncated / malformed PDF
        r_trunc = client.post(
            "/api/profile/parse",
            files={"file": ("trunc.pdf", b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog", "application/pdf")},
        )
        assert r_trunc.status_code == 400
        assert "Traceback" not in r_trunc.text

        # 3. Encrypted PDF
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        writer.encrypt("secret")
        enc_buf = io.BytesIO()
        writer.write(enc_buf)
        r_enc = client.post("/api/profile/parse", files={"file": ("enc.pdf", enc_buf.getvalue(), "application/pdf")})
        assert r_enc.status_code == 400
        assert "Encrypted" in r_enc.json()["detail"]

        # 4. Plain ZIP renamed as .docx (missing required OOXML entries)
        plain_zip = io.BytesIO()
        with zipfile.ZipFile(plain_zip, "w") as zf:
            zf.writestr("hello.txt", "not a docx")
        r_plain = client.post(
            "/api/profile/parse",
            files={"file": ("plain.docx", plain_zip.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        assert r_plain.status_code == 400

        # 5. Encrypted DOCX marker
        enc_docx = io.BytesIO()
        with zipfile.ZipFile(enc_docx, "w") as zf:
            zf.writestr("EncryptedPackage", b"encrypted")
            zf.writestr("[Content_Types].xml", "<Types/>")
            zf.writestr("word/document.xml", "<document/>")
        r_enc_docx = client.post(
            "/api/profile/parse",
            files={"file": ("enc.docx", enc_docx.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        assert r_enc_docx.status_code == 400
        assert "Encrypted" in r_enc_docx.json()["detail"]

        # 6. Malicious / oversized DOCX ZIP bomb (highly compressed payload exceeding decompressed limit)
        bomb_buf = io.BytesIO()
        with zipfile.ZipFile(bomb_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", "<Types/>")
            zf.writestr("word/document.xml", "<w:document/>")
            zf.writestr("word/bomb.xml", b"A" * (cv_parser.MAX_DOCX_SINGLE_ENTRY_BYTES + 1024))
        assert len(bomb_buf.getvalue()) < 100 * 1024  # tiny compressed archive!
        r_bomb = client.post(
            "/api/profile/parse",
            files={"file": ("bomb.docx", bomb_buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        assert r_bomb.status_code == 400
        assert "decompressed size limit" in r_bomb.json()["detail"]

        # 7. Excessive entry count DOCX
        many_buf = io.BytesIO()
        with zipfile.ZipFile(many_buf, "w") as zf:
            zf.writestr("[Content_Types].xml", "<Types/>")
            zf.writestr("word/document.xml", "<w:document/>")
            for idx in range(cv_parser.MAX_DOCX_ENTRIES + 5):
                zf.writestr(f"extra/{idx}.txt", "x")
        r_many = client.post(
            "/api/profile/parse",
            files={"file": ("many.docx", many_buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        assert r_many.status_code == 400

        # 8. Whitespace-only raw_text & profile name rejected cleanly
        assert client.post("/api/profile/parse-text", json={"raw_text": "   \n  "}).status_code == 422
        assert client.post(
            "/api/profile/confirm",
            json={"name": "   "},
            headers={"X-Session-Id": "session-blank-test"},
        ).status_code == 422


def test_bounded_chunked_upload_stops_early():
    import asyncio
    from fastapi import HTTPException, UploadFile
    from backend.main import parse_cv

    reads = 0

    class _HugeFakeUpload:
        filename = "huge.pdf"

        async def read(self, size: int = -1) -> bytes:
            nonlocal reads
            reads += 1
            return b"%PDF-1.4" + (b"x" * max(0, size - 8))

        async def close(self) -> None:
            return None

    async def _run():
        try:
            await parse_cv(file=_HugeFakeUpload())
            raise AssertionError("Expected HTTPException for oversized upload")
        except HTTPException as exc:
            assert exc.status_code == 400
            assert "5 MB" in exc.detail

    asyncio.run(_run())
    # 5 MB / 64 KB = 80 chunks, stops on chunk 81 without reading unbounded stream
    assert reads == 81
