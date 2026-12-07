"""Validates seed_startups.csv and seed_founders.csv, runs optional polite link checks,
and generates docs/DATA_REPORT.md and REVIEW_ME.md.
"""

import argparse
import csv
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent
PIPELINE_DIR = Path(__file__).resolve().parent
STARTUPS_CSV = PIPELINE_DIR / "seed_startups.csv"
FOUNDERS_CSV = PIPELINE_DIR / "seed_founders.csv"

REQUIRED_STARTUP_COLS = ["id", "name", "website", "one_liner", "sector", "city", "stage", "source_urls", "verified"]
REQUIRED_FOUNDER_COLS = ["id", "startup_id", "name", "role", "source_urls", "verified"]


def _load_csv(path: Path) -> list[dict[str, str]]:
    with open(path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _can_fetch(url: str, user_agent: str = "FoundrPingLinkChecker/1.0") -> bool:
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        resp = httpx.get(robots_url, timeout=4.0, follow_redirects=True)
        if resp.status_code == 200:
            rp.parse(resp.text.splitlines())
            return rp.can_fetch(user_agent, url)
    except Exception:
        return True
    return True


def check_links(startups: list[dict[str, str]], delay_seconds: float = 0.25) -> dict[str, str]:
    """Polite, rate-limited URL reachability check honoring robots.txt."""
    results: dict[str, str] = {}
    headers = {"User-Agent": "FoundrPingLinkChecker/1.0 (+educational-project)"}
    with httpx.Client(timeout=6.0, follow_redirects=True, headers=headers) as client:
        for row in startups:
            url = row["website"].strip()
            if not url:
                results[row["id"]] = "missing"
                continue
            if not _can_fetch(url):
                results[row["id"]] = "disallowed_by_robots"
                continue
            try:
                resp = client.head(url)
                if resp.status_code in (405, 403):
                    resp = client.get(url)
                results[row["id"]] = f"http_{resp.status_code}"
            except Exception as exc:
                results[row["id"]] = f"error:{type(exc).__name__}"
            time.sleep(delay_seconds)
    return results


def validate_data(check_urls: bool = False) -> tuple[list[str], dict]:
    startups = _load_csv(STARTUPS_CSV)
    founders = _load_csv(FOUNDERS_CSV)
    errors: list[str] = []

    startup_ids: set[str] = set()
    domains: set[str] = set()
    for i, s in enumerate(startups, start=2):
        for col in REQUIRED_STARTUP_COLS:
            if not s.get(col, "").strip():
                errors.append(f"seed_startups.csv line {i}: missing required '{col}' for {s.get('id', '?')}")
        sid = s["id"].strip()
        if sid in startup_ids:
            errors.append(f"Duplicate startup id: {sid}")
        startup_ids.add(sid)

        domain = urlparse(s["website"]).netloc.lower().replace("www.", "")
        if domain and domain != "ycombinator.com":
            if domain in domains:
                errors.append(f"Duplicate startup domain '{domain}' on {sid}")
            domains.add(domain)

    founder_ids: set[str] = set()
    founder_pairs: set[tuple[str, str]] = set()
    for i, f_row in enumerate(founders, start=2):
        for col in REQUIRED_FOUNDER_COLS:
            if not f_row.get(col, "").strip():
                errors.append(f"seed_founders.csv line {i}: missing required '{col}' for {f_row.get('id', '?')}")
        fid = f_row["id"].strip()
        if fid in founder_ids:
            errors.append(f"Duplicate founder id: {fid}")
        founder_ids.add(fid)

        if f_row["startup_id"] not in startup_ids:
            errors.append(f"Founder '{fid}' references unknown startup_id '{f_row['startup_id']}'")
        pair = (f_row["startup_id"], f_row["name"].strip().lower())
        if pair in founder_pairs:
            errors.append(f"Duplicate founder '{f_row['name']}' in startup '{f_row['startup_id']}'")
        founder_pairs.add(pair)

    link_results = check_links(startups) if check_urls else {}

    stats = {
        "total_startups": len(startups),
        "verified_startups": sum(1 for s in startups if s["verified"].lower() == "true"),
        "unverified_startups": sum(1 for s in startups if s["verified"].lower() != "true"),
        "total_founders": len(founders),
        "verified_founders": sum(1 for f in founders if f["verified"].lower() == "true"),
        "unverified_founders": sum(1 for f in founders if f["verified"].lower() != "true"),
        "cities": Counter(s["city"] for s in startups),
        "sectors": Counter(s["sector"] for s in startups),
        "stages": Counter(s["stage"] for s in startups),
        "link_results": link_results,
        "startups": startups,
        "founders": founders,
    }
    return errors, stats


def write_reports(stats: dict, errors: list[str]) -> None:
    startups = stats["startups"]
    founders = stats["founders"]

    def pct(count: int, total: int) -> str:
        return f"{(count / total * 100):.1f}%" if total else "0.0%"

    s_tot = stats["total_startups"]
    f_tot = stats["total_founders"]

    s_completeness = {
        "website": sum(1 for s in startups if s["website"].strip()),
        "one_liner": sum(1 for s in startups if s["one_liner"].strip()),
        "stack_tags": sum(1 for s in startups if s["stack_tags"].strip()),
        "founded_year": sum(1 for s in startups if s["founded_year"].strip()),
        "hiring_url": sum(1 for s in startups if s["hiring_url"].strip()),
        "source_urls": sum(1 for s in startups if s["source_urls"].strip()),
    }
    f_completeness = {
        "bio_facts": sum(1 for f in founders if f["bio_facts"].strip()),
        "education": sum(1 for f in founders if f["education"].strip()),
        "past_companies": sum(1 for f in founders if f["past_companies"].strip()),
        "public_profile_url": sum(1 for f in founders if f["public_profile_url"].strip()),
        "source_urls": sum(1 for f in founders if f["source_urls"].strip()),
    }

    report_lines = [
        "# Startup & Founder Data Quality Report (`docs/DATA_REPORT.md`)",
        "",
        "Generated automatically by `data_pipeline/validate.py`.",
        "",
        "## Verification Standard (`verified` Definition)",
        "- **Founder (`verified=true`):** Confirmed ONLY if (1) the founder's exact **name AND role** appear on an opened HTTP 2xx/3xx public page (`About`/`Team`/`Company` page, Y Combinator company page, Wikipedia, or official investor portfolio page) collected politely while honoring `robots.txt`, and (2) the startup's own website domain resolves cleanly (HTTP 2xx/3xx). Every verified record stores the supporting page URL(s) in `source_urls` and a `last_verified_at` date (`2026-12-06`).",
        "- **Startup (`verified=true`):** Confirmed ONLY if its `website` resolves (HTTP 2xx/3xx) AND at least one founder passes the founder verification check above.",
        "- **Honest Enrichments:** `education` and `past_companies` are populated **only** when explicitly stated on an opened public page cited in `source_urls`, and left empty (`null` in SQLite) otherwise.",
        "",
        "## Summary Counts",
        f"- **Total startups:** {s_tot} (**{stats['verified_startups']} verified**, {stats['unverified_startups']} flagged `verified=false`)",
        f"- **Total founders:** {f_tot} (**{stats['verified_founders']} verified**, {stats['unverified_founders']} flagged `verified=false`)",
        f"- **Schema & integrity errors:** {len(errors)}",
        "",
        "## Breakdown by City",
    ]
    for k, v in stats["cities"].most_common():
        report_lines.append(f"- {k}: {v}")
    report_lines += ["", "## Breakdown by Sector"]
    for k, v in stats["sectors"].most_common():
        report_lines.append(f"- {k}: {v}")
    report_lines += ["", "## Breakdown by Stage"]
    for k, v in stats["stages"].most_common():
        report_lines.append(f"- {k}: {v}")

    report_lines += [
        "",
        "## Field Completeness (Honest Nulls Policy)",
        "Unknown fields are intentionally left `null`/empty rather than guessed.",
        "",
        "### Startup Fields",
    ]
    for field, cnt in s_completeness.items():
        report_lines.append(f"- `{field}`: {cnt}/{s_tot} ({pct(cnt, s_tot)})")

    report_lines += ["", "### Founder Fields"]
    for field, cnt in f_completeness.items():
        report_lines.append(f"- `{field}`: {cnt}/{f_tot} ({pct(cnt, f_tot)})")

    data_report_path = ROOT_DIR / "docs" / "DATA_REPORT.md"
    if stats["link_results"]:
        ok_cnt = sum(1 for v in stats["link_results"].values() if v.startswith("http_2") or v.startswith("http_3"))
        report_lines += [
            "",
            "## Polite Live URL Check Summary",
            f"- Reachable (HTTP 2xx/3xx): {ok_cnt}/{len(stats['link_results'])}",
        ]
        non_ok = {k: v for k, v in stats["link_results"].items() if not (v.startswith("http_2") or v.startswith("http_3"))}
        if non_ok:
            report_lines.append("- Non-2xx/3xx responses (may block automated HEAD/GET or need manual check):")
            for k, v in sorted(non_ok.items()):
                report_lines.append(f"  - `{k}`: `{v}`")
    elif data_report_path.exists():
        prev = data_report_path.read_text(encoding="utf-8")
        marker = "\n## Polite Live URL Check Summary"
        if marker in prev:
            report_lines.append(marker.rstrip() + prev.split(marker, 1)[1].rstrip())

    data_report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    # Write REVIEW_ME.md
    review_lines = [
        "# Manual Verification Checklist (`REVIEW_ME.md`)",
        "",
        "Before submitting, review and verify these records against their cited `source_urls`.",
        "Any record with `verified=false` is **hidden from the verified view by default** (and badged clearly as Unverified if shown).",
        "",
        "## 1. Startups Marked `verified=false` (Must Verify or Remove Before Submit)",
    ]
    unverified_startups = [s for s in startups if s["verified"].lower() != "true"]
    for s in unverified_startups:
        review_lines.append(f"- **{s['name']}** (`{s['id']}`) — {s['city']} | {s['stage']} | Website: {s['website']} | Source: {s['source_urls']}")

    review_lines += ["", "## 2. Founders Marked `verified=false`"]
    unverified_founders = [f for f in founders if f["verified"].lower() != "true"]
    for f in unverified_founders:
        review_lines.append(f"- **{f['name']}** (`{f['id']}`, startup `{f['startup_id']}`) — Role: {f['role']} | Source: {f['source_urls']}")

    review_lines += [
        "",
        "## 3. Verified Records with Incomplete Optional Fields (Recommended Spot-Check)",
        "The following verified startups currently lack a dedicated `/careers` `hiring_url` or `founded_year`, and verified founders lack `public_profile_url` (kept `null` rather than guessing LinkedIn slugs):",
    ]
    missing_hiring = [s["name"] for s in startups if s["verified"].lower() == "true" and not s["hiring_url"].strip()]
    missing_year = [s["name"] for s in startups if s["verified"].lower() == "true" and not s["founded_year"].strip()]
    if missing_hiring:
        review_lines.append(f"- Missing `hiring_url`: {', '.join(missing_hiring)}")
    if missing_year:
        review_lines.append(f"- Missing `founded_year` ({len(missing_year)} startups): check About/YC pages if desired.")
    review_lines.append(f"- Founders without `public_profile_url`: {sum(1 for f in founders if not f['public_profile_url'].strip())}/{f_tot} (intentionally omitted to avoid fabricating LinkedIn URLs).")

    review_path = ROOT_DIR / "REVIEW_ME.md"
    if stats["link_results"]:
        flagged_links = {k: v for k, v in stats["link_results"].items() if not (v.startswith("http_2") or v.startswith("http_3"))}
        if flagged_links:
            review_lines += ["", "## 4. Websites Returning Non-2xx/3xx During Polite HTTP Check"]
            for k, v in sorted(flagged_links.items()):
                review_lines.append(f"- `{k}`: `{v}`")
    elif review_path.exists():
        prev_rev = review_path.read_text(encoding="utf-8")
        marker = "\n## 4. Websites Returning Non-2xx/3xx During Polite HTTP Check"
        if marker in prev_rev:
            review_lines.append(marker.rstrip() + prev_rev.split(marker, 1)[1].rstrip())

    review_path.write_text("\n".join(review_lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Validate curated startup & founder CSVs.")
    parser.add_argument("--check-links", action="store_true", help="Run polite rate-limited HTTP checks respecting robots.txt")
    args = parser.parse_args()

    errors, stats = validate_data(check_urls=args.check_links)
    write_reports(stats, errors)

    if errors:
        print("VALIDATION FAILED:")
        for e in errors:
            print(" -", e)
        raise SystemExit(1)

    print(
        f"Validation passed: {stats['total_startups']} startups ({stats['verified_startups']} verified), "
        f"{stats['total_founders']} founders ({stats['verified_founders']} verified)."
    )


if __name__ == "__main__":
    main()
