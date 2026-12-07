"""Explainable founder matching and ranking engine.

Combines semantic similarity (sentence-transformers all-MiniLM-L6-v2 when
available, automatic scikit-learn TF-IDF cosine fallback otherwise) with
transparent rule-based overlap features using weights loaded from
backend/config/matching_weights.yaml.
"""

from pathlib import Path
from typing import Any

import numpy as np
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.models import Founder, Startup
from backend.schemas import (
    EmailCandidateOut,
    FounderOut,
    MatchedFounderOut,
    ScoreBreakdown,
    StartupOut,
    UserProfilePayload,
)

WEIGHTS_PATH = Path(__file__).resolve().parent.parent / "config" / "matching_weights.yaml"

_EMBEDDING_MODEL: Any = None
_EMBEDDING_TRIED = False


def load_weights() -> dict[str, Any]:
    return yaml.safe_load(WEIGHTS_PATH.read_text(encoding="utf-8"))


def _get_embedding_model():
    """Lazily attempts to load all-MiniLM-L6-v2; returns None on failure."""
    global _EMBEDDING_MODEL, _EMBEDDING_TRIED
    if _EMBEDDING_TRIED:
        return _EMBEDDING_MODEL
    _EMBEDDING_TRIED = True
    try:
        from sentence_transformers import SentenceTransformer

        _EMBEDDING_MODEL = SentenceTransformer("all-MiniLM-L6-v2")
    except Exception:
        _EMBEDDING_MODEL = None
    return _EMBEDDING_MODEL


def _profile_to_text(profile: UserProfilePayload) -> str:
    proj_text = " ".join(f"{p.name} {p.description} {' '.join(p.tech_stack)}" for p in profile.projects)
    return " ".join([
        profile.college or "",
        profile.degree or "",
        " ".join(profile.skills),
        " ".join(profile.interests),
        " ".join(profile.target_roles),
        " ".join(profile.past_experience),
        " ".join(profile.preferred_cities),
        proj_text,
        profile.raw_summary or "",
    ]).strip()


def _founder_to_text(founder: Founder, startup: Startup) -> str:
    return " ".join([
        founder.name,
        founder.role,
        " ".join(founder.bio_facts or []),
        " ".join(founder.education or []),
        " ".join(founder.past_companies or []),
        startup.name,
        startup.one_liner,
        startup.sector,
        startup.city,
        startup.stage,
        " ".join(startup.stack_tags or []),
        " ".join(startup.target_roles or []),
        startup.fit_rationale,
    ]).strip()


def compute_semantic_scores(profile_text: str, founder_texts: list[str]) -> tuple[list[float], str]:
    """Computes cosine similarity using MiniLM embeddings or TF-IDF fallback."""
    if not founder_texts:
        return [], "tfidf-fallback"
    if not profile_text.strip():
        return [0.0] * len(founder_texts), "tfidf-fallback"

    model = _get_embedding_model()
    if model is not None:
        try:
            vectors = model.encode([profile_text] + founder_texts, normalize_embeddings=True)
            p_vec = vectors[0:1]
            f_vecs = vectors[1:]
            sims = np.dot(f_vecs, p_vec.T).flatten().tolist()
            return [max(0.0, min(1.0, float(s))) for s in sims], "minilm-l6-v2"
        except Exception:
            pass

    try:
        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", min_df=1)
        matrix = vec.fit_transform([profile_text] + founder_texts)
        sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten().tolist()
        # TF-IDF cosine values on short texts tend to cluster in 0.0-0.45; rescale gently
        scaled = [max(0.0, min(1.0, float(s) * 2.2)) for s in sims]
        return scaled, "tfidf-fallback"
    except ValueError:
        return [0.0] * len(founder_texts), "tfidf-fallback"


def _normalize_token(val: str) -> str:
    return val.strip().lower()


def _role_similarity(user_roles: list[str], startup_roles: list[str]) -> tuple[float, list[str]]:
    if not user_roles or not startup_roles:
        return 0.25, []
    u_tokens = {tok for r in user_roles for tok in r.lower().split() if tok not in {"engineer", "intern", "developer", "the", "and"}}
    s_tokens = {tok for r in startup_roles for tok in r.lower().split() if tok not in {"engineer", "intern", "developer", "the", "and"}}
    overlap = u_tokens & s_tokens
    if overlap:
        matched_roles = [r for r in startup_roles if any(t in r.lower() for t in overlap)]
        return min(1.0, 0.55 + 0.15 * len(overlap)), matched_roles[:2]
    # Intern/SWE general fit fallback
    if any("intern" in r.lower() or "swe" in r.lower() or "software" in r.lower() for r in startup_roles):
        return 0.45, startup_roles[:1]
    return 0.15, []


def to_startup_out(s: Startup) -> StartupOut:
    return StartupOut(
        id=s.id,
        name=s.name,
        website=s.website,
        one_liner=s.one_liner,
        sector=s.sector,
        stack_tags=list(s.stack_tags or []),
        city=s.city,
        founded_year=s.founded_year,
        stage=s.stage,
        hiring_url=s.hiring_url,
        target_roles=list(s.target_roles or []),
        fit_rationale=s.fit_rationale,
        quality_signals=dict(s.quality_signals or {}),
        source_urls=list(s.source_urls or []),
        last_verified_at=s.last_verified_at,
        verified=bool(s.verified),
    )


