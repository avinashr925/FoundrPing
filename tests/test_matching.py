"""Tests for explainable founder matching and ranking engine."""

from sqlalchemy.orm import joinedload

from backend.database import SessionLocal
from backend.models import Founder
from backend.schemas import ProjectItem, UserProfilePayload
from backend.services.matcher import rank_founders
from data_pipeline.load_db import load_database


def _load_founders():
    load_database()
    db = SessionLocal()
    try:
        return db.query(Founder).options(joinedload(Founder.startup)).all()
    finally:
        db.close()


def test_matching_filters_unverified_by_default():
    founders = _load_founders()
    profile = UserProfilePayload(
        name="Test Student",
        college="IIT Madras",
        skills=["Python", "Go", "Kubernetes"],
        interests=["AI / ML", "DevTools"],
        target_roles=["Backend Engineer Intern"],
        preferred_cities=["Bengaluru"],
    )
    verified_only = rank_founders(profile, founders, include_unverified=False)
    assert len(verified_only) > 50
    assert all(m.founder.verified and m.founder.startup.verified for m in verified_only)

    sample_startup = founders[0].startup
    unverified_founder = Founder(
        id="synthetic-unverified",
        startup_id=sample_startup.id,
        name="Unverified Test Founder",
        role="Co-Founder",
        bio_facts=["Test synthetic record"],
        education=[],
        past_companies=[],
        email_status="unverified",
        email_candidates=[],
        source_urls=[],
        verified=False,
    )
    unverified_founder.startup = sample_startup
    augmented = list(founders) + [unverified_founder]

    still_filtered = rank_founders(profile, augmented, include_unverified=False)
    assert len(still_filtered) == len(verified_only)
    with_unverified = rank_founders(profile, augmented, include_unverified=True)
    assert len(with_unverified) == len(verified_only) + 1


def test_matching_rewards_warm_path_and_stack():
    founders = _load_founders()
    ml_profile = UserProfilePayload(
        name="Ananya",
        college="IIT Madras",
        skills=["Python", "PyTorch", "LLM", "Speech AI", "Kubernetes"],
        interests=["AI / ML"],
        target_roles=["ML Engineer Intern"],
        projects=[ProjectItem(name="IndicSpeech", description="Indic ASR", tech_stack=["Python", "PyTorch", "Speech AI"])],
        preferred_cities=["Bengaluru"],
    )
    ranked = rank_founders(ml_profile, founders)
    top_names = [m.founder.startup.name for m in ranked[:10]]
    assert "Sarvam AI" in top_names

    sarvam_match = next(m for m in ranked if m.founder.startup.name == "Sarvam AI")
    assert sarvam_match.score_breakdown.total_score > 50
    assert any("Shared" in w or "Matches" in w or "Alma mater" in w for w in sarvam_match.why_this_person)


def test_matching_determinism_and_api_filters():
    from fastapi.testclient import TestClient
    from backend.main import app

    founders = _load_founders()
    p = UserProfilePayload(
        name="Deterministic Tester",
        college="BITS Pilani",
        skills=["Go", "Kubernetes", "PostgreSQL"],
        interests=["DevTools", "SaaS"],
        target_roles=["Backend Engineer Intern"],
        preferred_cities=["Bengaluru"],
    )
    run1 = rank_founders(p, founders)
    run2 = rank_founders(p, founders)
    assert [m.founder.id for m in run1[:15]] == [m.founder.id for m in run2[:15]]
    assert [m.score_breakdown.total_score for m in run1[:15]] == [m.score_breakdown.total_score for m in run2[:15]]

    with TestClient(app) as client:
        res = client.get("/api/founders?city=Bengaluru&sector=DevTools&sort=name&limit=10&offset=0")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] >= 1
        names = [it["founder"]["name"] for it in data["items"]]
        assert names == sorted(names)
        assert all(it["founder"]["startup"]["city"] == "Bengaluru" for it in data["items"])
        assert all(it["founder"]["startup"]["sector"] == "DevTools" for it in data["items"])


def test_matching_handles_sparse_profile_without_fabricating_scores():
    founders = _load_founders()
    sparse = UserProfilePayload(name="Minimal Student")
    ranked = rank_founders(sparse, founders)
    assert len(ranked) > 50
    for item in ranked:
        assert item.score_breakdown.skill_overlap == 0.0
        assert 0.0 <= item.score_breakdown.total_score <= 100.0


def test_matching_deduplicates_duplicate_skills():
    founders = _load_founders()
    single = UserProfilePayload(name="Single Skill", skills=["Python"], preferred_cities=["Bengaluru"])
    duped = UserProfilePayload(name="Duped Skill", skills=["Python", "python", "PYTHON"], preferred_cities=["Bengaluru"])
    r1 = {m.founder.id: m.score_breakdown.skill_overlap for m in rank_founders(single, founders)}
    r2 = {m.founder.id: m.score_breakdown.skill_overlap for m in rank_founders(duped, founders)}
    assert r1 == r2
