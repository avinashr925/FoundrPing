# Methodology — FoundrPing

## Approach

When I read the prompt, I realized the hardest part of a cold-email tool for students isn't generating pretty prose—it's earning trust. On zero budget, an AI tool can easily hallucinate a founder's college, invent a startup's tech stack, or blast unverified email guesses that ruin a student's Gmail reputation.

So I designed FoundrPing around three principles:
1. Grounded facts only: nothing enters a match reason or cold email unless it traces back to a confirmed field in the student's profile or a verified record in our startup database.
2. Honest uncertainty: unknown fields stay null, unconfirmed records are removed or clearly badged as unverified, and email guesses are explicitly labeled `pattern+MX-ok` rather than pretending they are confirmed mailboxes.
3. Safe-send by default: real email sending to founders is disabled in code. The product helps a student prepare thoughtful, single-ask emails and send them intentionally through their own mail client.

I built the system milestone by milestone: database schema and verification pipeline, CV parser, explainable ranker, grounded email generator and validator, session tracker, email finder CLI/API, React frontend, and Docker/pytest/E2E checks.

## Data sourcing

Instead of scraping LinkedIn or Crunchbase against their terms of service, I curated and strictly audited a dataset of **82 verified Indian startups** and **135 verified founders** across Seed (10), Series A (26), Series B (28), and Series C (18), spanning Bengaluru (55), Delhi NCR (7), Mumbai (6), Chennai (6), Pune (4), Hyderabad (3), and Remote (1). Every startup targets "engineering-led student fit": interesting technical systems problems, clear stack relevance, and active hiring or product traction.

I adopted a strict verification standard (`docs/DATA_REPORT.md` and `docs/VERIFICATION_LOG.md`): a record is `verified=true` ONLY if (1) the startup's own website resolves (HTTP 2xx/3xx), and (2) the founder's exact **name AND role** appear on an opened HTTP 200 public page (`About`/`Team`/`Company`, Y Combinator company page, Wikipedia, or official investor portfolio page) fetched politely while respecting `robots.txt`. Every verified record stores the supporting URL(s) in `source_urls` and `last_verified_at` (`2026-12-06`).

Because automated verification is my standard for credibility, I pruned **32 startups** that could not pass HTTP 200 static confirmation (`6` placeholder/ConnectError domains, `2` WAF/rate-limited HTTP 403/429 blocks on Sprinto and DevRev, and `24` JS-SPA/marketing sites without crawlable static founder-role text) plus **12 misattributed or unconfirmed secondary founder rows**. Likewise, `education` (`25/135`) and `past_companies` (`32/135`) are populated ONLY when verified verbatim on an opened cited URL; `founded_year` stays null for 71/82 startups, and `public_profile_url` stays `0/135` rather than guessing LinkedIn slugs.

For reproducibility, `data_pipeline/validate.py --check-links` checks schemas, duplicate domains/names, and live URL reachability (81/82 sites returned HTTP 2xx/3xx cleanly; Scapia returned HTTP 403 to the `FoundrPingLinkChecker` user agent after resolving 200 to standard UA in `verify_sources.py`).

## Email-finding method

I built a standalone `email_finder` module (CLI + API) using a cheapest-first verification ladder:
1. Domain resolution from the startup's website.
2. Polite public-page check (`/`, `/contact`, `/about`) honoring `robots.txt` to catch any publicly listed email.
3. Pattern generation ordered by startup prior likelihood (`first@`, `first.last@`, `firstlast@`, `f.last@`, `first_last@`, `flast@`).
4. Syntax regex validation and a disposable/role filter (separating `info@`, `privacy@`, `help@`, `partners@` from personal founder candidates).
5. Live DNS MX lookup via `dnspython`, classifying the mail provider (Google Workspace, Microsoft 365, Zoho, etc.).
6. Optional rate-limited SMTP `RCPT TO` catch-all probe, kept OFF by default because cloud hosts block port 25, Workspace/M365 often accept or throttle probes, and probing hurts IP reputation.

Candidate emails are classified strictly into three tiers so students never mistake domain pattern guesses for confirmed inboxes:
- `verified-public`: the exact personal founder address appeared publicly on the startup's own website.
- `pattern+MX-ok`: a candidate email pattern was generated and live DNS MX confirms the domain accepts mail, while the individual mailbox remains unconfirmed.
- `unverified`: missing MX confirmation, unresolvable domain, or non-company directory domain.

