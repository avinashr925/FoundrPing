"""SQLAlchemy ORM models for startups, founders, session profiles, emails, and outreach tracking."""

from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from backend.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Startup(Base):
    __tablename__ = "startups"

    id = Column(String(64), primary_key=True)
    name = Column(String(200), nullable=False, index=True)
    website = Column(String(500), nullable=False)
    one_liner = Column(Text, nullable=False)
    sector = Column(String(120), nullable=False, index=True)
    stack_tags = Column(JSON, nullable=False, default=list)
    city = Column(String(120), nullable=False, index=True)
    founded_year = Column(Integer, nullable=True)
    stage = Column(String(80), nullable=False, index=True)
    hiring_url = Column(String(500), nullable=True)
    target_roles = Column(JSON, nullable=False, default=list)
    fit_rationale = Column(Text, nullable=False)
    quality_signals = Column(JSON, nullable=False, default=dict)
    source_urls = Column(JSON, nullable=False, default=list)
    last_verified_at = Column(String(32), nullable=True)
    verified = Column(Boolean, nullable=False, default=False, index=True)

    founders = relationship("Founder", back_populates="startup", cascade="all, delete-orphan")


class Founder(Base):
    __tablename__ = "founders"

    id = Column(String(64), primary_key=True)
    startup_id = Column(String(64), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    role = Column(String(150), nullable=False)
    bio_facts = Column(JSON, nullable=False, default=list)
    education = Column(JSON, nullable=False, default=list)
    past_companies = Column(JSON, nullable=False, default=list)
    public_profile_url = Column(String(500), nullable=True)
    email_status = Column(String(50), nullable=False, default="unverified")
    email_candidates = Column(JSON, nullable=False, default=list)
    source_urls = Column(JSON, nullable=False, default=list)
    verified = Column(Boolean, nullable=False, default=False, index=True)

    startup = relationship("Startup", back_populates="founders")


class UserProfile(Base):
    __tablename__ = "user_profiles"

    session_id = Column(String(64), primary_key=True)
    name = Column(String(200), nullable=False)
    college = Column(String(200), nullable=True)
    degree = Column(String(150), nullable=True)
    grad_year = Column(Integer, nullable=True)
    skills = Column(JSON, nullable=False, default=list)
    interests = Column(JSON, nullable=False, default=list)
    target_roles = Column(JSON, nullable=False, default=list)
    projects = Column(JSON, nullable=False, default=list)
    past_experience = Column(JSON, nullable=False, default=list)
    preferred_cities = Column(JSON, nullable=False, default=list)
    raw_summary = Column(Text, nullable=True)
    persist_opt_in = Column(Boolean, nullable=False, default=False)
    confirmed = Column(Boolean, nullable=False, default=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class GeneratedEmail(Base):
    __tablename__ = "generated_emails"
    __table_args__ = (
        Index("ix_generated_emails_session_founder", "session_id", "founder_id"),
    )

    id = Column(String(64), primary_key=True)
    session_id = Column(String(64), nullable=False, index=True)
    founder_id = Column(String(64), ForeignKey("founders.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(300), nullable=False)
    body = Column(Text, nullable=False)
    tone = Column(String(40), nullable=False, default="friendly")
    facts_used = Column(JSON, nullable=False, default=list)
    validation_passed = Column(Boolean, nullable=False, default=True)
    validation_warnings = Column(JSON, nullable=False, default=list)
    word_count = Column(Integer, nullable=False, default=0)
    generator_mode = Column(String(40), nullable=False, default="template")
    status = Column(String(40), nullable=False, default="Drafted")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class OutreachItem(Base):
    __tablename__ = "outreach_items"
    __table_args__ = (
        Index("ix_outreach_items_session_founder", "session_id", "founder_id"),
    )

    id = Column(String(64), primary_key=True)
    session_id = Column(String(64), nullable=False, index=True)
    founder_id = Column(String(64), ForeignKey("founders.id", ondelete="CASCADE"), nullable=False, index=True)
    founder_name = Column(String(200), nullable=False)
    startup_name = Column(String(200), nullable=False)
    email_subject = Column(String(300), nullable=True)
    email_body = Column(Text, nullable=True)
    status = Column(String(40), nullable=False, default="Drafted")
    notes = Column(Text, nullable=True, default="")
    last_contacted_date = Column(String(32), nullable=True)
    next_followup_date = Column(String(32), nullable=True)
    match_score = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
