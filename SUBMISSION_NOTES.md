# Submission Notes & Interview Walkthrough (`SUBMISSION_NOTES.md`)

---

## (a) Tally Form Note: Database + Founder-Email Approach (126 words — under 150-word limit)

I built a verified database of 82 Indian engineering-led startups and 135 founders across Seed to Series C in Bengaluru, Delhi NCR, Mumbai, Chennai, Pune, Hyderabad, and Remote. Every `verified=true` record required the startup's website to resolve (HTTP 2xx/3xx) AND the founder's name and role to appear verbatim on an opened public page (company About/Team, Y Combinator directory, Wikipedia, or investor portfolio) honoring `robots.txt`—pruning 32 unconfirmable startups and keeping unknown colleges/histories null.

Real sending to founders is permanently disabled. My `email_finder` runs a cheapest-first ladder: domain resolution, `robots.txt`-compliant public page scan, prior-ranked pattern generation (`first@`, `first.last@`), role/disposable filtering, and live DNS MX lookup via `dnspython` (SMTP probing stays off). Candidates are honestly labeled `verified-public`, `pattern+MX-ok`, or `unverified` so students never mistake domain guesses for confirmed inboxes.

---

## (b) Tally Form Links & Readiness Checklist
- **GitHub Repository Link:** `https://github.com/avinashr925/FoundrPing`
- **Hosted Application URL:** `https://foundrping.onrender.com` *(Render Docker Web Service, Singapore, Free plan; Health: `https://foundrping.onrender.com/api/health`)*
- **Methodology Link (GitHub):** `https://github.com/avinashr925/FoundrPing/blob/main/METHODOLOGY.md` *(Google Docs copy not created; paste `METHODOLOGY.md` into Google Docs with Viewer sharing if a separate Google Docs URL is required)*
- [x] GitHub repository live & clean (`0` committed secrets, `.env.example` present, CI workflow passing)
- [x] Added approximately 24 hours of self-reported development estimates, personal technical decisions, honest AI-use disclosure, and Docker/SQLite `UID 1000` debugging lesson to `METHODOLOGY.md`
- [ ] Optional: paste `METHODOLOGY.md` into a Google Doc with `Anyone with the link — Viewer` sharing if a Google Docs URL is needed
- [x] `<150-word` database + founder-email summary verified in section `(a)` (**126 words**)
- [x] `REVIEW_ME.md` shows `0` unresolved `verified=false` rows (all `82` startups / `135` founders verified in `docs/VERIFICATION_LOG.md`)
- [x] Live production deployment verified end-to-end at `https://foundrping.onrender.com` and in local non-root UID 1000 Docker containers (`foundrping:tfidf` and `foundrping:full`)

---

## (c) 3-Minute Walkthrough Script & Likely Interview Q&A

### 3-Minute Demo Script
1. **0:00–0:30 — Context & Constraints:** "I built **FoundrPing**, a cold-outreach tool for SWE students targeting Indian startups—built with zero paid APIs, no API keys required, and real founder sending permanently disabled. Everything runs inside one non-root (UID 1000) FastAPI + React Docker container."
2. **0:30–1:10 — Step 1 (Background & Fact Review):** "Students can upload a PDF/DOCX CV (parsed in memory via `pypdf`/`python-docx` against a 319-skill taxonomy) or click **Try with sample profile**. Crucially, nothing enters matching or emails until the user confirms the editable *'Is this right?'* review card."
3. **1:10–1:55 — Step 2 (Matching & Founder Profile):** "The backend ranks 82 verified startups (135 founders, every one confirmed on an opened public page logged in `docs/VERIFICATION_LOG.md`) using `scikit-learn` bigram TF-IDF on the 512 MB Render Free deployment (with optional `all-MiniLM-L6-v2` CPU embeddings when built with `INSTALL_MINILM=true`), stack overlap, warm paths, role fit, and startup quality. Clicking any founder shows exact citation URLs, honest `'Not found on public pages'` empty states, a referral readiness checklist, and live DNS MX email checks."
4. **1:55–2:30 — Step 3 (Grounded Email Engine):** "Selecting top founders drafts 90–130 word emails via a deterministic template-and-facts engine (plus optional local Ollama). Every draft passes `email_validator.py` (subject <8 words, max 1 ask, zero flattery/spam, strict entity grounding), surfaced via **Facts used** chips, with SMTP self-preview, `mailto:`, and Copy."
5. **2:30–3:00 — Step 4 (Tracker & Honesty):** "Finally, the Outreach Tracker manages statuses, notes, 5–7 day follow-up bumps, and CSV export—backed by 29 `pytest` tests + 7 frontend unit tests (covering missing/invalid session rejection, CSV injection escaping, connection-pinned SSRF/redirect guards, bounded CV & ZIP-bomb checks, and non-root SQLite writes), `smoke_e2e.sh` E2E verification, a 20-founder MX sample (`20/20 pattern+MX-ok`), and a 5-profile ranking sanity evaluation."

### Likely Interview Questions & Crisp Answers
1. **Why not use GPT/Gemini API for email generation?**
   - Hard constraint forbids paid APIs/keys, and free-tier Render CPU instances (512 MB RAM) cannot interactively run large local LLMs fast enough. Deterministic template-and-facts + strict entity grounding gives sub-50ms latency, zero hallucinations, and still supports optional local Ollama behind the exact same validator.
2. **Why does `email_finder` label most results `pattern+MX-ok` instead of verified?**
   - In our 20-founder live test, 19/20 startups use Google Workspace and 1/20 uses Microsoft 365. Both commonly act as catch-alls or throttle port 25 `RCPT TO` probes, and cloud hosts block port 25 anyway. Pretending a guessed pattern is "verified" causes hard bounces that hurt student Gmail domains.
3. **Why 82 startups instead of scraping hundreds from LinkedIn?**
   - Scraping LinkedIn violates ToS. Every one of our 82 startups / 135 founders has an HTTP 2xx/3xx website AND a cited HTTP 200 public page confirming the founder's exact name and role (`docs/VERIFICATION_LOG.md`), and I explicitly pruned 32 startups whose pages blocked checks (403/429) or hid names behind client-side JS.
4. **How did you make container SQLite writes reliable on Render / free-tier Docker hosts?**
   - Render and other PaaS Docker hosts often execute containers as non-root (`UID 1000` `user`), which broke root-owned SQLite DBs with `readonly database` errors until fixed in `Dockerfile` and verified under `docker run --user 1000:1000`. FastAPI re-seeds SQLite on boot (`lifespan`) and keys session state by `X-Session-Id` with CSV export.
