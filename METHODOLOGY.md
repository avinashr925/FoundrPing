# Methodology — FoundrPing

## Approach

When I read the prompt, I realized the hardest part of a cold-email tool for students isn't generating pretty prose—it's earning trust. On zero budget, an AI tool can easily hallucinate a founder's college, invent a startup's tech stack, or blast unverified email guesses that ruin a student's Gmail reputation.

So I designed FoundrPing around three principles:
1. Grounded facts only: nothing enters a match reason or cold email unless it traces back to a confirmed field in the student's profile or a cited record in our startup database.
2. Honest uncertainty: unknown fields stay null, unverified records are flagged and hidden by default, and email guesses are explicitly labeled as pattern+MX-ok rather than pretending they are confirmed.
3. Safe-send by default: real email sending to founders is disabled in code. The product helps a student prepare thoughtful, single-ask emails and send them intentionally through their own mail client.

I broke the build into nine milestones, starting with the database schema and curation pipeline, followed by CV parsing, the explainable matcher, the email generator and validator, the outreach tracker, the email-finder module, the React UI, and finally documentation and end-to-end tests.

## Data sourcing

Instead of scraping LinkedIn or Crunchbase against their terms of service, I curated a seed dataset of 114 Indian startups and 185 founders across Seed (21), Series A (38), Series B (35), and Series C (20) stages, spanning Bengaluru (73), Delhi NCR (14), Mumbai (8), Chennai (7), Pune (6), Hyderabad (5), and Remote (1). Every startup had to pass explicit "engineering-led student fit" criteria: interesting technical problem, clear stack relevance, and traction or hiring signals.

I sourced records from public company websites, Y Combinator's public company directory, Wikipedia, and public funding announcements, storing `source_urls` and a `verified` flag per row. Out of 114 startups, 107 are marked `verified=true` (179 of 185 founders). Seven startups and six founders where a domain, founder name, or India hub needed double-checking were deliberately flagged `verified=false` and logged in `REVIEW_ME.md`. I also refused to invent LinkedIn URLs (`public_profile_url` is 0/185 rather than guessed) or guess missing founding years (kept null for 100/114 startups).

To keep the database reproducible, `data_pipeline/validate.py` runs schema checks, duplicate domain/name detection, and a polite rate-limited HTTP check (0.25s delay, honoring `robots.txt`). On the live check, 109 of 114 startup URLs returned HTTP 2xx/3xx; the remaining five (WAF 403/429 blocks or timeouts) were automatically surfaced in `docs/DATA_REPORT.md` and `REVIEW_ME.md`.

## Email-finding method

I built a standalone `email_finder` module (CLI + API) using a cheapest-first verification ladder:
1. Domain resolution from the startup's website.
2. Polite public-page check (`/`, `/contact`, `/about`) honoring `robots.txt` to catch any publicly listed email.
3. Pattern generation ordered by startup prior likelihood (`first@`, `first.last@`, `firstlast@`, `f.last@`, `first_last@`, `flast@`).
4. Syntax regex validation and a disposable/role filter (separating `info@`, `privacy@`, `careers@` from personal founder candidates).
5. Live DNS MX lookup via `dnspython`, classifying the mail provider (Google Workspace, Microsoft 365, Zoho, etc.).
6. Optional rate-limited SMTP `RCPT TO` catch-all probe, kept OFF by default because cloud hosts block port 25, Workspace/M365 often accept or throttle probes, and probing hurts IP reputation.

Running the pipeline on 20 verified founders (`docs/EMAIL_SAMPLE_RESULTS.md`) without sending any emails produced:
- 19/20 `pattern+MX-ok` (16 Google Workspace, 1 Microsoft 365, 1 Zoho/Custom MX, 1 Enterprise Gateway)
- 1/20 `unverified` (`chat.olakrutrim.com` — a real-world reminder that subdomains often lack MX records)
- 0/20 `verified-public` personal founder emails (public pages only listed role addresses like `privacy@clueso.io` and `partners@neysa.ai`, which our role filter properly ignored).

For 1,000 founders (`docs/EMAIL_COST.md`), the in-house ladder costs near $0 (compute + DNS) versus ~$9–$45 for multi-pattern paid verification APIs or ~$30–$150+ for paid B2B enrichment seats, while making the catch-all ceiling explicit so students don't burn their Gmail domain with 20%+ hard-bounce blasts.

## Matching and personalisation

Ranking weights live in `backend/config/matching_weights.yaml` so they can be tuned without touching code:
- Semantic similarity (32%): cosine similarity between student profile text and founder/startup text. It loads `sentence-transformers` (`all-MiniLM-L6-v2`) when available and falls back automatically to `scikit-learn` bigram TF-IDF when running in minimal environments.
- Skill and stack overlap (28%): exact normalized match between extracted CV/project skills and startup `stack_tags`.
- Warm path overlap (16%): shared college/alma mater (45% of warm subscore), preferred city/remote alignment (30%), and sector-interest match (25%).
- Role fit (14%): overlap between student target roles and startup hiring roles.
- Startup quality signals (10%): verified status, engineering-led flag, public hiring URL, and traction signal.

