# FoundrPing

**A founder discovery and personalized outreach platform designed to help Indian software engineering students discover startup founders and prepare relevant, grounded outreach emails.**

[![FoundrPing CI](https://github.com/avinashr925/FoundrPing/actions/workflows/ci.yml/badge.svg)](https://github.com/avinashr925/FoundrPing/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18.3-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.6-3178C6?logo=typescript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Non--Root%20UID%201000-2496ED?logo=docker&logoColor=white)

- **Live Application:** https://foundrping.onrender.com
- **GitHub Repository:** https://github.com/avinashr925/FoundrPing
- **Health Check:** https://foundrping.onrender.com/api/health
- **Deployment Guide:** [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)

> **Zero Paid APIs & No Keys Required:** Runs end-to-end without paid APIs or mandatory API keys.
> **Safe-Send Guarantee:** Real email sending to founders is **permanently disabled** in code. Outreach happens intentionally via `mailto:`, clipboard copy, or an optional SMTP preview sent exclusively to your own `SMTP_TEST_TO_EMAIL`.

---

## Project Status

### Deployment Status
- **Application URL:** https://foundrping.onrender.com
- **Deployment Provider:** Render (Docker Web Service, Public, Singapore region, Free tier)
- **Health Endpoint:** https://foundrping.onrender.com/api/health
- **Production Branch:** `main`
- **Active ML Mode in Production:** `INSTALL_MINILM=false` (`tfidf-fallback` for Render Free 512 MB RAM tier)
- **Verified Production Commit:** `3a7091eddf4340ec3b83d209a18a7c370e0d92ae` (Deployment ID: `dep-dcb40l5g1s2s73ajasug`, LIVE as of 7 December 2026)

### Verification Matrix

| Category | Scope & Evidence |
|---|---|
| **Verified Live Deployment** | On 7 December 2026 against commit `3a7091e` at `https://foundrping.onrender.com`: homepage (`HTTP 200`), hashed JS/CSS assets (`HTTP 200`), `/api/health` (`82/82` startups, `135/135` founders, `real_founder_send_enabled: false`), unconfirmed `GET /api/profile` (`404`), sample profile + confirmation, synthetic test PDF upload & parse, founder ranking (`tfidf-fallback`), founder detail, email generation & editing, outreach tracking, CSV export, and session cleanup (`DELETE /api/profile`). |
| **CI-Verified Functionality** | GitHub Actions workflow `.github/workflows/ci.yml` on commit `3a7091e` (`test-and-build` + `docker-e2e` both `success`): `data_pipeline.validate`, `data_pipeline.load_db`, `pytest`, `pip check`, `npm ci`, `npm audit --omit=dev`, `npm test`, `npm run build`, non-root `UID 1000` Docker build (`INSTALL_MINILM=false`), and `./scripts/smoke_e2e.sh`. |
| **Locally Tested Functionality** | All 29 `pytest` tests, all 7 frontend Node tests (`session.test.mjs` + `api.test.mjs`), Vite production build, both Docker builds (`foundrping:tfidf` at `747 MB` and `foundrping:full` at `2.42 GB` with `all-MiniLM-L6-v2`), container restart persistence test, and 5-profile matching evaluation (`docs/MATCHING_EVAL.md`). |
| **Not Yet Verified Functionality** | Live automated browser UI suite (Playwright/Cypress) against Render; `INSTALL_MINILM=true` inside Render (disabled intentionally on the 512 MB Free plan); real SMTP self-preview delivery (SMTP env vars remain unset by default); public multi-user Postgres/OAuth deployment. |

---

## 1. Project Overview

**FoundrPing** helps software engineering students in India research Seed to Series C startups, rank relevant founders with transparent scoring, draft strictly grounded cold emails, and track follow-ups—without scraping LinkedIn/Crunchbase or sending automated spam.

Instead of black-box LLM outreach that invents facts or blasts unverified guesses, FoundrPing enforces:
1. **Human-in-the-loop fact confirmation (`"Is this right?"`)** before any student data enters ranking or emails.
2. **Evidence-backed startup & founder records** citing opened public URLs (`docs/VERIFICATION_LOG.md`).
3. **Deterministic grounding validation** checking every generated or edited email for factual provenance, concise subjects (`< 8` words), `90–130` word length targets, single-ask structure, and zero flattery overload.

---

## 2. Live Demo

Open **https://foundrping.onrender.com** *(Render Free tier may take ~30–60s to wake from inactivity)* and test in 60 seconds:

1. **Step 1 (`1. Profile`):** Click **"Try with sample profile"** (or upload a `.pdf`/`.docx` resume, paste resume text, or fill manually), review/edit the extracted facts, and click **"Confirm & Find Founders"**.
2. **Step 2 (`2. People`):** Inspect ranked Indian startup founders (`tfidf-fallback` on Render Free; `minilm-l6-v2` in full Docker builds), expand **Breakdown** for score components, click any founder to inspect **source citations** and run a live DNS MX lookup (`Run Live MX Check`), then click **Select Top 5** → **Draft Emails (5)**.
3. **Step 3 (`3. Emails`):** Review **Facts used** chips, edit any subject/body and click **Save & Re-validate**, test **Open in mail client** (`mailto:`) or **Copy email**, and save to the tracker.
4. **Step 4 (`4. Track`):** Filter statuses, preview 5–7 day follow-up bump templates, add notes, and click **Export CSV**.

---

## 3. Key Features

- **In-Memory CV Parser & 319-Skill Taxonomy:** Extracts skills (with alias normalization), college, degree, graduation year, projects, experience, and preferred cities from `.pdf` (`pypdf`), `.docx` (`python-docx`), or raw text without saving uploaded resumes to disk.
- **Explainable Founder Ranking:** Weighted 5-component scoring (`backend/config/matching_weights.yaml`) with **Warm Path Hints** (shared alma mater, city alignment, open-source repo cues) and verified/unverified badges.
- **Email Finder & Verification Ladder:** `email_finder` checks `robots.txt`-compliant public pages, filters role/disposable addresses, performs live DNS MX lookups (`dnspython`), and classifies candidates honestly as `verified-public`, `pattern+MX-ok`, or `unverified`.
- **Grounded Cold-Email Engine + Validator:** Deterministic template-and-facts engine (`friendly`, `formal`, `concise`) + optional local Ollama hook (`OLLAMA_URL`), gated by `email_validator.py`.
- **Session-Scoped Outreach Tracker:** Status workflow (`Drafted`, `Sent`, `Replied`, `Follow-up due`, `Closed`), notes, follow-up suggestions, and CSV-injection-safe export.

---

## 4. Application Workflow

1. **Profile (`1. Profile`)** — Intake via CV upload, text paste, form, or 1-click sample profile → editable *"Is this right?"* gate → stored for your `X-Session-Id`. *(Note: `GET /api/profile` intentionally returns HTTP `404` for a fresh unconfirmed browser session until confirmation.)*
2. **People (`2. People`)** — Filter by search query, sector, city, stage, and stack; inspect score breakdowns, founder bios, source URLs, referral readiness checklist, and live MX email checks.
3. **Emails (`3. Emails`)** — Generate grounded drafts in batches, switch tones, inspect **Facts used**, edit and re-validate inline, preview via optional personal SMTP, or launch via `mailto:` / copy.
4. **Track (`4. Track`)** — Manage statuses, sent/follow-up dates, notes, polite bump templates, and CSV downloads.

---

## 5. System Architecture

```mermaid
flowchart LR
    U["Student Browser (React + TypeScript + Tailwind)"] -->|Same-Origin REST + X-Session-Id| API["FastAPI Backend (Non-Root UID 1000)"]
    API --> CV["CV Parser (In-Memory pypdf / python-docx + ZIP-Bomb Guards)"]
    API --> MATCH["Matcher (TF-IDF Fallback / Optional all-MiniLM-L6-v2 + YAML Weights)"]
    API --> EMAIL["Email Engine (Template-and-Facts / Optional Ollama) + Grounding Validator"]
    API --> EF["Email Finder (SSRF-Pinned HTTPX + DNS MX via dnspython)"]
    API --> DB[("SQLite via SQLAlchemy (PRAGMA foreign_keys=ON)")]
    PIPE["Data Pipeline (seed CSVs -> verify_sources -> validate -> load_db)"] --> DB
```

Single-container deployment: Vite builds the React SPA into `frontend/dist`, and FastAPI serves both `/api/*` and static SPA routes from one process (`uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-7860}`).

---

## 6. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, TypeScript 5.6, Vite 5, Tailwind CSS 3, Lucide React |
| **Backend** | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2, SQLite, Uvicorn |
| **Matching & NLP** | Scikit-learn (TF-IDF cosine similarity), NumPy, optional `sentence-transformers` (`all-MiniLM-L6-v2`) + CPU PyTorch |
| **Parsing & Verification** | `pypdf`, `python-docx`, `dnspython`, `httpx` + `httpcore`, `beautifulsoup4`, `pyyaml` |
| **DevOps & QA** | Docker (multi-stage, UID 1000), Docker Compose, Render, GitHub Actions, Pytest, Node test runner |

---

## 7. Machine Learning Approach

Ranking weights are configured in `backend/config/matching_weights.yaml`:
- **Semantic Similarity (32%):** Cosine similarity between student profile text and founder/startup profile. Uses `scikit-learn` bigram TF-IDF (`tfidf-fallback`) in lightweight builds (including Render Free `INSTALL_MINILM=false`) and `sentence-transformers/all-MiniLM-L6-v2` (`minilm-l6-v2`) when built with `INSTALL_MINILM=true`.
- **Skill / Stack Overlap (28%):** Normalized exact overlap against startup `stack_tags`.
- **Warm Path Overlap (16%):** Shared alma mater (`45%`), preferred city/remote (`30%`), and sector-interest match (`25%`).
- **Role Fit (14%):** Token overlap with startup hiring roles.
- **Startup Quality Signals (10%):** Verified status, engineering-led indicator, public `hiring_url`, and traction signal.

Missing skills or background fields receive `0%` rather than fabricated scores. See [docs/MATCHING_EVAL.md](docs/MATCHING_EVAL.md) for a small qualitative evaluation across 5 synthetic profiles (not a statistically conclusive live reply benchmark).

---

## 8. Dataset and Data Provenance

- **Curated Dataset:** **82 verified Indian startups** and **135 verified founders** across Seed (10), Series A (26), Series B (28), and Series C (18) in Bengaluru (55), Delhi NCR (7), Mumbai (6), Chennai (6), Pune (4), Hyderabad (3), and Remote (1).
- **Zero-Fabrication Standard:** Every `verified=true` record required (1) a resolving startup website (`HTTP 2xx/3xx`) and (2) exact founder **name + role** on an opened HTTP 200 public page (`About`/`Team`/`Company`, Y Combinator company directory, Wikipedia, or official investor portfolio page) while honoring `robots.txt`.
- **Pruning & Honest Nulls:** 32 startups that blocked automated checks (`403`/`429`) or hid founder rosters solely in client-side JS were removed during auditing. Unknown `founded_year` (`71/82`), `education` (`110/135`), `past_companies` (`103/135`), and `public_profile_url` (`135/135`) remain `null`. See [docs/DATA_REPORT.md](docs/DATA_REPORT.md), [docs/VERIFICATION_LOG.md](docs/VERIFICATION_LOG.md), and [REVIEW_ME.md](REVIEW_ME.md).

---

## 9. Security Architecture

- **CV Upload & Archive Defense (`backend/main.py`, `backend/services/cv_parser.py`):**
  - Bounded 64 KB chunked upload streaming rejecting files `> 5 MB` immediately without buffering unbounded streams.
  - Strict `.pdf` / `.docx` extension and magic-byte validation (`%PDF-1.x/2.x`, `PK\x03\x04`).
  - PDF `%%EOF` marker, encryption, empty-page, and `<= 50`-page checks.
  - DOCX ZIP validation (`[Content_Types].xml`, `word/document.xml`), `EncryptedPackage` rejection, `<= 500` entry limit, and streaming decompression verification (`<= 20 MB` total, `<= 10 MB` per entry) against ZIP bombs.
- **Session Isolation:** Browser sessions use a 128-bit Web Crypto `X-Session-Id` token (missing/malformed headers return HTTP `400`; no shared default bucket; reset rotates the ID). **Note:** `X-Session-Id` is a bearer-style isolation token for the demo workflow, not full user authentication.
- **SSRF Protection (`email_finder/finder.py`):** Blocks private/loopback/link-local/CGNAT IPv4, IPv6 loopback/ULA/link-local, IPv4-mapped IPv6, IPv4-compatible IPv6 (`::/96`), NAT64 (`64:ff9b::/96`), Teredo/6to4, octal/hex/integer IPv4 forms, non-80/443 ports, and env proxies; resolves DNS and pins TCP connections directly to validated public IPs via `_SafePublicNetworkBackend`; disables auto-redirects (`follow_redirects=False`) with max 3 same-domain redirects and 512 KB response caps.
- **HTTP Headers, CORS & Abuse Guards:** Enforces `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, `Cache-Control: no-store` on `/api/*`, strict SPA `Content-Security-Policy` (`default-src 'self'`, `script-src 'self'`, `form-action 'self'`), restricted `CORS_ORIGINS` (wildcards stripped), 1 MB JSON body caps, and CSV formula-injection neutralization (`'=` / `'+` / `'-` / `'@`).
- **Non-Root Container Runtime:** Runs as `UID 1000` (`user`) with writable `/app/data`.

---

## 10. Installation and Local Development

```bash
# 1. Clone and set up Python virtualenv
git clone https://github.com/avinashr925/FoundrPing.git
cd FoundrPing
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Validate dataset and initialize SQLite
python -m data_pipeline.validate
python -m data_pipeline.load_db

# 3. Install & build frontend
npm --prefix frontend ci
npm --prefix frontend run build

# 4. Run FastAPI (serves API + built React SPA)
uvicorn backend.main:app --reload --port 8000
```

Open **http://localhost:8000**. For hot-reload React development, run `npm --prefix frontend run dev` on **http://localhost:5173** (Vite proxies `/api` to `http://localhost:8000`).

---

## 11. Docker Setup

### Docker Compose (Full MiniLM Mode, Port 8000 → 7860)
```bash
docker compose up --build
```
Open **http://localhost:8000**.

### Direct Docker Build Modes
- **Lightweight TF-IDF mode (`~747 MB`, recommended for 512 MB RAM tiers):**
  ```bash
  docker build --build-arg INSTALL_MINILM=false -t foundrping:tfidf .
  docker run --rm --user 1000:1000 -p 8000:7860 foundrping:tfidf
  ```
- **Full MiniLM mode (`~2.42 GB`, bundles CPU PyTorch + `all-MiniLM-L6-v2`):**
  ```bash
  docker build --build-arg INSTALL_MINILM=true -t foundrping:full .
  docker run --rm --user 1000:1000 -p 8000:7860 foundrping:full
  ```

---

## 12. Render Deployment

FoundrPing is deployed on **Render** (`https://foundrping.onrender.com`) as a public Docker Web Service in the Singapore region on the Free plan (`PORT=10000`, `INSTALL_MINILM=false`, health check `/api/health`). Pushes to `main` automatically trigger a new Render build and deploy.

Full operational steps (build/runtime logs, troubleshooting, rollbacks, environment updates, and free-tier sleep caveats) are documented in **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)**.

---

## 13. Environment Variables

All environment variables are optional (see [.env.example](.env.example)):

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./data/foundrping.db` | SQLAlchemy database URL |
| `PORT` | `7860` (container) / `10000` (Render) | HTTP server listening port |
| `CORS_ORIGINS` | Local dev origins + `https://foundrping.onrender.com` | Comma-separated allowed origins (wildcard `*` rejected) |
| `OLLAMA_URL` / `OLLAMA_MODEL` | `""` / `qwen2.5:1.5b` | Optional local Ollama endpoint for LLM drafting |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM_EMAIL`, `SMTP_TEST_TO_EMAIL` | `""` / `587` | Optional personal SMTP preview (`Test send to myself` only) |
| `EMAIL_FINDER_ENABLE_SMTP_PROBE` | `false` | Optional port 25 catch-all probe (keep `false` on cloud hosts) |

---

## 14. API Documentation

Interactive OpenAPI/Swagger docs are available locally and on the deployed app at `/docs` (and `/openapi.json`). Core endpoints:

| Method & Path | Session Header | Purpose |
|---|---|---|
| `GET /api/health` | Optional | Service health, dataset counts, safe-send flags |
| `GET /api/profile/sample` | Optional | Return sample SWE student profile |
| `POST /api/profile/parse` | Optional | Upload `.pdf`/`.docx` CV (max 5 MB, in-memory) |
| `POST /api/profile/parse-text` | Optional | Parse pasted resume text |
| `GET /api/profile` | Required | Fetch confirmed session profile (`404` if unconfirmed) |
| `POST /api/profile/confirm` | Required | Save/confirm editable student profile |
| `DELETE /api/profile` | Required | Delete session profile, emails, and outreach items |
| `GET /api/filters` | Optional | Available sector, city, stage, and top stack filters |
| `GET /api/founders` | Optional | List/rank founders with filters, sorting, and pagination |
| `GET /api/founders/{founder_id}` | Optional | Detailed founder profile, citations, and score breakdown |
| `POST /api/emails/generate` | Required | Generate grounded cold-email drafts (max 20 per request) |
| `GET /api/emails` | Required | List drafted emails for session |
| `PUT /api/emails/{email_id}` | Required | Edit and re-validate email draft |
| `POST /api/emails/{email_id}/regenerate` | Required | Regenerate single email draft |
| `POST /api/emails/{email_id}/test-send` | Required | Send test preview to `SMTP_TEST_TO_EMAIL` only |
| `GET/POST /api/outreach`, `PATCH/DELETE /api/outreach/{id}` | Required | Session-scoped outreach CRUD |
| `GET /api/outreach/export.csv` | Required | Export session outreach tracker (formula-safe CSV) |
| `POST /api/email-finder/check` | Optional | Run SSRF-safe public page scan + DNS MX check |

---

## 15. Testing and CI/CD

```bash
# Backend unit, security, CV upload/ZIP-bomb, SSRF, and API tests (29 tests)
pytest -v

# Frontend TypeScript check, unit tests (7 tests), production build, and prod audit
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend audit --omit=dev

# Dataset validation
python -m data_pipeline.validate

# End-to-end smoke check against local or container URL
./scripts/smoke_e2e.sh http://127.0.0.1:8000
```

GitHub Actions (`.github/workflows/ci.yml`) runs two jobs on every push/PR to `main`:
1. `test-and-build`: Python 3.11 deps, `pip check`, `data_pipeline.validate`, `data_pipeline.load_db`, `pytest -v`, Node 20 `npm ci`, `npm audit --omit=dev`, `npm test`, and `npm run build`.
2. `docker-e2e`: Builds `Dockerfile` (`INSTALL_MINILM=false`), boots container with `--user 1000:1000`, verifies `id -u == 1000`, and runs `./scripts/smoke_e2e.sh`.

---

## 16. Known Limitations

- **Session Isolation vs. Full Auth:** `X-Session-Id` is a bearer-style client isolation token, not user authentication. Public multi-user hosting requires real auth (OAuth/JWT) and rate limiting.
- **Ephemeral Free-Tier Disk & Sleep:** Render Free instances sleep after inactivity (~30–60s cold start) and reset local SQLite on restart/redeploy. Export outreach via CSV or configure a managed PostgreSQL `DATABASE_URL`.
- **TF-IDF Mode on 512 MB Free Tier:** Production runs `INSTALL_MINILM=false` (`tfidf-fallback`) to stay within Render Free RAM; dense MiniLM embeddings require `INSTALL_MINILM=true` on >=2 GB RAM hosts.
- **Email Confidence Ceiling:** 19/20 sampled startup domains use Google Workspace and 1/20 uses Microsoft 365 (`docs/EMAIL_SAMPLE_RESULTS.md`), which often act as catch-alls; `pattern+MX-ok` confirms domain MX acceptance, not individual mailbox existence.
- **Dev-Only Frontend Advisories:** `npm audit --omit=dev` reports `0` production vulnerabilities; `npm audit` reports 2 dev-only advisories (`esbuild <=0.24.2`, `vite <=6.4.3`) whose fix requires a breaking upgrade to `vite@8.x`.
- **TestClient Warning:** `Starlette 1.10` emits a test-only `httpx2` deprecation warning in `pytest` while pinning `httpx>=0.28.1,<0.30.0` for `_SafePublicTransport` SSRF IP pinning.

---

## 17. Future Improvements

See [docs/BEYOND.md](docs/BEYOND.md) for the production scaling architecture:
- Managed PostgreSQL + `pgvector` for persistent storage and pre-computed startup embeddings.
- Real user authentication, per-IP/per-user rate limiting, and Redis/ARQ background jobs for MX/link verification.
- Per-user OAuth mail integration with strict daily sending caps (`10–15/day`), bounce-rate circuit breakers (`>2%`), and DPDP Act (2023) opt-out suppression.

---

## 18. Project Structure

```text
FoundrPing/
├── backend/
│   ├── config/matching_weights.yaml
│   ├── data/skills_taxonomy.json
│   ├── scripts/eval_matching.py
│   ├── services/{cv_parser,email_generator,email_validator,mailer,matcher}.py
│   ├── {config,database,main,models,schemas}.py
├── data_pipeline/
│   ├── {curate_seed,enrich_patches,load_db,validate,verify_sources,write_verification_log}.py
│   ├── seed_startups.csv & seed_founders.csv
├── email_finder/
│   └── {__init__,__main__,finder}.py
├── frontend/
│   ├── src/{App,api,main,session,types}.ts(x)
│   ├── src/components/{FounderDrawer,Step1Profile,Step2People,Step3Emails,Step4Tracker}.tsx
│   └── tests/{api,session}.test.mjs
├── docs/
│   └── {BEYOND,COMPLIANCE_CHECKLIST,DATA_REPORT,DECISIONS,DEPLOYMENT,EMAIL_COST,EMAIL_SAMPLE_RESULTS,MATCHING_EVAL,PLAN,VERIFICATION_LOG}.md
├── scripts/smoke_e2e.sh
├── tests/
├── .github/workflows/ci.yml
├── Dockerfile & docker-compose.yml
└── METHODOLOGY.md, REVIEW_ME.md, SUBMISSION_NOTES.md
```

---

## 19. Contribution Guidelines

1. Fork or branch from `main`; never commit secrets, `.env` files, or raw personal CVs.
2. Preserve grounded-only matching/email guarantees and safe-send restrictions (never enable automated founder emailing).
3. Add tests for security or business-logic changes and verify locally before opening a pull request:
   - `python -m data_pipeline.validate`
   - `pytest -v`
   - `npm --prefix frontend test && npm --prefix frontend run build`
4. Keep pushes to `main` clean—commits merged to `main` trigger GitHub Actions CI and Render auto-deployment.

---

## 20. License

No `LICENSE` file is currently included in this repository. Unless an explicit open-source license (such as MIT) is added by the repository owner, standard copyright applies and the codebase is provided for portfolio review and educational evaluation.
