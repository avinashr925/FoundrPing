---
title: FoundrPing — Grounded Founder Outreach (India)
emoji: 🚀
colorFrom: indigo
colorTo: emerald
sdk: docker
app_port: 7860
pinned: false
---

# FoundrPing — Cold-Outreach Tool for SWE Students Targeting Indian Startup Founders

**FoundrPing** is a zero-budget, end-to-end founder cold-outreach platform built for software engineering students targeting Seed to Series C startups in India.

> **Zero Paid APIs & No Keys Required:** Runs completely offline/locally with zero API keys, zero paid LLM subscriptions, and zero external SaaS dependencies.
> **Safe-Send Guarantee:** Real email sending to founders is **permanently disabled**. Sending uses your own mail client (`mailto:`), clipboard copy, or an optional SMTP test preview sent exclusively to your own address.

---

## Key Features (4-Step Workflow)

1. **Profile (`1. Profile`)** — Upload a PDF/DOCX resume, paste text, fill the form, or click **"Try with sample profile"**. Extracts structured facts using `pypdf`/`python-docx` + a curated 319-skill taxonomy, then presents an editable **"Is this right?"** confirmation step.
2. **People (`2. People`)** — Ranks **114 curated Indian startups** (**107 verified**, **179 verified founders**) using configurable weights (`backend/config/matching_weights.yaml`) blending semantic similarity (`all-MiniLM-L6-v2` with automatic `scikit-learn` TF-IDF fallback), stack overlap, warm paths (shared college/city/open-source repos), role fit, and startup quality signals. Click any founder for citations, common ground, live MX check, and a referral readiness checklist.
3. **Emails (`3. Emails`)** — Generates 90–130 word cold emails via a strictly grounded template-and-facts engine (optional local Ollama support) paired with an automated **Grounding & Quality Validator** that flags unverified entities, flattery overload, multiple asks, or subjects ≥ 8 words, and displays **Facts used** chips.
4. **Track (`4. Track`)** — Session-scoped outreach board with status filters (`Drafted`, `Sent`, `Replied`, `Follow-up due`, `Closed`), notes, 5–7 day follow-up template suggestions, and one-click CSV export.

---

## Screenshots / Demo Placeholders
- `[Screenshot placeholder: Step 1 — CV Upload & "Is this right?" Fact Review]`
- `[Screenshot placeholder: Step 2 — Ranked Founders with Score Breakdown & Citations Drawer]`
- `[Screenshot placeholder: Step 3 — Grounded Email Editor with "Facts Used" Chips & Safe-Send Bar]`
- `[Screenshot placeholder: Step 4 — Outreach Tracker & CSV Export]`

---

## Architecture

```mermaid
flowchart LR
    U["Student Browser (React + Vite + Tailwind)"] -->|REST + X-Session-Id| API["FastAPI Backend (Python)"]
    API --> CV["CV Parser (pypdf / python-docx / 319-skill taxonomy)"]
    API --> MATCH["Matcher (MiniLM / TF-IDF + YAML Weights)"]
    API --> EMAIL["Email Engine (Template-and-Facts / Optional Ollama) + Grounding Validator"]
    API --> EF["Email Finder (Public Page + DNS MX via dnspython)"]
    API --> DB[("SQLite via SQLAlchemy")]
    PIPE["Data Pipeline (seed CSVs -> validate.py -> load_db.py)"] --> DB
```

---

## Quick Start

### Option A: One-Command Docker Run (Matches Hugging Face Spaces)
```bash
docker compose up --build
```
Open **http://localhost:8000** in your browser.
*(Pass `--build-arg INSTALL_MINILM=true` in `docker-compose.yml` if you want dense `all-MiniLM-L6-v2` embeddings bundled instead of the lightweight TF-IDF fallback.)*

### Option B: Manual Local Run (Backend + Frontend)
```bash
# 1. Python setup
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Validate & load startup database into SQLite
python -m data_pipeline.validate
python -m data_pipeline.load_db

# 3. Build frontend static assets
npm --prefix frontend install
npm --prefix frontend run build

# 4. Start FastAPI (serves API + built React app)
uvicorn backend.main:app --reload --port 8000
```
Open **http://localhost:8000**. (For hot-reload frontend dev, run `npm --prefix frontend run dev` on port `5173`, which proxies `/api` to `8000`.)

---

## Environment Variables (All Optional)
Copy `.env.example` to `.env` only if you want optional features:
- `DATABASE_URL` — SQLite path (default: `sqlite:///./data/foundrping.db`)
- `OLLAMA_URL` / `OLLAMA_MODEL` — optional local Ollama endpoint (default: disabled)
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM_EMAIL`, `SMTP_TEST_TO_EMAIL` — optional SMTP for **"Test send to myself"** (disabled gracefully if unset; never sends to founders)
- `EMAIL_FINDER_ENABLE_SMTP_PROBE` — keep `false` (default) on cloud hosts

---

## Running Tests & CLI Tools
```bash
# Run full unit + E2E smoke test suite
pytest -v

# Re-run startup database validation (add --check-links for polite live HTTP checks)
python -m data_pipeline.validate

# Run email_finder CLI on a single founder
python -m email_finder --name "Tanmai Gopal" --website "https://hasura.io"

# Run 3-profile matching evaluation -> docs/MATCHING_EVAL.md
python -m backend.scripts.eval_matching
```

---

## Limitations & Hosting Notes
- **Ephemeral Hugging Face Spaces Disk:** On HF Spaces free CPU tier, local SQLite disk resets when the container restarts. On every boot, FastAPI automatically re-seeds the startup & founder database from `data_pipeline/seed_*.csv`, while per-user session state (`X-Session-Id`) is ephemeral unless backed by an external database.
- **Email Verification Honesty:** Most Indian tech startups use Google Workspace or Microsoft 365 (see `docs/EMAIL_SAMPLE_RESULTS.md`), which often behave as catch-alls or block/throttle port 25 probes. Candidates without a public website listing are honestly marked `pattern+MX-ok` or `unverified`.
- **Manual Verification Queue:** 7 startups and 6 founders in the seed CSV are explicitly flagged `verified=false` in `REVIEW_ME.md` and excluded from default verified views until manually reviewed.

---

## Additional Documentation
- `METHODOLOGY.md` — First-person engineering & product methodology write-up
- `SUBMISSION_NOTES.md` — Tally form snippet, checklist, and 3-minute walkthrough script
- `docs/DECISIONS.md` — Architecture & trade-off log
- `docs/DATA_REPORT.md` & `REVIEW_ME.md` — Dataset completeness & manual verification queue
- `docs/MATCHING_EVAL.md` — 3-profile ranking evaluation
- `docs/EMAIL_SAMPLE_RESULTS.md` & `docs/EMAIL_COST.md` — 20-founder sample run & cost/deliverability analysis
- `docs/BEYOND.md` — Scaling, DPDP Act compliance, anti-abuse, and roadmap