I evaluated the ranker on three distinct student profiles in `docs/MATCHING_EVAL.md`:
- Backend/Systems (BITS Pilani, Go/ClickHouse/K8s) surfaced SigNoz (69.6), Factors.ai (60.1), and Setu (59.0).
- ML/AI (IIT Madras, PyTorch/Speech/CV) surfaced Sarvam AI with IIT Madras warm-path boost (76.3), Qure.ai (70.4), and GreyLabs AI (69.9).
- Frontend/Product (DTU, React/TS/Extensions) surfaced Requestly (68.5), Toddle (66.6), and ToolJet (65.2).

For personalisation, I built a deterministic template-and-facts generator (with `friendly`, `formal`, and `concise` tones) plus an optional local Ollama hook (`OLLAMA_URL`). Both pass through `email_validator.py`, which enforces: subject under 8 words, 90–130 word target, maximum one ask, zero banned flattery/spam phrases, no unverified "I've been using your product" claims, and an entity grounding check verifying that every proper noun in the draft traces back to the confirmed student profile or founder record.

## Tools and AI used

I used Antigravity (AI coding assistant) for accelerating boilerplate generation, scaffolding the React/Tailwind UI components, structuring pytest test cases, and organizing web-search verification batches for Indian startups.

The engineering and product decisions were mine: choosing a deterministic template-and-facts default over an external LLM API, designing the strict post-generation entity grounding validator, keeping `public_profile_url` and unknown founding years null rather than guessing, separating `verified=false` records into `REVIEW_ME.md`, designing the `X-Session-Id` ephemeral storage model for Hugging Face Spaces, and choosing a graceful TF-IDF fallback alongside `all-MiniLM-L6-v2` so the app runs reliably without heavy GPU/PyTorch dependencies on Python 3.14 or small containers.

## Tech stack and architecture

- Backend: Python, FastAPI, SQLAlchemy + SQLite, Pydantic v2.
- CV Parsing: `pypdf` and `python-docx` running completely in memory (5 MB upload cap, `.pdf`/`.docx` only), paired with regex section detection and a curated 319-skill taxonomy with alias normalization.
- Matching & Email Finder: `scikit-learn` TF-IDF + optional `sentence-transformers`, `dnspython` for DNS MX lookups, `httpx` + `urllib.robotparser` for polite link checks.
- Frontend: React 18, Vite, TypeScript, Tailwind CSS, `lucide-react`, built into `frontend/dist` and served directly by FastAPI as a single container on port 7860 (Hugging Face Spaces) or 8000 locally.
- Tests: 13 `pytest` unit and end-to-end API smoke tests covering parsing, matching, grounding validation, mocked MX logic, and the full 4-step workflow.

## Costs

- Development & hosting runtime cost: $0.
- Paid APIs or API keys required: 0.
- Optional extensions: if a user wants local LLM rewriting via Ollama (`qwen2.5:1.5b`) or self-preview SMTP test-sending, they bring their own local Ollama instance or personal SMTP credentials via `.env`.

## Limitations and trade-offs

- Template default vs. LLM creativity: Without Ollama enabled, emails are crisp and strictly grounded but share a clean structural rhythm across founders. I chose 100% factual safety and sub-50ms latency over creative LLM prose that risks hallucinating on free CPU tiers.
- TF-IDF fallback on Python 3.14 / minimal Docker builds: Prebuilt `torch` wheels for Python 3.14 were unavailable locally, and bundling `torch` + `sentence-transformers` balloons the Docker image by ~1.5 GB. Keeping `sentence-transformers` optional (`INSTALL_MINILM=true`) keeps the default container fast and lean while preserving the exact embedding interface.
- Ephemeral storage on Hugging Face Spaces: Free Spaces reset local disk on restart. FastAPI auto-reseeds the startup database on boot, while user session profiles and tracker rows live only for the container's uptime unless exported via CSV.
- Email confidence ceiling: Because 16/20 sampled domains use Google Workspace, `pattern+MX-ok` only proves the domain accepts mail, not that a specific founder mailbox won't bounce.

## Beyond the product

Inside the app today, I added three lightweight differentiators: Warm Path Hints (highlighting shared college, city, or open-source repo entry points), an interactive Referral Readiness Checklist in the founder profile drawer, and a 5–7 day Follow-Up Scheduler that suggests a polite bump template for stale `Sent` entries.

If I took this to production for thousands of students (detailed in `docs/BEYOND.md`), I would move embeddings to Postgres + `pgvector` with an async Redis/ARQ job queue, require per-user OAuth Gmail sending with strict 10–15/day caps and automatic bounce-rate circuit breakers (>2% pauses sending), add a hashed founder opt-out suppression list, and enforce India's DPDP Act (2023) data-minimization and one-click erasure rules.
