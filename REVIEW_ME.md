# Manual Verification Checklist (`REVIEW_ME.md`)

Before submitting, review and verify these records against their cited `source_urls`.
Any record with `verified=false` is **hidden from the verified view by default** (and badged clearly as Unverified if shown).

## 1. Startups Marked `verified=false` (Must Verify or Remove Before Submit)

## 2. Founders Marked `verified=false`

## 3. Verified Records with Incomplete Optional Fields (Recommended Spot-Check)
The following verified startups currently lack a dedicated `/careers` `hiring_url` or `founded_year`, and verified founders lack `public_profile_url` (kept `null` rather than guessing LinkedIn slugs):
- Missing `founded_year` (71 startups): check About/YC pages if desired.
- Founders without `public_profile_url`: 135/135 (intentionally omitted to avoid fabricating LinkedIn URLs).

## 4. Websites Returning Non-2xx/3xx During Polite HTTP Check
- `scapia`: `http_403`
