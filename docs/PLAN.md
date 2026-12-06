# Project Plan — ScoutIndia (Founder Cold-Outreach Tool for SWE Students)

**Target:** Working end-to-end cold-outreach platform for software engineering students targeting founders of Indian startups (Seed to Series C), built with zero paid APIs, strict factual grounding, and safe-send guardrails.
**Submission Deadline:** Mon 7 Dec 2026, 6 PM IST
**Product Name:** **LaunchPing** (or **KathaReach** — let's name it **FoundrPing**, distinct visual identity, clean editorial-tech aesthetic, zero mpped.com code/assets).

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

### M0: Plan & Initial Architecture Decisions (~0.5 hr)
- [x] Create `docs/PLAN.md`
- [ ] Create `docs/DECISIONS.md` (initial stack, naming, safety, and storage decisions)
- [ ] Initialize Git repository, `.gitignore`, `.env.example`

### M1: Repo Structure + Schema + Indian Startup & Founder DB Pipeline (~2.5 hr)
- [ ] Design SQLAlchemy SQLite schema (`startups`, `founders`, `user_profiles`, `generated_emails`, `outreach_items`)
- [ ] Curate seed dataset in `data_pipeline/seed_startups.csv` and `data_pipeline/seed_founders.csv` targeting **80–100+ real Indian startups** (minimum 60 fully verified via web search & public sources: company websites, YC directory, GitHub orgs, Wikipedia, public funding announcements)
- [ ] Encode explicit "SWE student fit" criteria & `fit_rationale` per startup
- [ ] Build `data_pipeline/validate.py` (schema check, duplicate detection, polite rate-limited URL check respecting `robots.txt`)
- [ ] Build `data_pipeline/load_db.py` (idempotent SQLite loader)
- [ ] Generate `docs/DATA_REPORT.md` and `REVIEW_ME.md`

### M2: CV Parsing + Skills Taxonomy + Editable Profile Review (~1.5 hr)
- [ ] Curate `backend/data/skills_taxonomy.json` (320+ tech skills categorized by backend, frontend, ML/AI, data, mobile, devops, databases, languages)
- [ ] Build `backend/services/cv_parser.py` (PDF via `pypdf`/`pdfplumber`, DOCX via `python-docx`, regex + section detection + taxonomy matching; file size/type limits)
- [ ] Build `POST /api/profile/parse`, `POST /api/profile/confirm`, `GET /api/profile/sample`
- [ ] Ensure no CV data persists beyond session unless user opts in

### M3: Matching Engine + People List + Profile View (~1.5 hr)
- [ ] Externalize ranking weights in `backend/config/matching_weights.yaml` (or `.json`)
- [ ] Build `backend/services/matcher.py`:
  - Semantic similarity via `sentence-transformers` (`all-MiniLM-L6-v2`) with automatic `scikit-learn` TF-IDF fallback
  - Rule-based features: skill/stack overlap, shared college/city/interest ("warm path"), role fit, startup quality/fit signals
  - Plain-English "Why this person" reasons + full score breakdown
- [ ] Build `GET /api/founders` (filter by sector, city, stage, stack, search, sort), `GET /api/founders/{id}`, `POST /api/match`
- [ ] Run 3-profile evaluation (backend-heavy, ML-heavy, frontend/product) and document in `docs/MATCHING_EVAL.md`

### M4: Email Generation + Grounding Validator + Send Options (~1.5 hr)
- [ ] Build `backend/services/email_generator.py`:
  - Deterministic template-and-facts engine (works offline/no LLM) with tone variants (`friendly`, `formal`, `concise`)
  - Optional Ollama integration (`OLLAMA_URL`, e.g., `qwen2.5:1.5b` / `llama3.2:1b`)
- [ ] Build `backend/services/email_validator.py`:
  - Grounding check: every entity/claim traces to user profile or founder/startup fields
  - Quality rules: 90–130 words target, subject < 8 words, max 1 ask, no flattery overload / spam phrases / unverified product-usage claims
  - Returns `facts_used[]` chips and validation warnings/regenerations
- [ ] Build `POST /api/emails/generate`, `POST /api/emails/{id}/validate`, `POST /api/emails/{id}/test-send` (SMTP to user's own address only, disabled gracefully if unset)

### M5: Outreach Tracker (~0.75 hr)
- [ ] Build `GET /api/outreach`, `POST /api/outreach`, `PATCH /api/outreach/{id}`, `GET /api/outreach/export.csv`
- [ ] Follow-up template generator for items 5–7+ days old
- [ ] Session-keyed tracking (`X-Session-Id`) with clear note on ephemeral HF Spaces disk

### M6: Founder Email Finder Module + Sample Run + Cost Analysis (~1 hr)
- [ ] Build `email_finder/` package with CLI (`python -m email_finder ...`) + API endpoint (`POST /api/email-finder/check`)
- [ ] Verification ladder: domain resolution -> public contact page check (respecting `robots.txt`) -> pattern generation -> syntax -> MX (`dnspython`) -> disposable/role filter -> catch-all heuristic -> optional SMTP `RCPT TO` (default OFF, rate-limited)
- [ ] Run on ~20 real founders and save honest results to `docs/EMAIL_SAMPLE_RESULTS.md`
- [ ] Write `docs/EMAIL_COST.md` comparing free ladder vs paid APIs vs enrichment tools

### M7: Frontend UI/UX (React + Vite + TypeScript + Tailwind) (~1.5 hr)
- [ ] Distinct **FoundrPing** design system (warm slate/emerald/amber palette, dark/light mode, responsive, keyboard-friendly, accessible)
- [ ] 4-step workflow: **1. Profile** (upload CV / form / sample profile / editable "Is this right?" review) -> **2. People** (filters, search, animated score bars, "Why this match" chips, score breakdown popover, Warm Path badge, Founder profile drawer/page with verified badge & citations) -> **3. Emails** (per-founder draft, word count, tone selector, regenerate, "Facts used" chips, grounding badge, test-send / mailto / copy, disabled real-send banner) -> **4. Track** (status board/table, notes, follow-up date, follow-up template modal, referral readiness checklist, CSV export)

### M8: Documentation, Tests, and Deployment (~1 hr)
- [ ] `pytest` unit & integration suite: CV parsing, matching, email grounding & quality rules, email_finder/MX logic, API smoke test
- [ ] Write `README.md` (with Mermaid architecture diagram), `METHODOLOGY.md` (exact 9 headings, first person), `SUBMISSION_NOTES.md`, `docs/BEYOND.md`
- [ ] Build `Dockerfile` (multi-stage Node build + Python 3.11 FastAPI single container, HF Spaces port 7860) and `docker-compose.yml`

### M9: Final End-to-End Verification (~0.5 hr)
- [ ] Run full `pytest` suite
- [ ] Build frontend and start FastAPI server
- [ ] Run full E2E acceptance test against live server (sample profile -> extract facts -> rank founders -> open profile -> generate 5 grounded emails -> edit -> test-send / disabled check -> tracker statuses -> CSV export)
- [ ] Verify git history, clean repo (no secrets), update checklist
