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

> **Zero Paid APIs & No Keys Required:** Runs locally without paid APIs or mandatory API keys. Internet access is required for public-source checks, DNS verification, and model downloads.
> **Safe-Send Guarantee:** Real email sending to founders is **permanently disabled**. Sending uses your own mail client (`mailto:`), clipboard copy, or an optional SMTP test preview sent exclusively to your own address.

---

## How the Reviewer Can Test in 60 Seconds

1. Start the app with **one command**:
   ```bash
   docker compose up --build
   ```
   *(Opens on **http://localhost:8000**, mapped to container port `7860`.)*
2. Click **"Try with sample profile"** on **Step 1 (`1. Profile`)**, inspect or edit the extracted facts (`"Is this right?"`), and click **"Confirm & Find Founders"**.
3. On **Step 2 (`2. People`)**, inspect the ranked founders (`minilm-l6-v2` in Docker; `tfidf-fallback` on minimal builds), expand any score breakdown or open a founder's drawer to inspect **source citations** (`docs/VERIFICATION_LOG.md`) and run a live DNS MX email lookup, then click **"Select Top 5"** and **"Draft Emails (5)"**.
4. On **Step 3 (`3. Emails`)**, inspect **Facts used** grounding chips, edit any draft & click **"Save & Re-validate"**, test **"Test send to myself"** / **`mailto:`** / **Copy email**, and click **"+ Save to Tracker"**.
5. On **Step 4 (`4. Track`)**, filter statuses, preview the 5–7 day follow-up bump template, and click **Export CSV**.

Or run the headless end-to-end API smoke script against the running container:
```bash
./scripts/smoke_e2e.sh http://127.0.0.1:8000
```

---

## Key Features (4-Step Workflow)

1. **Profile (`1. Profile`)** — Upload a PDF/DOCX resume, paste text, fill the form, or click **"Try with sample profile"**. Extracts structured facts using `pypdf`/`python-docx` + a curated 319-skill taxonomy, then presents an editable **"Is this right?"** confirmation step.
2. **People (`2. People`)** — Ranks **82 verified Indian startups** (**135 verified founders** — every one confirmed against an opened HTTP 200 public page and resolving domain) using configurable weights (`backend/config/matching_weights.yaml`) blending semantic similarity (`all-MiniLM-L6-v2` by default in Docker, with automatic `scikit-learn` TF-IDF fallback), stack overlap, warm paths (shared college/city/open-source repos), role fit, and startup quality signals. Click any founder for citations, honest `"Not found on public pages"` empty states, live MX check, and a referral readiness checklist.
3. **Emails (`3. Emails`)** — Generates 90–130 word cold emails via a strictly grounded template-and-facts engine (optional local Ollama support) paired with an automated **Grounding & Quality Validator** that flags unverified entities, flattery overload, multiple asks, or subjects ≥ 8 words, and displays **Facts used** chips.
4. **Track (`4. Track`)** — Session-scoped outreach board with status filters (`Drafted`, `Sent`, `Replied`, `Follow-up due`, `Closed`), notes, 5–7 day follow-up template suggestions, and one-click CSV export.

---

## Architecture

```mermaid
flowchart LR
    U["Student Browser (React + Vite + Tailwind)"] -->|REST + X-Session-Id| API["FastAPI Backend (Python, UID 1000)"]
    API --> CV["CV Parser (pypdf / python-docx / 319-skill taxonomy)"]
    API --> MATCH["Matcher (all-MiniLM-L6-v2 / TF-IDF + YAML Weights)"]
    API --> EMAIL["Email Engine (Template-and-Facts / Optional Ollama) + Grounding Validator"]
    API --> EF["Email Finder (Public Page + DNS MX via dnspython)"]
    API --> DB[("SQLite via SQLAlchemy (writable /app/data)")]
    PIPE["Data Pipeline (seed CSVs -> verify_sources -> validate -> load_db)"] --> DB
```

---

## Quick Start

### Option A: One-Command Docker Run (Matches Hugging Face Spaces)
```bash
docker compose up --build
```
Open **http://localhost:8000** in your browser.
- Runs as non-root **UID 1000** with `/app/data` writable (compatible with Hugging Face Spaces `sdk: docker`, `app_port: 7860`).
- Bundles CPU-only PyTorch + pre-cached `all-MiniLM-L6-v2` by default (`INSTALL_MINILM=true`, `~2.42 GB` image). For a faster/smaller `~747 MB` TF-IDF-only build, pass `--build-arg INSTALL_MINILM=false`:
  ```bash
  docker build --build-arg INSTALL_MINILM=false -t foundrping:tfidf .
  docker run --rm --user 1000:1000 -p 8000:7860 foundrping:tfidf
  ```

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
- `CORS_ORIGINS` — optional comma-separated allowed origins (defaults to local Vite/FastAPI/container origins; wildcard `*` is rejected)
- `EMAIL_FINDER_ENABLE_SMTP_PROBE` — keep `false` (default) on cloud hosts

---

## Running Tests & CLI Tools
```bash
# Run full Python unit, security, SSRF/DNS-pinning, upload, non-root SQLite, and API test suite (29 tests)
pytest -v

# Run frontend TypeScript compilation, session/API unit tests (7 tests), and production Vite build
npm --prefix frontend test
npm --prefix frontend run build

# Audit frontend production runtime dependencies (0 production vulnerabilities)
npm --prefix frontend audit --omit=dev

# Re-run startup database validation (add --check-links for polite live HTTP checks)
python -m data_pipeline.validate

# Reload SQLite cleanly from curated CSVs
python -c "from data_pipeline.load_db import load_database; print(load_database(force_reset=True))"

# Run email_finder CLI on a single verified founder
python -m email_finder --name "Pranay Prateek" --website "https://signoz.io"

# Run 5-profile matching evaluation -> docs/MATCHING_EVAL.md
python -m backend.scripts.eval_matching

# Run Docker/HTTP E2E smoke test against a running server
./scripts/smoke_e2e.sh http://127.0.0.1:8000
```

---

## Deployment Notes
- **GitHub Repository:** `https://github.com/avinashr925/FoundrPing` (with GitHub Actions Python + Frontend + Docker UID 1000 E2E CI in `.github/workflows/ci.yml`).
- **Docker PaaS (Render / Railway / Fly.io):** Connect the GitHub repo as a Docker Web Service (container exposes port `7860` / honors `PORT`). On memory-constrained 512 MB free tiers, set Docker build arg `INSTALL_MINILM=false` so the container builds at `~747 MB` using TF-IDF; on hosts with >=2 GB RAM, keep the default `INSTALL_MINILM=true` (`~2.42 GB` image with CPU `all-MiniLM-L6-v2`).
- **Hugging Face Spaces (`sdk: docker`):** Frontmatter (`sdk: docker`, `app_port: 7860`) and non-root `UID 1000` permissions are configured in `README.md` and `Dockerfile`. Note that Hugging Face now returns HTTP `402` when creating new Docker Spaces on free accounts without a PRO subscription.
- **Persistent Database for Public Production:** Free container platforms often have ephemeral local disks (SQLite resets on restart/redeploy). For a multi-user public deployment, point `DATABASE_URL` to a managed PostgreSQL database (plus `pgvector` as detailed in `docs/BEYOND.md`).

---

## Limitations & Security Notes
- **Session Isolation vs. Full Auth:** Client sessions use a 128-bit Web Crypto random `X-Session-Id` header (never a shared default; missing/malformed headers return HTTP `400`, and resetting rotates the token). This is a bearer-style session isolation token for the demo workflow—not full authentication. Public multi-user deployments should add real user authentication, rate limiting, HTTPS, persistent managed storage (Postgres), backups, monitoring, and operational alerts before storing sensitive data.
- **CV Upload Hardening:** `POST /api/profile/parse` enforces bounded 64 KB chunked reading rejecting uploads above 5 MB immediately in memory, strict `.pdf`/`.docx` extension and magic-byte validation, PDF EOF/encryption/page-count checks, and ZIP entry-count and streaming decompressed-size limits (`20 MB` total / `10 MB` per entry) against DOCX ZIP bombs.
- **Ephemeral Container SQLite Disk:** On free container tiers without a persistent volume, SQLite resets on container restart. FastAPI automatically re-seeds the 82 startups and 135 founders from `data_pipeline/seed_*.csv`, while session state is ephemeral unless exported via CSV or backed by Postgres.
- **Dependency Notes:** `email_finder/finder.py` pins `httpx>=0.28.1,<0.30.0` and `httpcore>=1.0.7,<1.1.0` for `_SafePublicTransport` connection-level SSRF IP pinning (`Starlette 1.10` emits a test-only `httpx2` deprecation warning in `TestClient`). `npm audit --omit=dev` shows 0 production dependency vulnerabilities; dev-only `esbuild <=0.24.2` (moderate) and `vite <=6.4.3` (high) advisories affect local dev tooling only (fixing requires a breaking major upgrade to Vite 8).
- **Email Verification Honesty:** Because 19/20 sampled startup domains use Google Workspace and 1/20 uses Microsoft 365 (see `docs/EMAIL_SAMPLE_RESULTS.md`), which often act as catch-alls or rate-limit port 25 probes, candidates without a public website listing are honestly marked `pattern+MX-ok` or `unverified`.
- **Precision Over Padding:** 32 startups whose pages blocked bots (`403`/`429`) or rendered founder rosters solely inside client-side JS were removed during auditing so `100%` of retained rows (`82` startups / `135` founders) carry cited public-page evidence in `docs/VERIFICATION_LOG.md`.

---

## Additional Documentation
- `METHODOLOGY.md` — First-person engineering & product methodology write-up (including cost at ~10,000-user scale)
- `SUBMISSION_NOTES.md` — Tally form <150-word snippet, checklist, and 3-minute walkthrough script
- `docs/DECISIONS.md` — Architecture & trade-off log
- `docs/DATA_REPORT.md`, `docs/VERIFICATION_LOG.md` & `REVIEW_ME.md` — Dataset completeness & public-page verification ledger
- `docs/MATCHING_EVAL.md` — 5-profile small qualitative ranking evaluation
- `docs/EMAIL_SAMPLE_RESULTS.md` & `docs/EMAIL_COST.md` — 20-founder sample run & cost/deliverability analysis
- `docs/BEYOND.md` — Scaling, DPDP Act compliance, anti-abuse, and roadmap
- `docs/COMPLIANCE_CHECKLIST.md` — Submission readiness & requirement verification matrix
