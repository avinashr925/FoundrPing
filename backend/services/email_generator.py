"""Grounded cold-email generator with deterministic template-and-facts default
and optional local Ollama enhancement (when OLLAMA_URL is configured).

Every generated email runs through email_validator.validate_email; if an LLM
draft fails grounding or quality rules, it is rejected and regenerated via
the guaranteed-grounded template engine.
"""

import json
import re
from typing import Any

import httpx

from backend.config import OLLAMA_MODEL, OLLAMA_URL
from backend.models import Founder, Startup
from backend.schemas import UserProfilePayload
from backend.services.email_validator import ValidationResult, validate_email


def _first_name(full_name: str) -> str:
    parts = full_name.strip().split()
    return parts[0] if parts else full_name


def _select_hook_and_facts(
    profile: UserProfilePayload,
    founder: Founder,
    startup: Startup,
) -> tuple[str, list[str], str]:
    """Selects a real shared hook, relevant user project, and traceable facts_used."""
    facts_used: list[str] = []
    first = _first_name(founder.name)
    startup_name = startup.name

    user_skills_lower = {s.lower(): s for s in profile.skills}
    for p in profile.projects:
        for t in p.tech_stack:
            user_skills_lower.setdefault(t.lower(), t)

    shared_stack = [tag for tag in (startup.stack_tags or []) if tag.lower() in user_skills_lower]

    # Check alma mater overlap
    matched_college = None
    if profile.college:
        u_col = profile.college.lower()
        for edu in (founder.education or []):
            if u_col in edu.lower() or edu.lower() in u_col:
                matched_college = edu
                break

    # Pick most relevant project based on stack or sector keywords
    best_proj = None
    best_proj_score = -1
    s_blob = f"{startup.one_liner} {startup.sector} {' '.join(startup.stack_tags or [])}".lower()
    for proj in profile.projects:
        score = sum(1 for t in proj.tech_stack if t.lower() in s_blob)
        if score > best_proj_score:
            best_proj_score = score
            best_proj = proj

    # Build grounded personal hook (never claiming product usage!)
    hook_parts: list[str] = []
    if matched_college:
        hook_parts.append(
            f"As a fellow {profile.college} student, I've been following {startup_name}'s work on {startup.one_liner.rstrip('.').lower()}."
        )
        facts_used.append(f"Shared college: {matched_college}")
        facts_used.append(f"Startup focus: {startup_name} ({startup.sector})")
    elif shared_stack:
        stack_str = ", ".join(shared_stack[:3])
        hook_parts.append(
            f"I've been following {startup_name}'s engineering work in {startup.sector}, especially given your {stack_str} stack."
        )
        facts_used.append(f"Shared stack: {stack_str}")
        facts_used.append(f"Startup sector: {startup.sector}")
    elif founder.past_companies:
        prev = founder.past_companies[0]
        hook_parts.append(
            f"Reading about your transition from {prev} to building {startup_name} ({startup.sector}) stood out to me."
        )
        facts_used.append(f"Founder background: {prev}")
        facts_used.append(f"Startup: {startup_name}")
    else:
        hook_parts.append(
            f"I've been following {startup_name}'s work in {startup.sector} out of {startup.city} ({startup.one_liner.rstrip('.')})."
        )
        facts_used.append(f"Startup: {startup_name} in {startup.city}")
        facts_used.append(f"Sector: {startup.sector}")

    # Build grounded builder line
    if best_proj is not None:
        proj_stack = f" using {', '.join(best_proj.tech_stack[:3])}" if best_proj.tech_stack else ""
        desc = best_proj.description.rstrip(".")
        if desc:
            builder_line = f"Recently I built {best_proj.name}{proj_stack}, where I {desc[0].lower() + desc[1:] if len(desc) > 1 else desc}."
        else:
            builder_line = f"Recently I built {best_proj.name}{proj_stack}."
        facts_used.append(f"Project: {best_proj.name}")
    elif profile.past_experience:
        exp = profile.past_experience[0].rstrip(".")
        builder_line = f"In my recent work ({exp}), I focused on shipping reliable production features."
        facts_used.append(f"Experience: {exp[:50]}")
    else:
        skills_str = ", ".join(profile.skills[:4]) or "backend and full-stack software"
        builder_line = f"I've been building hands-on engineering projects with {skills_str}."
        facts_used.append(f"Skills: {skills_str}")

    if profile.college and f"Shared college: {matched_college}" not in facts_used:
        facts_used.append(f"College: {profile.college}")

    # Dedup facts_used preserving order
    deduped = list(dict.fromkeys(facts_used))
    return hook_parts[0], deduped, builder_line


def _build_subject(profile: UserProfilePayload, founder: Founder, startup: Startup, tone: str) -> str:
    # Keep strictly < 8 words
    role = (profile.target_roles[0] if profile.target_roles else "SWE Intern").replace("Engineer Intern", "Intern").strip()
    if tone == "formal":
        cand = f"{role} inquiry — {startup.name}"
    elif tone == "concise":
        cand = f"{profile.name.split()[0]} <> {startup.name} ({role})"
    else:
        cand = f"{role} outreach: {startup.name}"
    words = cand.split()
    if len(words) >= 8:
        cand = " ".join(words[:7])
    return cand


