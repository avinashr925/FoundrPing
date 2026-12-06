# Startup & Founder Data Quality Report (`docs/DATA_REPORT.md`)

Generated automatically by `data_pipeline/validate.py`.

## Verification Standard (`verified` Definition)
- **Founder (`verified=true`):** Confirmed ONLY if (1) the founder's exact **name AND role** appear on an opened HTTP 2xx/3xx public page (`About`/`Team`/`Company` page, Y Combinator company page, Wikipedia, or official investor portfolio page) collected politely while honoring `robots.txt`, and (2) the startup's own website domain resolves cleanly (HTTP 2xx/3xx). Every verified record stores the supporting page URL(s) in `source_urls` and a `last_verified_at` date (`2026-12-06`).
- **Startup (`verified=true`):** Confirmed ONLY if its `website` resolves (HTTP 2xx/3xx) AND at least one founder passes the founder verification check above.
- **Honest Enrichments:** `education` and `past_companies` are populated **only** when explicitly stated on an opened public page cited in `source_urls`, and left empty (`null` in SQLite) otherwise.

## Summary Counts
- **Total startups:** 82 (**82 verified**, 0 flagged `verified=false`)
- **Total founders:** 135 (**135 verified**, 0 flagged `verified=false`)
- **Schema & integrity errors:** 0

## Breakdown by City
- Bengaluru: 55
- Delhi NCR: 7
- Mumbai: 6
- Chennai: 6
- Pune: 4
- Hyderabad: 3
- Remote: 1

## Breakdown by Sector
- SaaS: 20
- AI / ML: 17
- Fintech: 17
- HealthTech: 8
- DevTools: 6
- DeepTech / Robotics: 6
- Cybersecurity: 4
- Climate / EV: 2
- Consumer / Commerce: 2

## Breakdown by Stage
- Series B: 28
- Series A: 26
- Series C: 18
- Seed: 10

## Field Completeness (Honest Nulls Policy)
Unknown fields are intentionally left `null`/empty rather than guessed.

### Startup Fields
- `website`: 82/82 (100.0%)
- `one_liner`: 82/82 (100.0%)
- `stack_tags`: 82/82 (100.0%)
- `founded_year`: 11/82 (13.4%)
- `hiring_url`: 82/82 (100.0%)
- `source_urls`: 82/82 (100.0%)

### Founder Fields
- `bio_facts`: 135/135 (100.0%)
- `education`: 25/135 (18.5%)
- `past_companies`: 32/135 (23.7%)
- `public_profile_url`: 0/135 (0.0%)
- `source_urls`: 135/135 (100.0%)

## Polite Live URL Check Summary
- Reachable (HTTP 2xx/3xx): 81/82
- Non-2xx/3xx responses (may block automated HEAD/GET or need manual check):
  - `scapia`: `http_403`
