# Architecture & Product Decisions Log (`docs/DECISIONS.md`)

This document records key engineering, data, and product trade-offs made while building **FoundrPing** on zero budget.

---

## 1. Product Name & Identity
- **Decision:** Name the application **FoundrPing** with a clean, custom editorial-tech UI (indigo/emerald/amber accents, light & dark modes).
- **Why:** Hard constraint forbids copying `mpped.com` branding or assets. Naming it FoundrPing highlights its purpose (targeted, respectful founder outreach for engineering students in India).

## 2. Backend & Runtime Stack
- **Decision:** Python 3.11+ (in Docker) / FastAPI / SQLite via SQLAlchemy / Pydantic v2.
- **Alternatives Considered:** Node/Express + Prisma, or Django + Postgres.
- **Why:** Python gives direct access to PDF/DOCX parsing (`pypdf`, `python-docx`), `scikit-learn`, `sentence-transformers`, and `dnspython` in one lightweight process without needing an external database server or paid managed Postgres. SQLite runs in-process and fits comfortably inside Hugging Face Spaces' free 16GB RAM / 2 vCPU container.

## 3. Embeddings & Matching Fallback Strategy
- **Decision:** Primary semantic scorer uses `sentence-transformers` (`all-MiniLM-L6-v2`), with automatic fallback to `scikit-learn` TF-IDF cosine similarity if `torch`/`sentence-transformers` is unavailable or fails to load (for example, in minimal environments or newer Python runtimes without prebuilt `torch` wheels).
- **Alternatives Considered:** Calling an OpenAI/Gemini embeddings API (rejected: violates zero-paid-APIs / no-keys constraint) or relying solely on keyword matching (rejected: misses semantic links like "distributed KV store" <-> "systems/infra").
- **Why:** Dual-mode scorer guarantees the app boots quickly and works everywhere with zero keys while still leveraging dense embeddings when available.

## 4. Email Generation: Grounded Template-and-Facts Engine First, Optional Ollama Second
- **Decision:** Build a deterministic, slot-based template-and-facts generator as the default engine, paired with a strict post-generation **Grounding & Quality Validator**. Optionally support a local Ollama model (`OLLAMA_URL`, e.g. `qwen2.5:1.5b`) that must pass the exact same validator.
- **Alternatives Considered:** Requiring an LLM for every email (rejected: Hugging Face free CPU cannot run an interactive 3B+ LLM alongside FastAPI fast enough, and free hosted LLM APIs require keys).
- **Why:** Guarantees sub-50ms email generation, grounded facts by construction (paired with post-generation validation), predictable 90–130 word length, and full offline functionality, while demonstrating how an open-weight local LLM plugs into the same grounding guardrail.

## 5. Safe Sending & Privacy Guardrails
- **Decision:** Never send email to real founders. Offer three safe actions:
  1. **Test send to myself** via user-configured SMTP env vars (disabled gracefully by default).
  2. **Open in mail client** (`mailto:` URL with pre-filled subject/body).
  3. **Copy email** to clipboard.
- **Privacy:** Uploaded CVs are parsed in memory and never written permanently to disk; profile and outreach state are scoped by an ephemeral browser `X-Session-Id` stored in SQLite (with an honest notice that HF Spaces container storage resets on restart).

## 6. Startup & Founder Database Curation Strategy
- **Decision:** Curate a verified seed dataset of Indian startups and founders in `data_pipeline/seed_startups.csv` and `data_pipeline/seed_founders.csv` using only publicly verifiable sources (official company websites/About pages, Y Combinator public company directory, Wikipedia, official GitHub organizations, and public funding press releases) collected manually/with polite URL checks, rather than scraping LinkedIn or Crunchbase.
- **Alternatives Considered:** Scraping LinkedIn/Crunchbase/Wellfound (rejected: violates ToS/`robots.txt` and causes fragile/blocked scrapers).
- **Why:** Honesty, ToS compliance, and verifiability beat raw row count. Unknown fields (like unverified personal emails or undisclosed funding stages) are stored as `null`, every record carries `source_urls` and `verified`, and uncertain items are flagged in `REVIEW_ME.md`.

## 7. Email Finder & Verification Ladder
- **Decision:** Implement a cheap-first verification ladder (`syntax -> MX lookup via dnspython -> disposable/role filter -> catch-all heuristic -> optional rate-limited SMTP RCPT TO default OFF`) and explicitly label every email candidate as `verified-public`, `pattern+MX-ok`, or `unverified`.
- **Why:** Port 25 is blocked on most cloud/residential networks and Google Workspace/M365 frequently act as catch-alls or throttle probes, which hurts sender IP reputation. Pretending a guessed pattern is "verified" is misleading; surfacing honest confidence scores is defensible engineering.