Running the pipeline on 20 verified founders (`docs/EMAIL_SAMPLE_RESULTS.md`) without sending any emails produced:
- 20/20 `pattern+MX-ok` (19 Google Workspace, 1 Microsoft 365)
- 0/20 `verified-public` personal founder emails (public pages only listed role addresses such as `privacy@clueso.io`, `partners@neysa.ai`, `enterprise@murf.ai`, and `help@spotdraft.com`, which the role filter properly ignored)
- 0/20 `unverified`

In `docs/EMAIL_COST.md`, the hit-rate and catch-all ranges shown for 1,000 founders are explicit planning assumptions—not empirical delivery rates—so readers clearly distinguish observed MX checks from hypothetical mailbox verification yields.

## Matching and personalisation

Ranking weights live in `backend/config/matching_weights.yaml` so they can be tuned without changing Python code:
- Semantic similarity (32%): cosine similarity between student profile text and founder/startup text. The live Render Free deployment (`INSTALL_MINILM=false`, 512 MB RAM) and local Python 3.14 environments use the automatic `scikit-learn` bigram TF-IDF fallback (`tfidf-fallback`), while full Docker builds (`INSTALL_MINILM=true`, `~2.42 GB`) bundle CPU-only PyTorch and `sentence-transformers` (`all-MiniLM-L6-v2`, `Scorer backend: minilm-l6-v2`).
- Skill and stack overlap (28%): normalized match between extracted CV/project skills and startup `stack_tags`.
- Warm path overlap (16%): shared college/alma mater (45% of warm subscore), preferred city/remote alignment (30%), and sector-interest match (25%).
- Role fit (14%): overlap between student target roles and startup hiring roles.
- Startup quality signals (10%): verified flag, engineering-led indicator, public hiring URL, and traction signal.

Evaluating the ranker across five synthetic student profiles (`docs/MATCHING_EVAL.md`) surfaced domain-relevant founders cleanly (top-3 highlights):
- Backend/Systems (BITS Pilani, Go/ClickHouse/K8s): SigNoz (70.8), Factors.ai (60.2), Atlan (58.3).
- ML/AI (IIT Madras, PyTorch/Speech/CV): Sarvam AI with IIT Madras alma mater boost (76.2), Qure.ai (69.9), Smallest.ai (67.8).
- Frontend/Product (DTU, React/TS/Extensions): Requestly (68.6), Toddle (67.5), Zeda.io (60.7).

For personalisation, I built a deterministic template-and-facts generator (`friendly`, `formal`, `concise` tones) plus an optional local Ollama hook (`OLLAMA_URL`). Every draft passes through `email_validator.py`, enforcing subject under 8 words, 90–130 word target, maximum one clear ask, zero banned flattery/spam phrases, no unverified "I've been using your product" claims, and an entity grounding check verifying that every proper noun traces back to confirmed student or founder/startup facts.

## Tools and AI used

I used Antigravity as an AI coding assistant throughout development. It helped accelerate implementation, including FastAPI endpoint wiring, React and Tailwind UI scaffolding, test writing and expansion, debugging, public-page verification scripts, and documentation improvements.

However, I reviewed the generated changes, tested the application, made decisions about the product requirements and technical trade-offs, and iterated on the implementation when problems appeared. I treated AI as a development assistant rather than relying on it to make every engineering decision.

- **Product requirements and priorities:** Driven by me.
- **Architecture and trade-off decisions:** Driven by me, with AI-assisted exploration where appropriate.
- **Implementation:** A combination of my work and AI-assisted coding (using Python, FastAPI, React, Vite, SQLite, PyTorch/MiniLM, scikit-learn, dnspython, pytest, and Docker).
- **Testing and debugging:** Iterative work involving code review, execution, investigation, and fixes—such as tightening `email_validator.py` entity grounding, removing silent sample-profile fallbacks, adding CSV formula-injection and SSRF guards, and auditing all founder/startup records (`82` verified startups, `135` verified founders) against opened HTTP 200 public pages.

### Personal Contribution and Development Experience

