# Submission Notes & Interview Walkthrough (`SUBMISSION_NOTES.md`)

---

## (a) Tally Form Note: Database + Founder-Email Approach (134 words — under 150-word limit)

I curated a database of 114 Indian startups (107 verified, 7 flagged for manual review in `REVIEW_ME.md`) and 185 founders across Seed to Series C in Bengaluru, Delhi NCR, Mumbai, Hyderabad, Pune, Chennai, and Remote. Records come strictly from public company websites, Y Combinator's public directory, Wikipedia, and public funding news—never ToS-violating scrapers. Unknown fields stay null, and every record stores `source_urls` plus a `verified` flag.

For founder emails, real sending is permanently disabled. My `email_finder` module runs a cheapest-first ladder: domain resolution, polite `robots.txt`-compliant public page checks, prior-ranked pattern generation (`first@`, `first.last@`), syntax/role filtering, and live DNS MX checks via `dnspython` (SMTP `RCPT TO` probes stay off by default). Candidates are honestly labeled `verified-public`, `pattern+MX-ok`, or `unverified` so students never mistake domain guesses for confirmed inboxes.

---

## (b) Tally Form Readiness Checklist
- [ ] Hosted tool URL (Hugging Face Spaces Docker URL) OR GitHub repo URL with clear README
- [ ] GitHub repository link (verify no `.env` or secrets committed; `.env.example` present)
- [ ] `METHODOLOGY.md` pasted cleanly into Google Doc (with public link-sharing enabled if required)
- [ ] Paste the <150-word database + founder-email note from section (a)
- [ ] Quick manual spot-check of the 7 `verified=false` rows in `REVIEW_ME.md` (either verify or keep flagged)
- [ ] Verify end-to-end demo works in 1 click using **"Try with sample profile"**

---

## (c) 3-Minute Walkthrough Script & Likely Interview Q&A

### 3-Minute Demo Script
1. **0:00–0:30 — Context & Constraints:** "I built **FoundrPing**, a cold-outreach tool for SWE students targeting Indian startups—built with zero paid APIs, no API keys required, and real founder sending permanently disabled. Everything runs inside one FastAPI + React container."
2. **0:30–1:10 — Step 1 (Background & Fact Review):** "Students can upload a PDF/DOCX CV (parsed in memory via `pypdf`/`python-docx` against a 319-skill taxonomy) or click **Try with sample profile**. Crucially, nothing enters matching or emails until the user confirms the editable *'Is this right?'* review card."
3. **1:10–1:55 — Step 2 (Matching & Founder Profile):** "The backend ranks 107 verified Indian startups using configurable weights in `matching_weights.yaml`—blending semantic similarity (MiniLM with automatic TF-IDF fallback), stack overlap, warm paths (shared alma mater, city, open-source entry points), role fit, and startup quality. Clicking any founder shows source citations, common ground, a referral readiness checklist, and live DNS MX email checks labeled honestly as `pattern+MX-ok` vs `verified-public`."
4. **1:55–2:30 — Step 3 (Grounded Email Engine):** "Selecting top founders drafts 90–130 word emails via a deterministic template-and-facts engine (with optional local Ollama). Every draft passes `email_validator.py`, which enforces subject <8 words, max 1 ask, zero flattery/spam phrases, and checks that every capitalized entity traces back to profile or founder facts—surfaced via **Facts used** chips. Users can test-send to their own SMTP address, open `mailto:`, or copy."
5. **2:30–3:00 — Step 4 (Tracker & Honesty):** "Finally, the Outreach Tracker manages statuses, notes, 5–7 day follow-up template bumps, and CSV export. We also ran a 20-founder MX sample (`EMAIL_SAMPLE_RESULTS.md`) and 3-profile ranking sanity check (`MATCHING_EVAL.md`)."

### Likely Interview Questions & Crisp Answers
1. **Why not use GPT/Gemini API for email generation?**
   - Hard constraint forbids paid APIs/keys, and free-tier HF Spaces CPU cannot interactively run large local LLMs fast enough. Deterministic template-and-facts + strict entity grounding gives sub-50ms latency, zero hallucinations, and still supports optional local Ollama behind the exact same validator.
2. **Why does `email_finder` label most results `pattern+MX-ok` instead of verified?**
   - In our 20-founder live test, 16/20 startups use Google Workspace and 1/20 uses Microsoft 365. Both commonly act as catch-alls or throttle port 25 `RCPT TO` probes, and cloud hosts block port 25 anyway. Pretending a guessed pattern is "verified" causes hard bounces that hurt student Gmail domains.
3. **How do you prevent the grounding validator from passing hallucinated claims?**
   - It builds a normalized token/entity dictionary from the confirmed `UserProfilePayload` and `Founder`/`Startup` records, inspects non-sentence-initial capitalized entities in the draft, blocks unverified product-usage claims, and rejects drafts with >1 question or banned flattery phrases.
4. **How do you handle cold starts and disk persistence on Hugging Face Spaces?**
   - HF Spaces free tier has ephemeral disk. On FastAPI startup (`lifespan`), if SQLite has 0 startups, `load_database()` automatically re-seeds from `data_pipeline/seed_*.csv`. User session state uses `X-Session-Id` with a clear UI notice and CSV export for portability.
