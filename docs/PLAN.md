# Project Plan — FoundrPing (Founder Cold-Outreach Tool for SWE Students)

**Target:** Working end-to-end cold-outreach platform for software engineering students targeting founders of Indian startups (Seed to Series C), built with zero paid APIs, strict factual grounding, and safe-send guardrails.
**Submission Deadline:** Mon 7 Dec 2026, 6 PM IST
**Product Name:** **FoundrPing**

---

## Hard Constraints Checklist
- [x] Zero paid APIs, zero required API keys to run.
- [x] Never send emails to real founders (SMTP test-send to user's own email only, default OFF + `mailto:` + Copy).
- [x] Respect `robots.txt` & ToS; store `source_url` per startup and founder.
- [x] Never fabricate data; `null` for unknown fields; `verified` boolean per record; `REVIEW_ME.md` for manual verification.
- [x] Own UI/UX design (no mpped.com assets/branding).
- [x] Frugal footprint: runs on HF Spaces free CPU (Docker) + local Python/Node.

---

## Milestones Checklist

### M0: Plan & Initial Architecture Decisions
- [x] Create `docs/PLAN.md`
- [x] Create `docs/DECISIONS.md` (initial stack, naming, safety, and storage decisions)
- [x] Initialize Git repository, `.gitignore`, `.env.example`

### M1: Repo Structure + Schema + Indian Startup & Founder DB Pipeline
- [x] Design SQLAlchemy SQLite schema (`startups`, `founders`, `user_profiles`, `generated_emails`, `outreach_items`)
- [x] Curate seed dataset in `data_pipeline/seed_startups.csv` and `data_pipeline/seed_founders.csv` (**114 startups, 107 verified; 185 founders, 179 verified**)
- [x] Encode explicit "SWE student fit" criteria & `fit_rationale` per startup
- [x] Build `data_pipeline/validate.py` (schema check, duplicate detection, polite rate-limited URL check respecting `robots.txt`)
- [x] Build `data_pipeline/load_db.py` (idempotent SQLite loader)
- [x] Generate `docs/DATA_REPORT.md` and `REVIEW_ME.md`

### M2: CV Parsing + Skills Taxonomy + Editable Profile Review
- [x] Curate `backend/data/skills_taxonomy.json` (**319 tech skills** + alias normalization)
- [x] Build `backend/services/cv_parser.py` (PDF via `pypdf`, DOCX via `python-docx`, regex + section detection + taxonomy matching; 5 MB limit)
- [x] Build `POST /api/profile/parse`, `POST /api/profile/parse-text`, `POST /api/profile/confirm`, `GET /api/profile/sample`
- [x] Ensure no raw CV file persists; session-only storage by default

### M3: Matching Engine + People List + Profile View
- [x] Externalize ranking weights in `backend/config/matching_weights.yaml`
- [x] Build `backend/services/matcher.py` (`all-MiniLM-L6-v2` with automatic `scikit-learn` TF-IDF fallback + rule-based overlap + warm path + quality signals)
- [x] Build `GET /api/founders` (sector, city, stage, stack, search, sort), `GET /api/founders/{id}`
- [x] Run 3-profile evaluation and document in `docs/MATCHING_EVAL.md`

### M4: Email Generation + Grounding Validator + Send Options
- [x] Build `backend/services/email_generator.py` (template-and-facts default + optional Ollama)
- [x] Build `backend/services/email_validator.py` (entity grounding + quality rules + `facts_used` chips)
- [x] Build `POST /api/emails/generate`, `PUT /api/emails/{id}`, `POST /api/emails/{id}/regenerate`, `POST /api/emails/{id}/test-send`

### M5: Outreach Tracker
- [x] Build `GET /api/outreach`, `POST /api/outreach`, `PATCH /api/outreach/{id}`, `DELETE /api/outreach/{id}`, `GET /api/outreach/export.csv`
- [x] Follow-up template generator for items 5–7+ days old
- [x] Session-keyed tracking (`X-Session-Id`) with honest HF Spaces ephemeral note

### M6: Founder Email Finder Module + Sample Run + Cost Analysis
- [x] Build `email_finder/` package with CLI (`python -m email_finder ...`) + API endpoint (`POST /api/email-finder/check`)
- [x] Verification ladder: domain resolution -> public contact page check (`robots.txt`) -> pattern generation -> syntax -> MX (`dnspython`) -> disposable/role filter -> catch-all note -> optional SMTP `RCPT TO` (default OFF)
- [x] Run on 20 real founders and save honest results to `docs/EMAIL_SAMPLE_RESULTS.md`
- [x] Write `docs/EMAIL_COST.md` comparing free ladder vs paid verification APIs vs paid enrichment tools

### M7: Frontend UI/UX (React + Vite + TypeScript + Tailwind)
- [x] Distinct **FoundrPing** design system (light/dark mode, responsive, accessible, animated score bars, toasts)
- [x] 4-step workflow (`Profile -> People -> Emails -> Track`) + `FounderDrawer` with citations, live MX check, and Referral Readiness Checklist

### M8: Documentation, Tests, and Deployment
- [x] `pytest` unit & integration suite (13 tests passing)
- [x] Write `README.md` (with Mermaid diagram & HF Space frontmatter), `METHODOLOGY.md` (exact 9 headings), `SUBMISSION_NOTES.md`, `docs/BEYOND.md`
- [x] Build `Dockerfile` (multi-stage Node + Python 3.11 FastAPI single container, port 7860) and `docker-compose.yml`

### M9: Final End-to-End Verification
- [x] Run full `pytest` suite
- [x] Build frontend and start live FastAPI server
- [x] Run live HTTP E2E acceptance test against running server (sample profile -> extract facts -> rank founders -> open profile -> generate 5 grounded emails -> edit one -> test-send disabled check -> tracker statuses -> export CSV)
- [x] Verify clean git history & zero secrets committed
