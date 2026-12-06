# Cost & Deliverability Analysis: Finding & Verifying 1,000 Founder Emails (`docs/EMAIL_COST.md`)

This document compares three approaches to finding and verifying 1,000 Indian startup founder emails from a student engineer's perspective, including accuracy assumptions and the hidden cost of bounces on sender reputation.

---

## Comparison Summary (Per 1,000 Founders — Planning Assumptions)

> **Methodology note:** Hit-rate and catch-all percentages below are **planning assumptions** based on B2B SaaS mail-server behavior—**not** empirical measurements across 1,000 delivered emails. For observed live behavior on our dataset, see the 20-founder MX sample in `docs/EMAIL_SAMPLE_RESULTS.md`.

| Approach | Direct Dollar Cost / 1,000 Founders | Assumed Valid Hit-Rate *(Estimate)* | Assumed Catch-All / Ambiguity Rate *(Estimate)* | Setup & Rate-Limit Notes |
|---|---|---|---|---|
| **(a) Free In-House Ladder** *(Used in FoundrPing)* | **~\$0** (compute + DNS bandwidth only; pennies on free/VPS tier) | *Assumption:* ~55–75% of domains yield a valid pattern + MX match (`pattern+MX-ok`); ~5–15% `verified-public` *(0/20 observed on our live sample)* | *Assumption:* High (~40–65% on Google Workspace / M365 where individual mailboxes cannot be confirmed without sending; 20/20 sampled domains used Workspace/M365) | Honors `robots.txt`; DNS MX via `dnspython` takes <1s/domain. Port 25 SMTP probing blocked on most cloud hosts and risky for IP reputation, so kept OFF by default. |
| **(b) Paid Email Verification APIs** *(e.g. ZeroBounce, NeverBounce, MillionVerifier)* | *Check current pricing* (order of magnitude: **~\$3–\$15 per 1,000 checks** depending on volume/tier) | *Assumption:* ~65–80% deliverable classification | *Assumption:* Still marks ~25–45% of Google Workspace / M365 startup domains as `catch-all / unknown` | Requires you to already generate candidate patterns first (if you test 3 patterns per founder, 1,000 founders = 3,000 verification credits, i.e., **~\$9–\$45**, *check current pricing*). |
| **(c) Paid B2B Enrichment / Finder Tools** *(e.g. Apollo, Hunter, Clearbit/Breeze, Lusha)* | *Check current pricing* (order of magnitude: **~\$30–\$150+ per 1,000 verified founder emails** via monthly seats/credit packs) | *Assumption:* ~70–85% coverage for funded Series A+ founders; lower (~40–60%) for brand-new Seed founders in India | *Assumption:* Lower catch-all ambiguity because tools combine historical SMTP signals + crowdsourced bounce data | Fastest coverage for funded startups, but violates our zero-paid-API constraint and still contains stale records when founders switch domains or stealth projects. |

---

## Key Assumptions Behind These Estimates
1. **Indian Startup Domain Mix:** Over 80% of Indian tech startups host email on **Google Workspace** or **Microsoft 365** (see our empirical sample in `docs/EMAIL_SAMPLE_RESULTS.md`), with a smaller share on Zoho Mail.
2. **Candidate Multiplier:** Guessing a founder's email without a finder database typically requires testing **2 to 4 patterns** (`first@`, `first.last@`, `firstlast@`, `f.last@`). Any per-check verification API cost multiplies by the number of guesses tested unless you stop on first hit.
3. **Catch-All Ceiling:** No external verifier—free or paid—can 100% guarantee delivery to a strict catch-all Google Workspace domain without actually sending an email or observing historical send telemetry.

---

## The Hidden Cost: Bounce Damage to Sender Reputation
Sending cold emails to unverified guesses carries a real cost beyond API credits:
- **Bounce Threshold:** Gmail and Outlook spam filters begin throttling or junking a sender domain when hard bounce rates exceed **2%–5%** consistently.
- **Student Gmail Risk:** A student emailing 100 founders using blind guesses (`first@` + `first.last@` guessed together) can easily hit a **15%–35% hard bounce rate**, getting their personal Gmail flagged or temporarily rate-limited—hurting even genuine job/internship replies.
- **How FoundrPing Mitigates This:**
  1. Never bulk-blasts or auto-sends to founders.
  2. Never pretends a `pattern+MX-ok` guess is confirmed.
  3. Encourages sending to **one best-prior candidate at a time** via the user's own mail client (`mailto:`) after checking the startup's public website/GitHub/LinkedIn first, keeping daily volume low (<10–15/day) and bounce exposure minimal.
