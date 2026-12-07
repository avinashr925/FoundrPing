"""Tests for grounded email generation and strict quality/grounding validation."""

from sqlalchemy.orm import joinedload

from backend.database import SessionLocal
from backend.models import Founder
from backend.services.cv_parser import get_sample_profile
from backend.services.email_generator import generate_grounded_email
from backend.services.email_validator import validate_email
from data_pipeline.load_db import load_database


def _get_founder(startup_id: str) -> Founder:
    load_database()
    db = SessionLocal()
    try:
        return (
            db.query(Founder)
            .options(joinedload(Founder.startup))
            .filter(Founder.startup_id == startup_id)
            .first()
        )
    finally:
        db.close()


def test_generated_template_emails_pass_grounding_across_tones():
    profile = get_sample_profile()
    founder = _get_founder("signoz")
    for tone in ("friendly", "formal", "concise"):
        res = generate_grounded_email(profile, founder, founder.startup, tone=tone)
        val = res["validation"]
        assert val.passed, f"Tone {tone} failed validation: {val.warnings}"
        assert val.subject_word_count < 8
        assert 70 <= val.word_count <= 145
        assert len(res["facts_used"]) >= 2


def test_validator_rejects_ungrounded_entity():
    profile = get_sample_profile()
    founder = _get_founder("signoz")
    bad_body = (
        "Hi Pranay,\n\n"
        "I saw you graduated from Stanford University and worked at SpaceX before SigNoz. "
        "I am Aarav Mehta at IIT Madras and built TraceLite using Python and OpenTelemetry.\n\n"
        "Could we have a 15-minute chat next week?\n\nBest,\nAarav Mehta"
    )
    val = validate_email("Intern chat: SigNoz", bad_body, profile, founder, founder.startup, facts_used=["Project: TraceLite"])
    assert not val.passed
    assert any("Stanford" in w or "SpaceX" in w for w in val.warnings)


def test_validator_rejects_flattery_multiple_asks_and_product_usage():
    profile = get_sample_profile()
    founder = _get_founder("signoz")
    bad_body = (
        "Hi Pranay,\n\n"
        "I am a huge fan of your revolutionary platform and I've been using your product every day! "
        "I am Aarav Mehta at IIT Madras building TraceLite.\n\n"
        "Can we chat for 15 minutes? Also can you refer me to your team?\n\nBest,\nAarav Mehta"
    )
    val = validate_email("This subject definitely has far too many words in it", bad_body, profile, founder, founder.startup, facts_used=["Project: TraceLite"])
    assert not val.passed
    assert any("under 8 words" in w for w in val.warnings)
    assert any("spammy/flattery" in w for w in val.warnings)
    assert any("one clear ask" in w for w in val.warnings)
    assert any("product usage" in w for w in val.warnings)


def test_validator_rejects_ungrounded_subject_and_sentence_starter():
    profile = get_sample_profile()
    founder = _get_founder("signoz")
    clean_body = (
        "Hi Pranay,\n\n"
        "Stanford grad experience aside, I have been following SigNoz in Bengaluru and built TraceLite with Python and OpenTelemetry. "
        "I am Aarav Mehta at IIT Madras targeting Backend Engineer Intern roles and enjoy building observability collectors, ingestion pipelines, and storage tools. "
        "Recently I built IndicDocRAG in PyTorch and Docker for fast technical Q&A retrieval workflows.\n\n"
        "Would you have 15 minutes for a brief chat next week?\n\nBest,\nAarav Mehta"
    )
    # Ungrounded proper noun in subject ("SpaceX") and at sentence start ("Stanford") must both be caught
    val = validate_email("SpaceX Intern <> SigNoz", clean_body, profile, founder, founder.startup, facts_used=["Project: TraceLite"])
    assert not val.passed
    assert any("SpaceX" in w for w in val.warnings)
    assert any("Stanford" in w for w in val.warnings)


def test_generated_emails_pass_for_parenthesized_startup_names():
    profile = get_sample_profile()
    for sid in ("aereo", "vance"):
        founder = _get_founder(sid)
        assert founder is not None
        for tone in ("friendly", "formal", "concise"):
            res = generate_grounded_email(profile, founder, founder.startup, tone=tone)
            assert res["validation"].passed, f"{sid}/{tone} failed: {res['validation'].warnings}"
