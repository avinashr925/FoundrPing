"""Pydantic schemas for request/response validation."""

from datetime import date
from typing import Annotated, Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, StringConstraints, field_validator


def _require_non_blank(v: str) -> str:
    cleaned = v.strip()
    if not cleaned:
        raise ValueError("Value cannot be blank.")
    return cleaned


ShortTag = Annotated[str, StringConstraints(max_length=120)]
ExpItem = Annotated[str, StringConstraints(max_length=300)]


class ProjectItem(BaseModel):
    name: str = Field(..., max_length=120)
    description: str = Field(default="", max_length=600)
    tech_stack: List[ShortTag] = Field(default_factory=list, max_length=25)


class UserProfilePayload(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    college: Optional[str] = Field(default=None, max_length=200)
    degree: Optional[str] = Field(default=None, max_length=150)
    grad_year: Optional[int] = Field(default=None, ge=1990, le=2035)
    skills: List[ShortTag] = Field(default_factory=list, max_length=80)
    interests: List[ShortTag] = Field(default_factory=list, max_length=20)
    target_roles: List[ShortTag] = Field(default_factory=list, max_length=15)
    projects: List[ProjectItem] = Field(default_factory=list, max_length=10)
    past_experience: List[ExpItem] = Field(default_factory=list, max_length=15)
    preferred_cities: List[ShortTag] = Field(default_factory=list, max_length=15)
    raw_summary: Optional[str] = Field(default=None, max_length=2000)
    persist_opt_in: bool = False

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        return _require_non_blank(v)


class ParsedCVResponse(BaseModel):
    extracted: UserProfilePayload
    extraction_notes: List[str] = Field(default_factory=list)
    filename: Optional[str] = None


class StartupOut(BaseModel):
    id: str
    name: str
    website: str
    one_liner: str
    sector: str
    stack_tags: List[str]
    city: str
    founded_year: Optional[int]
    stage: str
    hiring_url: Optional[str]
    target_roles: List[str]
    fit_rationale: str
    quality_signals: Dict[str, Any]
    source_urls: List[str]
    last_verified_at: Optional[str]
    verified: bool


class EmailCandidateOut(BaseModel):
    email: str
    pattern: str
    confidence: str
    reason: str = ""


class FounderOut(BaseModel):
    id: str
    startup_id: str
    name: str
    role: str
    bio_facts: List[str]
    education: List[str]
    past_companies: List[str]
    public_profile_url: Optional[str]
    email_status: str
    email_candidates: List[EmailCandidateOut]
    source_urls: List[str]
    verified: bool
    startup: StartupOut


class ScoreBreakdown(BaseModel):
    semantic_similarity: float
    skill_overlap: float
    warm_path_overlap: float
    role_fit: float
    startup_quality: float
    total_score: float
    scorer_backend: str


class MatchedFounderOut(BaseModel):
    founder: FounderOut
    score_breakdown: ScoreBreakdown
    why_this_person: List[str]
    warm_path_hints: List[str]
    common_ground: List[str]


class GenerateEmailsRequest(BaseModel):
    founder_ids: List[Annotated[str, StringConstraints(min_length=1, max_length=64)]] = Field(..., min_length=1, max_length=20)
    tone: Literal["friendly", "formal", "concise"] = "friendly"
    use_ollama: bool = False


class EmailUpdateRequest(BaseModel):
    subject: str = Field(..., min_length=1, max_length=300)
    body: str = Field(..., min_length=10, max_length=5000)
    status: Optional[Literal["Drafted", "Test-sent", "Marked as sent"]] = None

    @field_validator("subject", "body")
    @classmethod
    def check_non_blank(cls, v: str) -> str:
        return _require_non_blank(v)


class GeneratedEmailOut(BaseModel):
    id: str
    founder_id: str
    founder_name: str
    startup_name: str
    subject: str
    body: str
    tone: str
    facts_used: List[str]
    validation_passed: bool
    validation_warnings: List[str]
    word_count: int
    generator_mode: str
    status: str
    best_email_candidate: Optional[EmailCandidateOut] = None


def _validate_iso_date_str(v: Optional[str]) -> Optional[str]:
    if v is None:
        return None
    cleaned = v.strip()
    if not cleaned:
        return None
    date.fromisoformat(cleaned)
    return cleaned


class OutreachCreateRequest(BaseModel):
    founder_id: str = Field(..., min_length=1, max_length=64)
    email_subject: Optional[str] = Field(default=None, max_length=300)
    email_body: Optional[str] = Field(default=None, max_length=5000)
    status: Literal["Drafted", "Sent", "Replied", "Follow-up due", "Closed"] = "Drafted"
    notes: str = Field(default="", max_length=2000)
    last_contacted_date: Optional[str] = None
    next_followup_date: Optional[str] = None
    match_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)

    @field_validator("founder_id")
    @classmethod
    def check_founder_id(cls, v: str) -> str:
        return _require_non_blank(v)

    @field_validator("last_contacted_date", "next_followup_date")
    @classmethod
    def check_dates(cls, v: Optional[str]) -> Optional[str]:
        return _validate_iso_date_str(v)


class OutreachUpdateRequest(BaseModel):
    status: Optional[Literal["Drafted", "Sent", "Replied", "Follow-up due", "Closed"]] = None
    notes: Optional[str] = Field(default=None, max_length=2000)
    last_contacted_date: Optional[str] = None
    next_followup_date: Optional[str] = None
    email_subject: Optional[str] = Field(default=None, max_length=300)
    email_body: Optional[str] = Field(default=None, max_length=5000)

    @field_validator("last_contacted_date", "next_followup_date")
    @classmethod
    def check_dates(cls, v: Optional[str]) -> Optional[str]:
        return _validate_iso_date_str(v)


class OutreachItemOut(BaseModel):
    id: str
    founder_id: str
    founder_name: str
    startup_name: str
    email_subject: Optional[str]
    email_body: Optional[str]
    status: str
    notes: str
    last_contacted_date: Optional[str]
    next_followup_date: Optional[str]
    match_score: Optional[float]
    followup_suggested: bool = False
    suggested_followup_template: Optional[str] = None