def to_founder_out(f: Founder, startup_out: StartupOut | None = None) -> FounderOut:
    s_out = startup_out or to_startup_out(f.startup)
    candidates = [EmailCandidateOut(**c) for c in (f.email_candidates or [])]
    return FounderOut(
        id=f.id,
        startup_id=f.startup_id,
        name=f.name,
        role=f.role,
        bio_facts=list(f.bio_facts or []),
        education=list(f.education or []),
        past_companies=list(f.past_companies or []),
        public_profile_url=f.public_profile_url,
        email_status=f.email_status,
        email_candidates=candidates,
        source_urls=list(f.source_urls or []),
        verified=bool(f.verified),
        startup=s_out,
    )


def rank_founders(
    profile: UserProfilePayload,
    founders: list[Founder],
    include_unverified: bool = False,
) -> list[MatchedFounderOut]:
    """Ranks founders for a confirmed student profile with explainable reasons."""
    cfg = load_weights()
    w = cfg["weights"]
    wp_w = cfg["warm_path_bonuses"]
    q_w = cfg["quality_bonuses"]

    pool = [f for f in founders if include_unverified or (f.verified and f.startup.verified)]
    if not pool:
        return []

    profile_text = _profile_to_text(profile)
    founder_texts = [_founder_to_text(f, f.startup) for f in pool]
    sem_scores, backend_name = compute_semantic_scores(profile_text, founder_texts)

    user_skills = {_normalize_token(s): s for s in profile.skills}
    for proj in profile.projects:
        for t in proj.tech_stack:
            user_skills.setdefault(_normalize_token(t), t)

    user_interests = {_normalize_token(i) for i in profile.interests}
    user_cities = {_normalize_token(c) for c in profile.preferred_cities}
    user_college = _normalize_token(profile.college or "")

    results: list[MatchedFounderOut] = []
    for f, sem in zip(pool, sem_scores):
        s = f.startup
        stack_map = {_normalize_token(t): t for t in (s.stack_tags or [])}
        shared_skills = [stack_map[k] for k in stack_map if k in user_skills]
        skill_score = min(1.0, len(shared_skills) / max(1, min(4, len(stack_map) or 3)))

        # Warm path signals
        shared_college = False
        matched_college = ""
        if user_college:
            for edu in (f.education or []):
                edu_l = _normalize_token(edu)
                if user_college in edu_l or edu_l in user_college:
                    shared_college = True
                    matched_college = edu
                    break

        shared_city = _normalize_token(s.city) in user_cities or _normalize_token(s.city) == "remote"
        sector_match = _normalize_token(s.sector) in user_interests or any(
            ui in _normalize_token(s.sector) or _normalize_token(s.sector) in ui for ui in user_interests
        )

        warm_score = (
            (wp_w["shared_college"] if shared_college else 0.0)
            + (wp_w["shared_city"] if shared_city else 0.0)
            + (wp_w["interest_sector_match"] if sector_match else 0.0)
        )
        warm_score = min(1.0, warm_score)

        role_score, matched_roles = _role_similarity(profile.target_roles, list(s.target_roles or []))

        qs = s.quality_signals or {}
        quality_score = (
            (q_w["verified"] if (f.verified and s.verified) else 0.0)
            + (q_w["engineering_led"] if qs.get("engineering_led") else 0.0)
            + (q_w["has_hiring_url"] if s.hiring_url else 0.0)
            + (q_w["has_traction_signal"] if qs.get("traction_signal") else 0.0)
        )
        quality_score = min(1.0, quality_score)

        total = (
            w["semantic_similarity"] * sem
            + w["skill_overlap"] * skill_score
            + w["warm_path_overlap"] * warm_score
            + w["role_fit"] * role_score
            + w["startup_quality"] * quality_score
        )

        why: list[str] = []
        warm_hints: list[str] = []
        common_ground: list[str] = []

        if shared_skills:
            why.append(f"Shared stack: {', '.join(shared_skills[:4])}")
            common_ground.append(f"tech stack ({', '.join(shared_skills[:3])})")
        if shared_college:
            why.append(f"Alma mater match: {matched_college}")
            warm_hints.append(f"Shared college connection: {matched_college}")
            common_ground.append(f"alma mater ({matched_college})")
        if sector_match:
            why.append(f"Matches your {s.sector} interest")
            common_ground.append(f"{s.sector} sector focus")
        if shared_city:
            why.append(f"Located in your target hub ({s.city})")
            warm_hints.append(f"Based in {s.city}")
            common_ground.append(f"{s.city} location")
        if matched_roles:
            why.append(f"Hiring fit: {', '.join(matched_roles)}")
        if "open-source" in s.one_liner.lower() or "open-source" in " ".join(s.stack_tags or []).lower():
            warm_hints.append("Open-source repo — consider opening a small PR before emailing")
        if not why:
            why.append(f"Strong semantic & problem-space alignment with {s.name}")

        breakdown = ScoreBreakdown(
            semantic_similarity=round(sem * 100, 1),
            skill_overlap=round(skill_score * 100, 1),
            warm_path_overlap=round(warm_score * 100, 1),
            role_fit=round(role_score * 100, 1),
            startup_quality=round(quality_score * 100, 1),
            total_score=round(total * 100, 1),
            scorer_backend=backend_name,
        )

        results.append(
            MatchedFounderOut(
                founder=to_founder_out(f),
                score_breakdown=breakdown,
                why_this_person=why[:4],
                warm_path_hints=warm_hints,
                common_ground=common_ground,
            )
        )

    results.sort(key=lambda item: (-item.score_breakdown.total_score, item.founder.id))
    return results
