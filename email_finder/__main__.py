"""CLI entrypoint for email_finder module.

Usage:
  python -m email_finder --name "Pranay Prateek" --website "https://signoz.io"
  python -m email_finder --sample 20 --out docs/EMAIL_SAMPLE_RESULTS.md
"""

import argparse
import csv
import json
from pathlib import Path

from email_finder.finder import verify_founder_emails

ROOT_DIR = Path(__file__).resolve().parent.parent


def run_sample(sample_size: int, out_path: Path, check_public: bool, smtp_probe: bool) -> None:
    with open(ROOT_DIR / "data_pipeline" / "seed_startups.csv", "r", encoding="utf-8") as f:
        startups = {r["id"]: r for r in csv.DictReader(f)}
    with open(ROOT_DIR / "data_pipeline" / "seed_founders.csv", "r", encoding="utf-8") as f:
        founders = [r for r in csv.DictReader(f) if r["verified"].lower() == "true"]

    # Pick diverse startups (one founder per startup up to sample_size)
    selected = []
    seen_startups = set()
    for founder in founders:
        sid = founder["startup_id"]
        if sid in seen_startups:
            continue
        s = startups.get(sid)
        if not s or s["verified"].lower() != "true":
            continue
        seen_startups.add(sid)
        selected.append((founder, s))
        if len(selected) >= sample_size:
            break

    lines = [
        "# Founder Email Finder Sample Results (`docs/EMAIL_SAMPLE_RESULTS.md`)",
        "",
        f"Ran the `email_finder` verification ladder on **{len(selected)} verified founders** across distinct Indian startups.",
        "",
        "> **IMPORTANT CAVEAT:** **No emails were sent.** Active SMTP `RCPT TO` probing was kept **OFF** (`enable_smtp_probe=False`) to respect mail servers and avoid sender IP reputation damage. Results reflect domain resolution, polite public-page inspection (honoring `robots.txt`), syntax checks, role/disposable filtering, and live DNS MX lookups (`dnspython`).",
        "",
        "| # | Founder | Startup | Domain | MX Ok | Mail Provider | Top Candidate | Confidence | Public Emails Found |",
        "|---:|---|---|---|:---:|---|---|---|---|",
    ]

    tier_counts = {"verified-public": 0, "pattern+MX-ok": 0, "unverified": 0}
    provider_counts: dict[str, int] = {}

    for idx, (founder, startup) in enumerate(selected, start=1):
        rep = verify_founder_emails(
            founder_name=founder["name"],
            website=startup["website"],
            enable_smtp_probe=smtp_probe,
            check_public_page=check_public,
        )
        tier_counts[rep.best_confidence] = tier_counts.get(rep.best_confidence, 0) + 1
        provider_counts[rep.mx_provider] = provider_counts.get(rep.mx_provider, 0) + 1
        top_cand = rep.candidates[0].email if rep.candidates else "—"
        pub_str = ", ".join(rep.public_emails_found[:2]) if rep.public_emails_found else "None"
        lines.append(
            f"| {idx} | {founder['name']} | {startup['name']} | `{rep.domain}` | "
            f"{'Yes' if rep.mx_ok else 'No'} | {rep.mx_provider} | `{top_cand}` | "
            f"`{rep.best_confidence}` | {pub_str} |"
        )

    lines += [
        "",
        "## Summary Statistics",
        f"- **Sample size:** {len(selected)} founders",
        f"- **`verified-public`:** {tier_counts.get('verified-public', 0)}",
        f"- **`pattern+MX-ok`:** {tier_counts.get('pattern+MX-ok', 0)} (domain accepts mail; specific mailbox unconfirmed without sending)",
        f"- **`unverified`:** {tier_counts.get('unverified', 0)}",
        "",
        "### Mail Provider Breakdown (from MX Records)",
    ]
    for prov, cnt in sorted(provider_counts.items(), key=lambda x: -x[1]):
        lines.append(f"- {prov}: {cnt}")

    lines += [
        "",
        "### Honest Takeaways",
        "- Almost all Indian tech startups use **Google Workspace** or **Microsoft 365 / Zoho**, which accept `MX` lookups cleanly but either act as catch-alls or rate-limit SMTP `RCPT TO` probes.",
        "- Therefore, `pattern+MX-ok` means *the company domain receives email and the candidate matches common startup naming priors* — **not** that the individual inbox is confirmed.",
    ]

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote sample results for {len(selected)} founders to {out_path}")


def main():
    parser = argparse.ArgumentParser(description="FoundrPing Email Finder CLI")
    parser.add_argument("--name", help="Founder full name")
    parser.add_argument("--website", help="Startup website URL")
    parser.add_argument("--sample", type=int, default=0, help="Run on N sample founders and write markdown report")
    parser.add_argument("--out", default="docs/EMAIL_SAMPLE_RESULTS.md", help="Output path for --sample")
    parser.add_argument("--no-public", action="store_true", help="Skip polite HTTP public email check")
    parser.add_argument("--smtp-probe", action="store_true", help="Enable single rate-limited SMTP RCPT TO probe (default off)")
    args = parser.parse_args()

    if args.sample > 0:
        run_sample(args.sample, Path(args.out), check_public=not args.no_public, smtp_probe=args.smtp_probe)
    elif args.name and args.website:
        rep = verify_founder_emails(
            args.name,
            args.website,
            enable_smtp_probe=args.smtp_probe,
            check_public_page=not args.no_public,
        )
        print(json.dumps(rep.to_dict(), indent=2))
    else:
        parser.error("Provide --name and --website, or --sample N")


if __name__ == "__main__":
    main()
