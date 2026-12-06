# Manual Verification Checklist (`REVIEW_ME.md`)

Before submitting, review and verify these records against their cited `source_urls`.
Any record with `verified=false` is **hidden from the verified view by default** (and badged clearly as Unverified if shown).

## 1. Startups Marked `verified=false` (Must Verify or Remove Before Submit)
- **RouterPlus** (`routerplus`) — Bengaluru | Seed | Website: https://www.ycombinator.com/companies | Source: https://www.ycombinator.com/companies
- **Lab0** (`lab0`) — Bengaluru | Seed | Website: https://www.ycombinator.com/companies | Source: https://www.ycombinator.com/companies
- **Dubpro.ai** (`dubpro-ai`) — Delhi NCR | Seed | Website: https://dubpro.ai | Source: https://dubpro.ai
- **Unleash AI (UnleashX)** (`unleashx`) — Bengaluru | Seed | Website: https://unleashx.ai | Source: https://unleashx.ai
- **Clinics On Cloud** (`clinics-on-cloud`) — Pune | Series A | Website: https://clinicsoncloud.com | Source: https://clinicsoncloud.com
- **Ossus Biorenewables** (`ossus-biorenewables`) — Bengaluru | Seed | Website: https://www.ossusbio.com | Source: https://www.ossusbio.com
- **Peppermint Robotics** (`peppermint-robotics`) — Pune | Series A | Website: https://www.peppermintrobotics.com | Source: https://www.peppermintrobotics.com

## 2. Founders Marked `verified=false`
- **Mansi Jain** (`mansi-jain`, startup `digitalpaani`) — Role: Founder | Source: https://www.digitalpaani.com
- **Ezhil Subbian** (`ezhil-subbian`, startup `string-bio`) — Role: Co-Founder & CEO | Source: https://www.stringbio.com
- **Ishan Sharma** (`ishan-sharma-dubpro`, startup `dubpro-ai`) — Role: Co-Founder | Source: https://dubpro.ai
- **Abhay Agarwal** (`abhay-agarwal-coc`, startup `clinics-on-cloud`) — Role: Founder | Source: https://clinicsoncloud.com
- **Suraj Ghosh** (`suraj-ossus`, startup `ossus-biorenewables`) — Role: Co-Founder | Source: https://www.ossusbio.com
- **Runal Dahiwade** (`pulkit-peppermint`, startup `peppermint-robotics`) — Role: Co-Founder | Source: https://www.peppermintrobotics.com

## 3. Verified Records with Incomplete Optional Fields (Recommended Spot-Check)
The following verified startups currently lack a dedicated `/careers` `hiring_url` or `founded_year`, and verified founders lack `public_profile_url` (kept `null` rather than guessing LinkedIn slugs):
- Missing `hiring_url`: Krutrim
- Missing `founded_year` (93 startups): check About/YC pages if desired.
- Founders without `public_profile_url`: 185/185 (intentionally omitted to avoid fabricating LinkedIn URLs).

## 4. Websites Returning Non-2xx/3xx During Polite HTTP Check
- `devrev`: `http_429`
- `entvin`: `error:ConnectError`
- `krutrim`: `error:ConnectTimeout`
- `scapia`: `http_403`
- `sprinto`: `http_403`