I spent approximately **24 hours** planning, developing, testing, debugging, deploying, and documenting FoundrPing. The time was distributed across understanding the problem, verifying startup and founder data, implementing the backend and frontend, developing the matching and email-generation workflows, and preparing the application for deployment.

*(Self-reported estimates, not automatically tracked time logs:)*

| Activity | Estimated hours |
|---|---:|
| Planning and architecture | 2 hours |
| Dataset research and founder verification | 4 hours |
| Backend and database development | 5 hours |
| Frontend development | 4 hours |
| Matching and email-generation implementation | 3 hours |
| Debugging, testing and security improvements | 4 hours |
| Deployment and documentation | 2 hours |
| **Total** | **24 hours** |

#### Key Decisions I Personally Drove

1. **Verified information over dataset size:** I decided to prioritize verified founder and startup information rather than collecting a large number of potentially inaccurate records.
2. **Explainable matching:** I wanted the application to explain why a founder was recommended rather than simply displaying a matching score.
3. **Honest email confidence:** I decided to distinguish between publicly verified founder emails and generated email-pattern guesses. I did not want users to mistake a guessed email address for a confirmed inbox.
4. **Safe email workflow:** I decided to keep real email sending to founders disabled. The application helps students prepare personalized emails and send them intentionally through their own mail clients.
5. **Free hosting trade-offs:** I considered the memory limitations of Render Free and used TF-IDF as a lightweight fallback instead of requiring the larger MiniLM model in the production environment.
6. **Student-first workflow:** I wanted the platform to combine CV review, founder discovery, personalized email drafting, and outreach tracking in one simple workflow.

#### Engineering & Debugging Lesson

One important lesson I learned was that an application working on my local machine does not guarantee that it will work in a deployment environment. During deployment, I encountered SQLite write-permission issues because the Docker container was running as a non-root user. Initially, the application worked locally, but the deployment environment exposed a problem I had not considered. I investigated the container permissions, updated the Docker configuration (`chown` / permissions for `/app/data` under `UID 1000`), and added `tests/test_nonroot_writes.py` along with the E2E smoke test (`scripts/smoke_e2e.sh`) to verify that the application could write to SQLite as `UID 1000`. This taught me to test applications under deployment-like conditions instead of relying only on local testing.

## Tech stack and architecture

- Backend: Python 3.11 (Docker), FastAPI, SQLAlchemy + SQLite, Pydantic v2.
- CV Parsing: `pypdf` and `python-docx` running purely in memory (5 MB cap, `.pdf`/`.docx` only) with regex section detection and a curated 319-skill taxonomy with aliases.
- Matching & Email Finder: CPU-only PyTorch + `sentence-transformers` (`all-MiniLM-L6-v2` default in Docker) with `scikit-learn` TF-IDF fallback, `dnspython` for DNS MX lookups, `httpx` + `urllib.robotparser` for polite page checks.
- Frontend: React 18, Vite, TypeScript, Tailwind CSS, `lucide-react`, built into `frontend/dist` and served by FastAPI as one container on `PORT=10000` (Render production at `https://foundrping.onrender.com`), `7860` (container default), or `8000` locally.
- Tests & CI: 29 `pytest` unit, security/session-isolation, connection-pinned SSRF, CV upload/ZIP-bomb, and API smoke tests, 7 frontend Node unit tests (`npm --prefix frontend test`), plus `scripts/smoke_e2e.sh` end-to-end verification and GitHub Actions Python + Frontend + Docker UID 1000 CI workflow (`.github/workflows/ci.yml`).
- HTTP client stability: `requirements.txt` pins `httpx>=0.28.1,<0.30.0` and `httpcore>=1.0.7,<1.1.0` so `_SafePublicTransport` uses `httpcore.ConnectionPool(..., network_backend=...)` safely (`Starlette 1.10` emits a test-only `httpx2` warning in `TestClient`).

## Costs

Current build & runtime cost:
- Direct dollar cost to build, host (Render Free Docker Web Service at `https://foundrping.onrender.com`), and run: **$0** (zero paid APIs, zero API keys required).
- Optional user-brought add-ons (`OLLAMA_URL`, personal preview `SMTP_*` env vars) remain off by default.

