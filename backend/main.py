"""FoundrPing FastAPI backend + static frontend server."""

import csv
import io
import os
import re
import uuid
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session, joinedload

from backend.config import (
    ALLOWED_CV_EXTENSIONS,
    MAX_CV_UPLOAD_BYTES,
    OLLAMA_URL,
)
from backend.database import Base, SessionLocal, engine, get_db
from backend.models import Founder, GeneratedEmail, OutreachItem, Startup, UserProfile
from backend.schemas import (
    EmailCandidateOut,
    EmailUpdateRequest,
    GeneratedEmailOut,
    GenerateEmailsRequest,
    OutreachCreateRequest,
    OutreachItemOut,
    OutreachUpdateRequest,
    ParsedCVResponse,
    ProjectItem,
    ScoreBreakdown,
    UserProfilePayload,
)
from backend.services.cv_parser import (
    extract_text_from_bytes,
    get_sample_profile,
    parse_cv_text,
)
from backend.services.email_generator import generate_grounded_email
from backend.services.email_validator import validate_email
from backend.services.mailer import send_test_email_to_self, smtp_is_configured
from backend.services.matcher import rank_founders, to_founder_out
from data_pipeline.load_db import load_database
from email_finder.finder import is_safe_public_url, verify_founder_emails

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Startup).count() == 0:
            load_database()
    finally:
        db.close()
    yield


app = FastAPI(
    title="FoundrPing API",
    description="Zero-budget, grounded founder cold-outreach platform for SWE students in India.",
    version="1.0.0",
    lifespan=lifespan,
)

_DEFAULT_CORS = ",".join([
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:7860",
    "http://127.0.0.1:7860",
    "https://foundrping.onrender.com",
])
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", _DEFAULT_CORS).split(",")
    if o.strip() and o.strip() != "*"
]
if not CORS_ORIGINS:
    CORS_ORIGINS = [o.strip() for o in _DEFAULT_CORS.split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Session-Id"],
)

_MAX_JSON_BODY_BYTES = 1 * 1024 * 1024  # 1 MB max for non-multipart JSON requests
_MAX_MULTIPART_BODY_BYTES = MAX_CV_UPLOAD_BYTES + 256 * 1024  # 5 MB CV + multipart framing overhead
_UPLOAD_CHUNK_BYTES = 64 * 1024
_PDF_HEADER_RE = re.compile(rb"^\s*%PDF-[12]\.\d")


def _apply_security_headers(request: Request, response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    elif not request.url.path.startswith(("/docs", "/redoc", "/openapi.json")):
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; font-src 'self' data:; connect-src 'self'; object-src 'none'; "
            "base-uri 'self'; form-action 'self'; frame-ancestors 'self' https://huggingface.co https://*.hf.space",
        )
    return response


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    if request.method in ("POST", "PUT", "PATCH"):
        cl_raw = request.headers.get("content-length")
        if cl_raw and cl_raw.isdigit():
            cl = int(cl_raw)
            if request.url.path == "/api/profile/parse":
                if cl > _MAX_MULTIPART_BODY_BYTES:
                    return _apply_security_headers(
                        request,
                        JSONResponse({"detail": "CV file exceeds 5 MB limit."}, status_code=400),
                    )
            elif cl > _MAX_JSON_BODY_BYTES:
                return _apply_security_headers(
                    request,
                    JSONResponse({"detail": "Request payload too large."}, status_code=413),
                )

    response = await call_next(request)
    return _apply_security_headers(request, response)


_SESSION_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{6,64}$")


def _validate_session_header(x_session_id: Optional[str]) -> Optional[str]:
    if x_session_id is None or not x_session_id.strip():
        return None
    candidate = x_session_id.strip()
    if not _SESSION_ID_RE.fullmatch(candidate) or ".." in candidate:
        raise HTTPException(status_code=400, detail="Invalid X-Session-Id header format.")
    return candidate


def _get_session_id(x_session_id: Optional[str] = Header(default=None)) -> str:
    validated = _validate_session_header(x_session_id)
    if validated is None:
        raise HTTPException(status_code=400, detail="Missing required X-Session-Id header.")
    return validated


def _get_optional_session_id(x_session_id: Optional[str] = Header(default=None)) -> Optional[str]:
    return _validate_session_header(x_session_id)


