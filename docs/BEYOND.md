# Beyond the Product: Scaling, Deliverability, Compliance & Vision (`docs/BEYOND.md`)

## 1. Differentiators Built Today (Light & Frugal)
1. **Warm Path Hints:** Automatically detects shared alma mater, target city alignment, and open-source contribution entry points (e.g., suggesting opening a small PR on open-source devtools startups before emailing).
2. **Referral & Outreach Readiness Checklist:** Interactive per-founder checklist inside the profile drawer encouraging students to read product docs, inspect public repos, and verify domain MX before sending.
3. **5–7 Day Follow-Up Scheduler & Template:** Automatically flags `Sent` outreach rows after 5+ days (or past `next_followup_date`) and surfaces a polite, non-pushy follow-up template.

---

## 2. How I Would Scale This to 10,000+ Students & 5,000+ Startups
- **Storage & Vector Search:** Migrate from SQLite to **PostgreSQL + `pgvector`** for unified relational + dense embedding queries (`all-MiniLM-L6-v2` or `bge-small-en-v1.5`), pre-computing and caching founder/startup embeddings whenever records are updated instead of encoding on every request.
- **Background Job Queue:** Move CV parsing, batch embedding refreshes, polite link-rot checks, and MX re-verification into **Celery / ARQ + Redis** workers so API endpoints stay sub-100ms.
- **Per-User Sending & Deliverability Infrastructure (If Real Sending Were Enabled):**
  - Never send from a shared domain. Require OAuth-connected user Gmail/Outlook (`gmail.send` with strict per-user quotas) OR dedicated per-tenant sending subdomains with SPF, DKIM, DMARC, and automated warm-up ramps (starting at 5/day -> 20/day).
  - Pre-send bounce shield: automatically pause a campaign if hard-bounce rate exceeds **2%**, protecting student sender reputation.

---

## 3. Abuse Prevention & Misuse Guardrails
- **Hard Daily Caps:** Cap student outreach to **10–15 founders/day** and **50/week** to enforce thoughtful, high-signal outreach over spam blasting.
- **No Bulk CSV Blast:** Require per-founder fact review and explicit user edit/confirmation before unlocking send/copy actions.
- **One-Click Opt-Out & Founder Suppression List:** Every outbound email (if automated sending were ever added) must include a plain-text opt-out instruction, maintaining a global hashed suppression table so opted-out founders are never surfaced for outreach again.

---

## 4. Compliance: India's DPDP Act (2023) & Anti-Spam Norms
- **Public Professional Data Only:** Collect only publicly available founder/company facts with explicit `source_url` provenance; never scrape private/gated directories or store personal phone numbers.
- **Purpose Limitation & Erasure:** Under India's **Digital Personal Data Protection (DPDP) Act, 2023**, student CVs are personal data—process in memory by default, require explicit consent (`persist_opt_in`) to retain profile data, and provide one-click erasure (`DELETE /api/profile` in FoundrPing today). Provide a founder takedown/correction endpoint for startup records.
- **Anti-Spam Hygiene:** Transparent sender identity, honest subject lines (<8 words, no clickbait), single-ask structure, and immediate respect for opt-out requests.

---

## 5. Key Product Metrics (North Star & Funnel)
- **Activation:** % of users who confirm extracted CV facts and view ≥ 5 ranked founders.
- **Grounding Quality:** % of generated/edited emails passing automated grounding + anti-flattery checks on first pass (target >98%).
- **Outcome Metrics (North Star):**
  - **Reply Rate:** % of `Sent` emails receiving any founder response (target 12–20% for well-matched SWE students vs ~1–3% for generic blasts).
  - **Positive-Reply / Interview Rate:** % leading to a 15-min chat or coding screen (target 5–10%).
  - **Time-to-First-Reply:** Median hours from `Sent` to `Replied`.

---

## 6. Product Vision & 3-Quarter Roadmap
- **Q1 (Signal Depth):** Add live GitHub org activity signals (recent commits, "good first issue" tags) so students can attach a real bugfix/PR link to their cold email.
- **Q2 (Warm Intros & Alumni Graph):** Let campus clubs/placement cells upload anonymized alumni-founder directories to turn cold outreach into 1-hop warm intros.
- **Q3 (Feedback Loop):** Learn from user-reported reply outcomes to tune `matching_weights.yaml` empirically via logistic regression/learning-to-rank.