def generate_template_email(
    profile: UserProfilePayload,
    founder: Founder,
    startup: Startup,
    tone: str = "friendly",
) -> dict[str, Any]:
    """Deterministic template-and-facts engine targeting 90-130 words."""
    first = _first_name(founder.name)
    hook, facts_used, builder_line = _select_hook_and_facts(profile, founder, startup)
    subject = _build_subject(profile, founder, startup, tone)

    edu_bits = []
    if profile.degree:
        edu_bits.append(profile.degree)
    if profile.college:
        edu_bits.append(f"at {profile.college}")
    if profile.grad_year:
        edu_bits.append(f"(Class of {profile.grad_year})")
    intro_edu = " ".join(edu_bits).strip()
    intro_role = profile.target_roles[0] if profile.target_roles else "Software Engineering Intern"

    if intro_edu:
        intro_line = f"I'm {profile.name}, a {intro_edu} student targeting {intro_role} roles."
    else:
        intro_line = f"I'm {profile.name}, a computer science student targeting {intro_role} roles."

    if tone == "formal":
        greeting = f"Dear {first},"
        ask_line = f"If {startup.name} is open to engineering interns or new-grad contributors, would you be open to a brief 15-minute chat next week?"
        closing = f"Thank you for your time and consideration.\n\nSincerely,\n{profile.name}"
    elif tone == "concise":
        greeting = f"Hi {first},"
        ask_line = f"Would you have 15 minutes for a quick chat on how I could contribute to {startup.name}'s engineering team?"
        closing = f"Best,\n{profile.name}"
    else:
        greeting = f"Hi {first},"
        ask_line = f"I'd love to learn where your engineering team needs extra hands—would you be open to a quick 15-minute chat this week?"
        closing = f"Thanks for reading,\n{profile.name}"

    extra_context = ""
    if startup.city and startup.city in (profile.preferred_cities or []):
        extra_context = f" I'm also looking to work with teams in {startup.city}."

    body = (
        f"{greeting}\n\n"
        f"{hook} {intro_line}{extra_context}\n\n"
        f"{builder_line}\n\n"
        f"{ask_line}\n\n"
        f"{closing}"
    )

    # Pad or trim gracefully to stay right around 90-130 words if slightly short
    wc = len(body.split())
    if wc < 90 and profile.skills:
        skill_sentence = f" My core toolkit includes {', '.join(profile.skills[:5])}."
        body = body.replace(f"{builder_line}", f"{builder_line}{skill_sentence}", 1)
        wc = len(body.split())
    if wc < 90 and startup.stage:
        stage_note = f" Working closely with founders at a {startup.stage} team is exactly the environment I'm looking for."
        body = body.replace(f"{intro_line}{extra_context}", f"{intro_line}{extra_context}{stage_note}", 1)

    validation = validate_email(subject, body, profile, founder, startup, facts_used=facts_used)
    return {
        "subject": subject,
        "body": body,
        "tone": tone,
        "facts_used": facts_used,
        "validation": validation,
        "generator_mode": "template",
    }


def _try_ollama_generation(
    profile: UserProfilePayload,
    founder: Founder,
    startup: Startup,
    tone: str,
) -> dict[str, Any] | None:
    """Optional Ollama drafting; returns None if disabled, unreachable, or fails grounding."""
    if not OLLAMA_URL:
        return None

    _, default_facts, _ = _select_hook_and_facts(profile, founder, startup)
    facts_payload = {
        "student": {
            "name": profile.name,
            "college": profile.college,
            "degree": profile.degree,
            "grad_year": profile.grad_year,
            "skills": profile.skills[:8],
            "target_roles": profile.target_roles[:2],
            "projects": [{"name": p.name, "description": p.description, "tech": p.tech_stack[:4]} for p in profile.projects[:2]],
        },
        "founder": {
            "name": founder.name,
            "role": founder.role,
            "education": founder.education,
            "past_companies": founder.past_companies,
            "bio_facts": founder.bio_facts,
        },
        "startup": {
            "name": startup.name,
            "one_liner": startup.one_liner,
            "sector": startup.sector,
            "city": startup.city,
            "stage": startup.stage,
            "stack_tags": startup.stack_tags,
        },
    }
    prompt = (
        "Write a cold email from the student to the startup founder using ONLY the JSON facts below.\n"
        "Rules: 90-130 words, subject under 8 words, tone=" + tone + ", maximum ONE ask (15-min chat), "
        "no flattery overload, never claim the student used the startup's product, no invented facts.\n"
        "Return valid JSON: {\"subject\": \"...\", \"body\": \"...\"}\n\n"
        f"FACTS:\n{json.dumps(facts_payload)}"
    )
    try:
        resp = httpx.post(
            f"{OLLAMA_URL.rstrip('/')}/api/generate",
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "format": "json"},
            timeout=15.0,
        )
        resp.raise_for_status()
        raw = resp.json().get("response", "{}")
        parsed = json.loads(raw)
        subject = str(parsed.get("subject", "")).strip()
        body = str(parsed.get("body", "")).strip()
        if not subject or not body:
            return None
        validation = validate_email(subject, body, profile, founder, startup, facts_used=default_facts)
        if not validation.passed:
            return None
        return {
            "subject": subject,
            "body": body,
            "tone": tone,
            "facts_used": default_facts,
            "validation": validation,
            "generator_mode": f"ollama:{OLLAMA_MODEL}",
        }
    except Exception:
        return None


def generate_grounded_email(
    profile: UserProfilePayload,
    founder: Founder,
    startup: Startup,
    tone: str = "friendly",
    use_ollama: bool = False,
) -> dict[str, Any]:
    """Generates a strictly grounded cold email; falls back to template if Ollama fails validation."""
    if use_ollama and OLLAMA_URL:
        ollama_res = _try_ollama_generation(profile, founder, startup, tone)
        if ollama_res is not None:
            return ollama_res

    return generate_template_email(profile, founder, startup, tone=tone)