def _csv_safe(val: object) -> str:
    """Neutralizes spreadsheet formula injection in exported CSV cells."""
    s = "" if val is None else str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{s}"
    return s


def _db_profile_to_payload(row: UserProfile) -> UserProfilePayload:
    projects = [ProjectItem(**p) for p in (row.projects or [])]
    return UserProfilePayload(
        name=row.name,
        college=row.college,
        degree=row.degree,
        grad_year=row.grad_year,
        skills=list(row.skills or []),
        interests=list(row.interests or []),
        target_roles=list(row.target_roles or []),
        projects=projects,
        past_experience=list(row.past_experience or []),
        preferred_cities=list(row.preferred_cities or []),
        raw_summary=row.raw_summary,
        persist_opt_in=bool(row.persist_opt_in),
    )


def _get_confirmed_profile(db: Session, session_id: str) -> UserProfilePayload | None:
    row = db.get(UserProfile, session_id)
    if not row or not row.confirmed:
        return None
    return _db_profile_to_payload(row)


def _best_candidate(founder: Founder) -> EmailCandidateOut | None:
    cands = founder.email_candidates or []
    if not cands:
        return None
    return EmailCandidateOut(**cands[0])


def _followup_template(founder_name: str, startup_name: str, subject: str | None) -> str:
    first = founder_name.strip().split()[0] if founder_name.strip() else "there"
    subj_ref = f" regarding '{subject}'" if subject else ""
    return (
        f"Hi {first},\n\n"
        f"Just floating my note{subj_ref} back to the top of your inbox in case it got buried. "
        f"I'd still love 10-15 minutes to learn how your engineering team at {startup_name} is approaching current priorities.\n\n"
        f"Either way, wishing you and the team a great week!"
    )


def _to_outreach_out(item: OutreachItem) -> OutreachItemOut:
    today_str = date.today().isoformat()
    followup_suggested = False
    if item.status == "Sent":
        if item.next_followup_date and item.next_followup_date <= today_str:
            followup_suggested = True
        elif item.last_contacted_date:
            try:
                contacted = date.fromisoformat(item.last_contacted_date)
                if (date.today() - contacted).days >= 5:
                    followup_suggested = True
            except ValueError:
                pass
    elif item.status == "Follow-up due":
        followup_suggested = True

    return OutreachItemOut(
        id=item.id,
        founder_id=item.founder_id,
        founder_name=item.founder_name,
        startup_name=item.startup_name,
        email_subject=item.email_subject,
        email_body=item.email_body,
        status=item.status,
        notes=item.notes or "",
        last_contacted_date=item.last_contacted_date,
        next_followup_date=item.next_followup_date,
        match_score=item.match_score,
        followup_suggested=followup_suggested,
        suggested_followup_template=_followup_template(item.founder_name, item.startup_name, item.email_subject)
        if followup_suggested
        else None,
    )


