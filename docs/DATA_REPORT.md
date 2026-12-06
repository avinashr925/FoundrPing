# Startup & Founder Data Quality Report (`docs/DATA_REPORT.md`)

Generated automatically by `data_pipeline/validate.py`.

## Summary Counts
- **Total startups:** 114 (**107 verified**, 7 flagged `verified=false`)
- **Total founders:** 185 (**179 verified**, 6 flagged `verified=false`)
- **Schema & integrity errors:** 0

## Breakdown by City
- Bengaluru: 73
- Delhi NCR: 14
- Mumbai: 8
- Chennai: 7
- Pune: 6
- Hyderabad: 5
- Remote: 1

## Breakdown by Sector
- SaaS: 23
- AI / ML: 21
- Fintech: 21
- DevTools: 15
- HealthTech: 10
- DeepTech / Robotics: 8
- Climate / EV: 7
- Cybersecurity: 6
- Consumer / Commerce: 3

## Breakdown by Stage
- Series A: 38
- Series B: 35
- Seed: 21
- Series C: 20

## Field Completeness (Honest Nulls Policy)
Unknown fields are intentionally left `null`/empty rather than guessed.

### Startup Fields
- `website`: 114/114 (100.0%)
- `one_liner`: 114/114 (100.0%)
- `stack_tags`: 114/114 (100.0%)
- `founded_year`: 14/114 (12.3%)
- `hiring_url`: 106/114 (93.0%)
- `source_urls`: 114/114 (100.0%)

### Founder Fields
- `bio_facts`: 185/185 (100.0%)
- `education`: 29/185 (15.7%)
- `past_companies`: 30/185 (16.2%)
- `public_profile_url`: 0/185 (0.0%)
- `source_urls`: 185/185 (100.0%)

## Polite Live URL Check Summary
- Reachable (HTTP 2xx/3xx): 109/114
- Non-2xx/3xx responses (may block automated HEAD/GET or need manual check):
  - `devrev`: `http_429`
  - `entvin`: `error:ConnectError`
  - `krutrim`: `error:ConnectTimeout`
  - `scapia`: `http_403`
  - `sprinto`: `http_403`
