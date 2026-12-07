"""Strict grounding and quality validator for generated cold emails.

Checks both:
1. Factual grounding: claims/entities in subject & body trace back to
   fields in UserProfilePayload or Founder/Startup records.
2. Email quality rules: subject < 8 words, 90-130 word target, max 1 ask,
   no flattery overload, no fake familiarity, no spammy phrases, and no
   unverified claims of having used the startup's product.
"""

import re
from dataclasses import dataclass

from backend.models import Founder, Startup
from backend.schemas import UserProfilePayload

BANNED_PHRASES = [
    "revolutionary",
    "game-changer",
    "game changer",
    "disruptive",
    "visionary",
    "rockstar",
    "10x engineer",
    "ninja",
    "synergy",
    "hope this email finds you well",
    "hope you are doing well",
    "huge fan",
    "biggest fan",
    "longtime user",
    "i use your product",
    "i've been using your",
    "i have been using your",
    "tried your product",
    "love your product",
    "world-class",
    "guaranteed",
    "act now",
    "circle back",
]

ALLOWED_COMMON_CAPS = {
    "Hi", "Hello", "Dear", "Best", "Thanks", "Thank", "Regards", "Sincerely",
    "Warm", "Cheers", "I", "I'm", "I've", "I'd", "My", "We", "India", "Indian",
    "AI", "ML", "API", "APIs", "LLM", "LLMs", "UI", "UX", "SWE", "SDE", "CTO",
    "CEO", "COO", "CPO", "CBO", "B.Tech", "M.Tech", "CS", "CSE", "IT", "SDK", "RAG",
    "SQL", "SaaS", "FinTech", "Fintech", "DevTools", "HealthTech", "DeepTech",
    "Seed", "Series", "A", "B", "C", "YC", "Intern", "Internship", "Engineering",
    "Engineer", "Software", "Backend", "Frontend", "Full-Stack", "Systems",
    "Founder", "Co-Founder", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
    "Saturday", "Sunday", "Bengaluru", "Mumbai", "Hyderabad", "Pune", "Chennai",
    "Delhi", "NCR", "Remote", "OpenTelemetry", "Kubernetes", "GraphQL",
    "Class", "Computer", "Science", "Information", "Technology", "Degree",
}

SAFE_SENTENCE_STARTERS = {
    "Recently", "Working", "Building", "Reading", "As", "Could", "Would", "Can",
    "During", "Currently", "Before", "After", "Since", "If", "When", "While",
    "For", "In", "At", "On", "With", "Just", "Either", "Looking", "Additionally",
    "Beyond", "Having", "Please", "Here", "This", "That", "Thank", "Thanks",
    "Wishing", "Happy", "Excited", "Intern", "Outreach", "Subject", "Quick",
}


@dataclass
class ValidationResult:
    passed: bool
    warnings: list[str]
    word_count: int
    subject_word_count: int


def count_words(text: str) -> int:
    return len([w for w in re.split(r"\s+", text.strip()) if w])


def build_allowed_fact_tokens(
    profile: UserProfilePayload,
    founder: Founder,
    startup: Startup,
) -> set[str]:
    """Collects lowercase tokens & phrases from the verified user + founder/startup records."""
    chunks: list[str] = [
        profile.name,
        profile.college or "",
        profile.degree or "",
        str(profile.grad_year or ""),
        " ".join(profile.skills),
        " ".join(profile.interests),
        " ".join(profile.target_roles),
        " ".join(profile.past_experience),
        " ".join(profile.preferred_cities),
        profile.raw_summary or "",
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
    ]
    for proj in profile.projects:
        chunks.append(f"{proj.name} {proj.description} {' '.join(proj.tech_stack)}")

    blob = " ".join(chunks).lower()
    tokens = set(re.findall(r"[a-z0-9.+#_-]+", blob))
    # Also add first/last name parts and hyphen/dot stripped variants
    for t in list(tokens):
        for sub in re.split(r"[.\-_/]", t):
            if sub:
                tokens.add(sub)
    return tokens


def validate_email(
    subject: str,
    body: str,
    profile: UserProfilePayload,
    founder: Founder,
    startup: Startup,
    facts_used: list[str] | None = None,
) -> ValidationResult:
    """Validates an email against quality rules and factual grounding."""
    warnings: list[str] = []
    subj_words = count_words(subject)
    body_words = count_words(body)
    lower_all = f"{subject}\n{body}".lower()

    if subj_words == 0:
        warnings.append("Subject cannot be empty.")
    elif subj_words >= 8:
        warnings.append(f"Subject has {subj_words} words (must be under 8 words).")

    if body_words < 70:
        warnings.append(f"Body is too short ({body_words} words; aim for 90-130 words).")
    elif body_words > 145:
        warnings.append(f"Body is too long ({body_words} words; aim for 90-130 words).")

    for phrase in BANNED_PHRASES:
        if phrase in lower_all:
            warnings.append(f"Avoid spammy/flattery/ungrounded phrase: '{phrase}'.")

    # Single-ask check: max 1 question mark in body
    q_marks = body.count("?")
    if q_marks > 1:
        warnings.append(f"Contains {q_marks} questions — keep to at most one clear ask.")

    # Unverified product usage check
    user_context = f"{profile.raw_summary or ''} {' '.join(p.description for p in profile.projects)}".lower()
    startup_lower = startup.name.lower()
    usage_patterns = [
        rf"\bi(?:'ve| have)?\s+(?:used|tried|tested|been using)\s+{re.escape(startup_lower)}\b",
        r"\bi(?:'ve| have)?\s+(?:used|tried|tested|been using)\s+your\s+(?:product|app|platform|tool)\b",
    ]
    for pat in usage_patterns:
        if re.search(pat, lower_all) and startup_lower not in user_context:
            warnings.append("Claims product usage not stated in your profile.")
            break

    # Grounding check: capitalized words/entities in subject and body must trace to allowed facts
    allowed_tokens = build_allowed_fact_tokens(profile, founder, startup)

    def _scan_text_entities(text_block: str, check_sentence_starters: bool = True):
        for line in text_block.splitlines():
            words = line.strip().split()
            for idx, raw_w in enumerate(words):
                clean_w = raw_w.strip(".,!?:;()[]{}\"'")
                if clean_w.endswith(("'s", "’s")):
                    clean_w = clean_w[:-2].strip(".,!?:;()[]{}\"'")
                if not clean_w or len(clean_w) <= 1:
                    continue
                if not clean_w[0].isupper():
                    continue
                if clean_w in ALLOWED_COMMON_CAPS:
                    continue
                prev_ended_sentence = idx == 0 or words[idx - 1].endswith((".", "!", "?", ":"))
                if prev_ended_sentence and check_sentence_starters and clean_w in SAFE_SENTENCE_STARTERS:
                    continue
                norm = clean_w.lower()
                sub_tokens = [p for p in re.split(r"[-/'&]", norm) if p]
                if norm not in allowed_tokens and not all(st in allowed_tokens for st in sub_tokens):
                    warnings.append(f"Unverified entity/claim '{clean_w}' not traced to profile or founder facts.")

    _scan_text_entities(subject, check_sentence_starters=True)
    _scan_text_entities(body, check_sentence_starters=True)

    if facts_used is not None and len(facts_used) == 0:
        warnings.append("No traceable facts_used recorded for this email.")

    # Strict pass criteria: no unverified entities, no banned phrases, subject < 8, max 1 ask, length 70-145
    return ValidationResult(
        passed=len(warnings) == 0,
        warnings=warnings,
        word_count=body_words,
        subject_word_count=subj_words,
    )