class TextParseRequest(BaseModel):
    raw_text: str = Field(..., min_length=1, max_length=100_000)

    @field_validator("raw_text")
    @classmethod
    def check_raw_text(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("raw_text cannot be empty.")
        return v


class RegenerateRequest(BaseModel):
    tone: str = Field(default="friendly", pattern="^(friendly|formal|concise)$")
    use_ollama: bool = False


class EmailFinderRequest(BaseModel):
    founder_id: Optional[str] = Field(default=None, min_length=1, max_length=64)
    founder_name: str = Field(..., min_length=1, max_length=200)
    website: str = Field(..., min_length=1, max_length=500)
    check_public_page: bool = True

    @field_validator("founder_name", "website")
    @classmethod
    def check_non_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Value cannot be blank.")
        return cleaned


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    total_startups = db.query(Startup).count()
    verified_startups = db.query(Startup).filter(Startup.verified.is_(True)).count()
    total_founders = db.query(Founder).count()
    verified_founders = db.query(Founder).filter(Founder.verified.is_(True)).count()
    return {
        "status": "ok",
        "startups_total": total_startups,
        "startups_verified": verified_startups,
        "founders_total": total_founders,
        "founders_verified": verified_founders,
        "smtp_test_send_enabled": smtp_is_configured(),
        "real_founder_send_enabled": False,
        "ollama_enabled": bool(OLLAMA_URL),
        "storage_note": "SQLite DB is seeded on startup; session profiles and outreach tracking are keyed by browser session ID (ephemeral on free container restarts).",
    }


@app.get("/api/profile/sample", response_model=UserProfilePayload)
def sample_profile():
    return get_sample_profile()


@app.post("/api/profile/parse", response_model=ParsedCVResponse)
async def parse_cv(
    file: Optional[UploadFile] = File(default=None),
    raw_text: Optional[str] = Query(default=None, max_length=100_000),
):
    if file is not None:
        ext = Path(file.filename or "").suffix.lower()
        if ext not in ALLOWED_CV_EXTENSIONS:
            await file.close()
            raise HTTPException(status_code=400, detail="Only .pdf and .docx CV files are supported.")

        chunks: list[bytes] = []
        total_read = 0
        try:
            while True:
                chunk = await file.read(_UPLOAD_CHUNK_BYTES)
                if not chunk:
                    break
                total_read += len(chunk)
                if total_read > MAX_CV_UPLOAD_BYTES:
                    raise HTTPException(status_code=400, detail="CV file exceeds 5 MB limit.")
                chunks.append(chunk)
            content = b"".join(chunks)
        finally:
            chunks.clear()
            await file.close()

        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        # Validate actual file magic bytes, not just filename extension
        if ext == ".pdf" and not _PDF_HEADER_RE.match(content[:32]):
            raise HTTPException(status_code=400, detail="Invalid PDF file header.")
        if ext == ".docx" and not content.startswith(b"PK\x03\x04"):
            raise HTTPException(status_code=400, detail="Invalid DOCX file header.")

        try:
            text = extract_text_from_bytes(content, file.filename or f"resume{ext}")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        except Exception:
            raise HTTPException(
                status_code=400,
                detail="Could not extract text from uploaded CV. Ensure it is a valid, unencrypted PDF or DOCX.",
            )
        extracted, notes = parse_cv_text(text)
        return ParsedCVResponse(extracted=extracted, extraction_notes=notes, filename=file.filename)

    if raw_text and raw_text.strip():
        extracted, notes = parse_cv_text(raw_text)
        return ParsedCVResponse(extracted=extracted, extraction_notes=notes, filename=None)

    raise HTTPException(status_code=400, detail="Upload a PDF/DOCX file or pass raw_text.")


@app.post("/api/profile/parse-text", response_model=ParsedCVResponse)
def parse_cv_raw_text(payload: TextParseRequest):
    if not payload.raw_text.strip():
        raise HTTPException(status_code=400, detail="raw_text cannot be empty.")
    extracted, notes = parse_cv_text(payload.raw_text)
    return ParsedCVResponse(extracted=extracted, extraction_notes=notes, filename=None)


@app.get("/api/profile", response_model=UserProfilePayload)
def get_profile(
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    profile = _get_confirmed_profile(db, session_id)
    if not profile:
        raise HTTPException(status_code=404, detail="No confirmed profile found for this session.")
    return profile


@app.post("/api/profile/confirm", response_model=UserProfilePayload)
def confirm_profile(
    payload: UserProfilePayload,
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    row = db.get(UserProfile, session_id)
    if row is None:
        row = UserProfile(session_id=session_id)
        db.add(row)
    row.name = payload.name.strip()
    row.college = payload.college.strip() if payload.college else None
    row.degree = payload.degree.strip() if payload.degree else None
    row.grad_year = payload.grad_year
    row.skills = [s.strip() for s in payload.skills if s.strip()]
    row.interests = [i.strip() for i in payload.interests if i.strip()]
    row.target_roles = [r.strip() for r in payload.target_roles if r.strip()]
    row.projects = [p.model_dump() for p in payload.projects if p.name.strip()]
    row.past_experience = [e.strip() for e in payload.past_experience if e.strip()]
    row.preferred_cities = [c.strip() for c in payload.preferred_cities if c.strip()]
    row.raw_summary = payload.raw_summary
    row.persist_opt_in = payload.persist_opt_in
    row.confirmed = True
    db.commit()
    db.refresh(row)
    return _db_profile_to_payload(row)


@app.delete("/api/profile")
def clear_session_data(
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    db.query(GeneratedEmail).filter(GeneratedEmail.session_id == session_id).delete()
    db.query(OutreachItem).filter(OutreachItem.session_id == session_id).delete()
    db.query(UserProfile).filter(UserProfile.session_id == session_id).delete()
    db.commit()
    return {"cleared": True}


@app.get("/api/filters")
def get_filters(db: Session = Depends(get_db)):
    startups = db.query(Startup).filter(Startup.verified.is_(True)).all()
    sectors = sorted({s.sector for s in startups})
    cities = sorted({s.city for s in startups})
    stages = ["Seed", "Series A", "Series B", "Series C"]
    stack_counts: dict[str, int] = {}
    for s in startups:
        for t in (s.stack_tags or []):
            stack_counts[t] = stack_counts.get(t, 0) + 1
    top_stacks = [k for k, _ in sorted(stack_counts.items(), key=lambda x: -x[1])[:25]]
    return {"sectors": sectors, "cities": cities, "stages": stages, "stacks": top_stacks}


@app.get("/api/founders")
def list_founders(
    sector: Optional[str] = Query(default=None, max_length=120),
    city: Optional[str] = Query(default=None, max_length=120),
    stage: Optional[str] = Query(default=None, max_length=80),
    stack: Optional[str] = Query(default=None, max_length=120),
    q: Optional[str] = Query(default=None, max_length=120),
    include_unverified: bool = False,
    sort: str = Query(default="match", pattern="^(match|name|stage)$"),
    limit: int = Query(default=100, ge=1, le=250),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    session_id: Optional[str] = Depends(_get_optional_session_id),
):
    founders = db.query(Founder).options(joinedload(Founder.startup)).all()
    profile = _get_confirmed_profile(db, session_id) if session_id else None

    if profile is not None:
        ranked = rank_founders(profile, founders, include_unverified=include_unverified)
    else:
        filtered_raw = [f for f in founders if include_unverified or (f.verified and f.startup.verified)]
        ranked = [
            {
                "founder": to_founder_out(f),
                "score_breakdown": ScoreBreakdown(
                    semantic_similarity=0.0,
                    skill_overlap=0.0,
                    warm_path_overlap=0.0,
                    role_fit=0.0,
                    startup_quality=80.0 if f.verified else 30.0,
                    total_score=0.0,
                    scorer_backend="unprofiled",
                ),
                "why_this_person": [f.startup.fit_rationale],
                "warm_path_hints": [],
                "common_ground": [],
            }
            for f in filtered_raw
        ]

    def _matches_filters(item) -> bool:
        f_obj = item.founder if hasattr(item, "founder") else item["founder"]
        s_obj = f_obj.startup
        if sector and s_obj.sector.lower() != sector.lower():
            return False
        if city and s_obj.city.lower() != city.lower():
            return False
        if stage and s_obj.stage.lower() != stage.lower():
            return False
        if stack and not any(stack.lower() == t.lower() for t in s_obj.stack_tags):
            return False
        if q:
            ql = q.lower().strip()
            hay = " ".join([
                f_obj.name,
                f_obj.role,
                s_obj.name,
                s_obj.one_liner,
                s_obj.sector,
                s_obj.city,
                " ".join(s_obj.stack_tags),
            ]).lower()
            if ql not in hay:
                return False
        return True

    filtered = [item for item in ranked if _matches_filters(item)]
    if sort == "name":
        filtered.sort(key=lambda it: (it.founder.name if hasattr(it, "founder") else it["founder"].name))
    elif sort == "stage":
        stage_order = {"Seed": 0, "Series A": 1, "Series B": 2, "Series C": 3}
        filtered.sort(
            key=lambda it: stage_order.get(
                (it.founder.startup.stage if hasattr(it, "founder") else it["founder"].startup.stage), 9
            )
        )

    total = len(filtered)
    page = filtered[offset : offset + limit]
    return {"total": total, "has_profile": profile is not None, "items": page}


@app.get("/api/founders/{founder_id}")
def get_founder_detail(
    founder_id: str,
    db: Session = Depends(get_db),
    session_id: Optional[str] = Depends(_get_optional_session_id),
):
    founder = db.query(Founder).options(joinedload(Founder.startup)).filter(Founder.id == founder_id).first()
    if not founder:
        raise HTTPException(status_code=404, detail="Founder not found.")

    profile = _get_confirmed_profile(db, session_id) if session_id else None
    if profile is not None:
        ranked = rank_founders(profile, [founder], include_unverified=True)
        if ranked:
            return ranked[0]

    return {
        "founder": to_founder_out(founder),
        "score_breakdown": ScoreBreakdown(
            semantic_similarity=0.0,
            skill_overlap=0.0,
            warm_path_overlap=0.0,
            role_fit=0.0,
            startup_quality=80.0 if founder.verified else 30.0,
            total_score=0.0,
            scorer_backend="unprofiled",
        ),
        "why_this_person": [founder.startup.fit_rationale],
        "warm_path_hints": [],
        "common_ground": [],
    }


def _to_email_out(row: GeneratedEmail, founder: Founder) -> GeneratedEmailOut:
    return GeneratedEmailOut(
        id=row.id,
        founder_id=row.founder_id,
        founder_name=founder.name,
        startup_name=founder.startup.name,
        subject=row.subject,
        body=row.body,
        tone=row.tone,
        facts_used=list(row.facts_used or []),
        validation_passed=bool(row.validation_passed),
        validation_warnings=list(row.validation_warnings or []),
        word_count=row.word_count,
        generator_mode=row.generator_mode,
        status=row.status,
        best_email_candidate=_best_candidate(founder),
    )


@app.post("/api/emails/generate", response_model=list[GeneratedEmailOut])
def generate_emails(
    payload: GenerateEmailsRequest,
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    profile = _get_confirmed_profile(db, session_id)
    if not profile:
        raise HTTPException(status_code=400, detail="Confirm your student profile before generating emails.")

    founders = (
        db.query(Founder)
        .options(joinedload(Founder.startup))
        .filter(Founder.id.in_(payload.founder_ids))
        .all()
    )
    by_id = {f.id: f for f in founders}

    results_pairs: list[tuple[GeneratedEmail, Founder]] = []
    for fid in payload.founder_ids:
        founder = by_id.get(fid)
        if not founder:
            continue
        gen = generate_grounded_email(
            profile,
            founder,
            founder.startup,
            tone=payload.tone,
            use_ollama=payload.use_ollama,
        )
        val = gen["validation"]

        existing = (
            db.query(GeneratedEmail)
            .filter(GeneratedEmail.session_id == session_id, GeneratedEmail.founder_id == fid)
            .first()
        )
        if existing is None:
            existing = GeneratedEmail(id=str(uuid.uuid4()), session_id=session_id, founder_id=fid)
            db.add(existing)

        existing.subject = gen["subject"]
        existing.body = gen["body"]
        existing.tone = payload.tone
        existing.facts_used = gen["facts_used"]
        existing.validation_passed = val.passed
        existing.validation_warnings = val.warnings
        existing.word_count = val.word_count
        existing.generator_mode = gen["generator_mode"]
        existing.status = "Drafted"
        results_pairs.append((existing, founder))

    if not results_pairs:
        raise HTTPException(status_code=404, detail="No matching founders found for provided founder_ids.")
    db.commit()
    results: list[GeneratedEmailOut] = []
    for existing, founder in results_pairs:
        db.refresh(existing)
        results.append(_to_email_out(existing, founder))
    return results


@app.get("/api/emails", response_model=list[GeneratedEmailOut])
def list_emails(
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    rows = db.query(GeneratedEmail).filter(GeneratedEmail.session_id == session_id).all()
    if not rows:
        return []
    fids = {r.founder_id for r in rows}
    founders = db.query(Founder).options(joinedload(Founder.startup)).filter(Founder.id.in_(fids)).all()
    by_id = {f.id: f for f in founders}
    out: list[GeneratedEmailOut] = []
    for r in rows:
        founder = by_id.get(r.founder_id)
        if founder:
            out.append(_to_email_out(r, founder))
    return out


@app.put("/api/emails/{email_id}", response_model=GeneratedEmailOut)
def update_email(
    email_id: str,
    payload: EmailUpdateRequest,
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    row = db.get(GeneratedEmail, email_id)
    if not row or row.session_id != session_id:
        raise HTTPException(status_code=404, detail="Generated email not found.")
    founder = db.query(Founder).options(joinedload(Founder.startup)).filter(Founder.id == row.founder_id).first()
    if not founder:
        raise HTTPException(status_code=404, detail="Founder not found.")

    profile = _get_confirmed_profile(db, session_id)
    if not profile:
        raise HTTPException(
            status_code=400,
            detail="Confirm your student profile before editing or validating emails.",
        )
    val = validate_email(
        payload.subject,
        payload.body,
        profile,
        founder,
        founder.startup,
        facts_used=list(row.facts_used or []),
    )
    row.subject = payload.subject.strip()
    row.body = payload.body.strip()
    row.validation_passed = val.passed
    row.validation_warnings = val.warnings
    row.word_count = val.word_count
    if payload.status:
        row.status = payload.status
    db.commit()
    db.refresh(row)
    return _to_email_out(row, founder)


@app.post("/api/emails/{email_id}/regenerate", response_model=GeneratedEmailOut)
def regenerate_email(
    email_id: str,
    payload: RegenerateRequest,
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    row = db.get(GeneratedEmail, email_id)
    if not row or row.session_id != session_id:
        raise HTTPException(status_code=404, detail="Generated email not found.")
    founder = db.query(Founder).options(joinedload(Founder.startup)).filter(Founder.id == row.founder_id).first()
    if not founder:
        raise HTTPException(status_code=404, detail="Founder not found.")
    profile = _get_confirmed_profile(db, session_id)
    if not profile:
        raise HTTPException(status_code=400, detail="Confirm your student profile before regenerating emails.")

    gen = generate_grounded_email(profile, founder, founder.startup, tone=payload.tone, use_ollama=payload.use_ollama)
    val = gen["validation"]
    row.subject = gen["subject"]
    row.body = gen["body"]
    row.tone = payload.tone
    row.facts_used = gen["facts_used"]
    row.validation_passed = val.passed
    row.validation_warnings = val.warnings
    row.word_count = val.word_count
    row.generator_mode = gen["generator_mode"]
    row.status = "Drafted"
    db.commit()
    db.refresh(row)
    return _to_email_out(row, founder)


@app.post("/api/emails/{email_id}/test-send")
def test_send_email(
    email_id: str,
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    row = db.get(GeneratedEmail, email_id)
    if not row or row.session_id != session_id:
        raise HTTPException(status_code=404, detail="Generated email not found.")
    founder = db.query(Founder).options(joinedload(Founder.startup)).filter(Founder.id == row.founder_id).first()
    if not founder:
        raise HTTPException(status_code=404, detail="Founder not found.")

    sent, message = send_test_email_to_self(row.subject, row.body, founder.name, founder.startup.name)
    if sent:
        row.status = "Test-sent"
        db.commit()
    return {
        "sent": sent,
        "configured": smtp_is_configured(),
        "real_founder_send_blocked": True,
        "message": message,
        "status": row.status,
    }


@app.get("/api/outreach", response_model=list[OutreachItemOut])
def list_outreach(
    status: Optional[str] = Query(default=None, pattern="^(Drafted|Sent|Replied|Follow-up due|Closed)$"),
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    query = db.query(OutreachItem).filter(OutreachItem.session_id == session_id)
    if status:
        query = query.filter(OutreachItem.status == status)
    rows = query.order_by(OutreachItem.updated_at.desc()).all()
    return [_to_outreach_out(r) for r in rows]


@app.post("/api/outreach", response_model=OutreachItemOut)
def create_or_upsert_outreach(
    payload: OutreachCreateRequest,
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    founder = db.query(Founder).options(joinedload(Founder.startup)).filter(Founder.id == payload.founder_id).first()
    if not founder:
        raise HTTPException(status_code=404, detail="Founder not found.")

    existing = (
        db.query(OutreachItem)
        .filter(OutreachItem.session_id == session_id, OutreachItem.founder_id == payload.founder_id)
        .first()
    )
    if existing is None:
        existing = OutreachItem(
            id=str(uuid.uuid4()),
            session_id=session_id,
            founder_id=founder.id,
            founder_name=founder.name,
            startup_name=founder.startup.name,
        )
        db.add(existing)

    existing.email_subject = payload.email_subject or existing.email_subject
    existing.email_body = payload.email_body or existing.email_body
    existing.status = payload.status
    existing.notes = payload.notes
    existing.match_score = payload.match_score if payload.match_score is not None else existing.match_score

    if payload.last_contacted_date:
        existing.last_contacted_date = payload.last_contacted_date
    elif payload.status == "Sent" and not existing.last_contacted_date:
        existing.last_contacted_date = date.today().isoformat()

    if payload.next_followup_date:
        existing.next_followup_date = payload.next_followup_date
    elif payload.status == "Sent" and not existing.next_followup_date:
        existing.next_followup_date = (date.today() + timedelta(days=6)).isoformat()

    db.commit()
    db.refresh(existing)
    return _to_outreach_out(existing)


@app.patch("/api/outreach/{item_id}", response_model=OutreachItemOut)
def update_outreach(
    item_id: str,
    payload: OutreachUpdateRequest,
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    item = db.get(OutreachItem, item_id)
    if not item or item.session_id != session_id:
        raise HTTPException(status_code=404, detail="Outreach item not found.")

    if payload.status is not None:
        item.status = payload.status
        if payload.status == "Sent" and not item.last_contacted_date:
            item.last_contacted_date = date.today().isoformat()
        if payload.status == "Sent" and not item.next_followup_date:
            item.next_followup_date = (date.today() + timedelta(days=6)).isoformat()
    if payload.notes is not None:
        item.notes = payload.notes
    if payload.last_contacted_date is not None:
        item.last_contacted_date = payload.last_contacted_date or None
    if payload.next_followup_date is not None:
        item.next_followup_date = payload.next_followup_date or None
    if payload.email_subject is not None:
        item.email_subject = payload.email_subject
    if payload.email_body is not None:
        item.email_body = payload.email_body

    db.commit()
    db.refresh(item)
    return _to_outreach_out(item)


@app.delete("/api/outreach/{item_id}")
def delete_outreach(
    item_id: str,
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    item = db.get(OutreachItem, item_id)
    if not item or item.session_id != session_id:
        raise HTTPException(status_code=404, detail="Outreach item not found.")
    db.delete(item)
    db.commit()
    return {"deleted": True}


@app.get("/api/outreach/export.csv")
def export_outreach_csv(
    db: Session = Depends(get_db),
    session_id: str = Depends(_get_session_id),
):
    rows = (
        db.query(OutreachItem)
        .filter(OutreachItem.session_id == session_id)
        .order_by(OutreachItem.updated_at.desc())
        .all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "founder_name", "startup_name", "status", "last_contacted_date",
        "next_followup_date", "match_score", "email_subject", "notes",
    ])
    for r in rows:
        writer.writerow([
            _csv_safe(r.founder_name),
            _csv_safe(r.startup_name),
            _csv_safe(r.status),
            _csv_safe(r.last_contacted_date or ""),
            _csv_safe(r.next_followup_date or ""),
            r.match_score if r.match_score is not None else "",
            _csv_safe(r.email_subject or ""),
            _csv_safe(r.notes or ""),
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="foundrping_outreach.csv"'},
    )


@app.post("/api/email-finder/check")
def check_founder_email_candidates(
    payload: EmailFinderRequest,
    db: Session = Depends(get_db),
):
    target_name = payload.founder_name
    target_website = payload.website
    founder = None
    if payload.founder_id:
        founder = db.query(Founder).options(joinedload(Founder.startup)).filter(Founder.id == payload.founder_id).first()
        if not founder:
            raise HTTPException(status_code=404, detail="Founder not found.")
        if founder.startup:
            target_name = founder.name
            target_website = founder.startup.website

    if not is_safe_public_url(target_website, resolve_dns=False):
        raise HTTPException(
            status_code=400,
            detail="Website must be a valid public http:// or https:// URL without private/loopback targets.",
        )

    check_pub = payload.check_public_page and is_safe_public_url(target_website, resolve_dns=True)
    report = verify_founder_emails(
        founder_name=target_name,
        website=target_website,
        enable_smtp_probe=False,
        check_public_page=check_pub,
    )
    if founder is not None:
        founder.email_status = report.best_confidence
        founder.email_candidates = [
            {
                "email": c.email,
                "pattern": c.pattern,
                "confidence": c.confidence,
                "reason": c.reason,
            }
            for c in report.candidates
        ]
        db.commit()
    return report.to_dict()


# Serve built React SPA when frontend/dist exists
if FRONTEND_DIST.exists():
    resolved_dist = FRONTEND_DIST.resolve()
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            return JSONResponse({"detail": "Not found"}, status_code=404)
        candidate = (resolved_dist / full_path).resolve()
        if full_path and candidate.is_relative_to(resolved_dist) and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(resolved_dist / "index.html")
