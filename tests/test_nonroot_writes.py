"""Tests verifying runtime SQLite writes work cleanly under a fresh/restricted DB path
and verifying Dockerfile non-root UID 1000 configuration.
"""

from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base, get_db
from backend.main import app
from data_pipeline.load_db import load_database


def test_dockerfile_configures_nonroot_uid_1000():
    dockerfile = (Path(__file__).resolve().parent.parent / "Dockerfile").read_text(encoding="utf-8")
    assert "1000" in dockerfile
    assert "USER 1000:1000" in dockerfile
    assert "chmod -R a+rwX /app/data" in dockerfile


def test_writable_sqlite_session_flow(tmp_path):
    """Simulates a writable /app/data/foundrping.db created separately and exercised via API writes."""
    db_file = tmp_path / "foundrping_nonroot.db"
    test_engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    # Seed into default DB, then copy rows into isolated temp DB
    Base.metadata.create_all(bind=test_engine)
    load_database()

    from backend.database import SessionLocal
    from backend.models import Founder, Startup

    src = SessionLocal()
    dst = TestingSession()
    try:
        for s in src.query(Startup).all():
            dst.merge(Startup(
                id=s.id, name=s.name, website=s.website, one_liner=s.one_liner,
                sector=s.sector, stack_tags=s.stack_tags, city=s.city,
                founded_year=s.founded_year, stage=s.stage, hiring_url=s.hiring_url,
                target_roles=s.target_roles, fit_rationale=s.fit_rationale,
                quality_signals=s.quality_signals, source_urls=s.source_urls,
                last_verified_at=s.last_verified_at, verified=s.verified,
            ))
        for f in src.query(Founder).all():
            dst.merge(Founder(
                id=f.id, startup_id=f.startup_id, name=f.name, role=f.role,
                bio_facts=f.bio_facts, education=f.education, past_companies=f.past_companies,
                public_profile_url=f.public_profile_url, email_status=f.email_status,
                email_candidates=f.email_candidates, source_urls=f.source_urls, verified=f.verified,
            ))
        dst.commit()
    finally:
        src.close()
        dst.close()

    # Ensure owner rw permissions on db_file and dir
    db_file.chmod(0o664)

    def override_get_db():
        d = TestingSession()
        try:
            yield d
        finally:
            d.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        headers = {"X-Session-Id": "nonroot-pytest-session"}
        with TestClient(app) as client:
            sp = client.get("/api/profile/sample").json()
            assert client.post("/api/profile/confirm", json=sp, headers=headers).status_code == 200
            ranked = client.get("/api/founders?limit=5", headers=headers).json()["items"]
            assert len(ranked) == 5
            emails = client.post(
                "/api/emails/generate",
                json={"founder_ids": [ranked[0]["founder"]["id"]], "tone": "friendly"},
                headers=headers,
            ).json()
            assert len(emails) == 1
            tr = client.post(
                "/api/outreach",
                json={"founder_id": ranked[0]["founder"]["id"], "status": "Sent"},
                headers=headers,
            )
            assert tr.status_code == 200
            csv_res = client.get("/api/outreach/export.csv", headers=headers)
            assert csv_res.status_code == 200 and "Sent" in csv_res.text
    finally:
        app.dependency_overrides.clear()
