"""Idempotent loader from curated seed CSVs into SQLite via SQLAlchemy."""

import csv
from pathlib import Path
from urllib.parse import urlparse

from backend.database import Base, SessionLocal, engine
from backend.models import Founder, Startup

PIPELINE_DIR = Path(__file__).resolve().parent
STARTUPS_CSV = PIPELINE_DIR / "seed_startups.csv"
FOUNDERS_CSV = PIPELINE_DIR / "seed_founders.csv"

EMAIL_PATTERN_PRIORS = [
    ("first", lambda first, last, domain: f"{first}@{domain}", "Most common pattern at early-stage startups"),
    ("first.last", lambda first, last, domain: f"{first}.{last}@{domain}", "Standard corporate Google Workspace pattern"),
    ("firstlast", lambda first, last, domain: f"{first}{last}@{domain}", "Compact pattern when first@ is taken"),
    ("f.last", lambda first, last, domain: f"{first[0]}.{last}@{domain}", "Initial + last name fallback"),
]


def _split_pipe(val: str) -> list[str]:
    if not val:
        return []
    return [item.strip() for item in val.split("|") if item.strip()]


def _extract_domain(website: str) -> str:
    host = urlparse(website).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def _generate_unverified_candidates(full_name: str, website: str) -> list[dict]:
    domain = _extract_domain(website)
    if not domain or domain == "ycombinator.com":
        return []
    parts = [p.lower() for p in "".join(c if c.isalpha() or c == " " else " " for c in full_name).split() if p]
    if not parts:
        return []
    first = parts[0]
    last = parts[-1] if len(parts) > 1 else ""
    candidates = []
    for pat_name, fn, reason in EMAIL_PATTERN_PRIORS:
        if not last and "last" in pat_name:
            continue
        candidates.append({
            "email": fn(first, last, domain),
            "pattern": pat_name,
            "confidence": "unverified",
            "reason": f"{reason} (domain pattern guess only — run Email Finder to check MX)",
        })
    return candidates


def load_database(force_reset: bool = False) -> tuple[int, int]:
    """Loads seed CSVs into SQLite. Idempotent upsert."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if force_reset:
            db.query(Founder).delete()
            db.query(Startup).delete()
            db.commit()

        startup_domains: dict[str, str] = {}
        with open(STARTUPS_CSV, "r", encoding="utf-8") as f:
            startups_rows = list(csv.DictReader(f))

        for row in startups_rows:
            sid = row["id"].strip()
            startup_domains[sid] = row["website"].strip()
            founded_year = int(row["founded_year"]) if row["founded_year"].strip() else None
            quality_signals = {
                "engineering_led": row["engineering_led"].lower() == "true",
                "traction_signal": row["traction_signal"].strip() or None,
                "hiring_signal": row["hiring_signal"].strip() or None,
            }
            existing = db.get(Startup, sid)
            if existing is None:
                existing = Startup(id=sid)
                db.add(existing)
            existing.name = row["name"].strip()
            existing.website = row["website"].strip()
            existing.one_liner = row["one_liner"].strip()
            existing.sector = row["sector"].strip()
            existing.stack_tags = _split_pipe(row["stack_tags"])
            existing.city = row["city"].strip()
            existing.founded_year = founded_year
            existing.stage = row["stage"].strip()
            existing.hiring_url = row["hiring_url"].strip() or None
            existing.target_roles = _split_pipe(row["target_roles"])
            existing.fit_rationale = row["fit_rationale"].strip()
            existing.quality_signals = quality_signals
            existing.source_urls = _split_pipe(row["source_urls"])
            existing.last_verified_at = row["last_verified_at"].strip() or None
            existing.verified = row["verified"].lower() == "true"

        with open(FOUNDERS_CSV, "r", encoding="utf-8") as f:
            founders_rows = list(csv.DictReader(f))

        for row in founders_rows:
            fid = row["id"].strip()
            sid = row["startup_id"].strip()
            website = startup_domains.get(sid, "")
            existing = db.get(Founder, fid)
            if existing is None:
                existing = Founder(id=fid)
                db.add(existing)
            existing.startup_id = sid
            existing.name = row["name"].strip()
            existing.role = row["role"].strip()
            existing.bio_facts = _split_pipe(row["bio_facts"])
            existing.education = _split_pipe(row["education"])
            existing.past_companies = _split_pipe(row["past_companies"])
            existing.public_profile_url = row["public_profile_url"].strip() or None
            existing.email_status = row["email_status"].strip() or "unverified"
            existing.email_candidates = _generate_unverified_candidates(existing.name, website)
            existing.source_urls = _split_pipe(row["source_urls"])
            existing.verified = row["verified"].lower() == "true"

        db.commit()
        return len(startups_rows), len(founders_rows)
    finally:
        db.close()


if __name__ == "__main__":
    s_cnt, f_cnt = load_database()
    print(f"Loaded {s_cnt} startups and {f_cnt} founders into SQLite.")