Cost at scale (~10,000 active students/month, rough order-of-magnitude assumptions):
- Assumptions: ~10,000 monthly active students, average 3 ranking queries and 20 generated cold-email drafts/student/month (~200,000 drafts/month, <400 words/draft), startup corpus (~1,000–2,000 startups) pre-embedded once on update, profile embeddings computed once per student upload. Check current vendor pricing before budgeting.
- Hosting & Database (Backend + Postgres + `pgvector`): **~\$75–\$250/month** *(check current pricing)* for 2–4 small app containers + managed Postgres with `pgvector` and automated backups (~10–20 GB storage).
- Embeddings & LLM Inference: Startup & student `MiniLM` vectors are tiny (<10k queries/day CPU) — **~\$20–\$50/month** self-hosted on CPU instances *(or pennies via hosted embedding APIs, check current pricing)*. For email drafting: keeping deterministic templates costs **\$0** extra; upgrading all 200k drafts/month to an LLM ranges from **~\$40–\$150/month** on a small quantized open-weights GPU node (`qwen2.5:3b`/`llama3.2`) down to roughly similar order-of-magnitude spend on low-cost hosted mini models *(check current pricing)*.
- Email Verification Credits (if added beyond free DNS MX): At ~1,000 new startup/founder checks/month (~3 candidate patterns each = 3,000 checks), verification APIs run **~\$10–\$50/month** *(check current pricing)* and still return catch-all/unknown for most Google Workspace domains.
- Sending Infrastructure & Monitoring: Using per-user OAuth Gmail/Outlook sending pushes delivery onto the student's own quota (no bulk ESP domain cost; **\$0** relay fee, though Google OAuth CASA security audit is a major one-time compliance cost if requesting restricted Gmail scopes — check current Google Workspace verification fees). If app-managed transactional relays, custom sending subdomains, warm-up pools, and managed error/log monitoring (e.g., Sentry/metrics) were used instead, budget **~\$50–\$150/month** *(check current pricing)*.
- Combined rough production baseline at 10,000 users (templates/CPU MiniLM + OAuth/client send): **~\$100–\$350/month** excluding optional paid enrichment APIs and OAuth audit costs *(check current pricing)*.

## Limitations and trade-offs

- Recall vs. verification precision: Pruning 32 startups whose websites blocked bots (403/429) or rendered founder names solely inside client-side JavaScript shrank the dataset from 114 to 82, trading breadth for zero-hallucination evidence (`100%` of retained records verifiable via `docs/VERIFICATION_LOG.md`).
- Container footprint for MiniLM vs. TF-IDF: Bundling CPU PyTorch + `all-MiniLM-L6-v2` increases the Docker image from `747 MB` (`INSTALL_MINILM=false`, `tfidf-fallback`) to `2.42 GB` (`INSTALL_MINILM=true`), exceeding the 512 MB RAM ceiling of Render Free instances. Deploying Render Free with `INSTALL_MINILM=false` keeps the live service fast and within free-tier memory, while `INSTALL_MINILM=true` works on >=2 GB RAM hosts.
- Ephemeral storage on free containers: Free-tier container disks reset on restart. FastAPI automatically re-seeds the 82 startups / 135 founders on boot, while user session profiles and tracker rows only persist during uptime unless backed by Postgres or exported via CSV. Also note `X-Session-Id` is a bearer-style random token for workflow isolation rather than full user authentication; public multi-user production deployments should add auth and rate limiting.
- Email confidence ceiling: Because 19/20 sampled domains use Google Workspace and 1/20 uses Microsoft 365, `pattern+MX-ok` only confirms the domain accepts mail, not that an individual founder inbox won't bounce.

## Beyond the product

Inside FoundrPing today, I included three differentiating student-first features: Warm Path Hints (alma mater, city alignment, and open-source contribution entry points), an interactive Referral Readiness Checklist inside the founder profile drawer, and a 5–7 day Follow-Up Scheduler suggesting a polite single-ask bump template for stale `Sent` entries.

If taken to production (`docs/BEYOND.md`), the roadmap moves to Postgres + `pgvector`, Redis/ARQ background jobs, per-user OAuth Gmail sending with strict 10–15/day rate caps and automatic >2% bounce-rate circuit breakers, a hashed founder opt-out suppression list, and compliance with India's DPDP Act (2023) data minimization and one-click deletion rules.