## 8. Single-Container Deployment (FastAPI serving Vite React Build)
- **Decision:** Build the React + Vite + TypeScript + Tailwind frontend into static assets (`frontend/dist`) and mount it inside FastAPI (`app.mount("/", StaticFiles(...))`).
- **Alternatives Considered:** Separate Vercel frontend + Render backend (rejected: cold starts, CORS complexity, two deployment targets for reviewers).
- **Why:** One Docker container (`PORT=10000` on Render, `7860` container default, `8000` locally) means reviewers run one command (`docker compose up` or `uvicorn`) or visit `https://foundrping.onrender.com` with zero CORS issues.

## 9. Non-Root UID 1000 Runtime & Dual ML / TF-IDF Build Modes
- **Decision:** Configure `Dockerfile` to run as UID/GID `1000` (`chown -R 1000:1000 /app /home/user` and `chmod -R a+rwX /app/data`), supporting both `INSTALL_MINILM=true` (`2.42 GB` image with CPU-only PyTorch + pre-cached `all-MiniLM-L6-v2`) and `INSTALL_MINILM=false` (`747 MB` TF-IDF-only build, active on the 512 MB Render Free deployment at `https://foundrping.onrender.com`).
- **Why:** PaaS Docker runtimes execute containers as non-root UID 1000; building SQLite solely as root causes `readonly database` errors on profile/tracker writes. Separating `INSTALL_MINILM` lets 512 MB free-tier hosts boot in TF-IDF mode while >=2 GB hosts use dense embeddings offline at request time.

## 10. Strict Public-Page Verification & Pruning Standard
- **Decision:** Require `verified=true` records to have BOTH an HTTP 2xx/3xx resolving company domain AND an opened HTTP 200 public page confirming the founder's exact name and role (`docs/VERIFICATION_LOG.md`), and strip any `education`/`past_companies` claims absent from cited pages. Pruned 32 unconfirmable startups (bot-blocked 403/429 or JS-SPA sites without static public founder listings) and 12 unconfirmed/misattributed founder rows, bringing the final dataset from 114/185 to **82 verified startups and 135 verified founders**.
- **Why:** A smaller, 100%-verifiable database beats padded or unverified rows in credibility and prevents the email generator from ever referencing an uncited fact.

## 11. Connection-Pinned SSRF Protection & Dependency Pinning
- **Decision:** Subclass `httpx.HTTPTransport` (`_SafePublicTransport`) passing a custom `_SafePublicNetworkBackend(httpcore.SyncBackend)` directly into `httpcore.ConnectionPool(..., network_backend=...)`, disable automatic redirects (`follow_redirects=False`), follow up to 3 same-domain redirects manually, pin `httpx>=0.28.1,<0.30.0` and `httpcore>=1.0.7,<1.1.0` in `requirements.txt`, and retain `vite` 5 dev tooling (0 prod npm vulnerabilities on `npm audit --omit=dev`; avoiding breaking Vite 8 upgrade).
- **Why:** Prevents DNS rebinding / TOCTOU and redirect-based SSRF deterministically at socket connect time without breaking Node 20 container builds. Starlette 1.10 emits a test-only `httpx2` warning in `TestClient`; migrating TestClient awaits Starlette/httpx2 stabilization.

## 12. Strict Session Header Requirement (No Shared Default Session)
- **Decision:** Remove `"default-session"` fallback in `_get_session_id` so missing/invalid `X-Session-Id` returns HTTP `400` on all profile/email/outreach endpoints, require Web Crypto (`getRandomValues` / `randomUUID`) in `frontend/src/session.ts` with fail-closed error handling, and rotate session IDs on reset.
- **Why:** Prevents unauthenticated requests without `X-Session-Id` from sharing a single global session bucket. Still documented honestly as demo session isolation (not full user auth).

## 13. Bounded Chunked CV Ingestion & DOCX ZIP-Bomb Protection
- **Decision:** Read uploaded CV files in 64 KB chunks in `backend/main.py` (aborting immediately once `> 5 MB`), validate PDF headers/EOF markers/encryption/page limits, and verify DOCX ZIP structure (`[Content_Types].xml`, `word/document.xml`), entry counts (`<= 500`), and streaming uncompressed sizes (`<= 20 MB` total, `<= 10 MB` per entry) in `backend/services/cv_parser.py` before invoking `python-docx`.
- **Why:** Prevents oversized uploads or compressed DOCX ZIP bombs from exhausting container memory before rejection.
