"""Polite concurrent-across-hosts public-page verifier for startups and founders.

Respects robots.txt and per-host rate limits. Opens candidate public pages
(company About/Team/Company/home pages, YC company pages, Wikipedia, official
press pages), confirms whether each startup's website resolves and whether each
founder's name AND role appear on an opened page, and records exact evidence.
"""

import asyncio
import csv
import html
import json
import re
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

PIPELINE_DIR = Path(__file__).resolve().parent
STARTUPS_CSV = PIPELINE_DIR / "seed_startups.csv"
FOUNDERS_CSV = PIPELINE_DIR / "seed_founders.csv"
CACHE_PATH = PIPELINE_DIR / "verification_evidence.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; FoundrPingVerifier/1.0; +https://github.com/avinashr925/FoundrPing)"
}


async def _robots_allowed(url: str, client: httpx.AsyncClient, robots_cache: dict[str, RobotFileParser | None]) -> bool:
    parsed = urlparse(url)
    host = parsed.netloc
    if host not in robots_cache:
        robots_url = f"{parsed.scheme}://{host}/robots.txt"
        rp = RobotFileParser()
        try:
            r = await client.get(robots_url, timeout=3.5)
            if r.status_code == 200:
                rp.parse(r.text.splitlines())
                robots_cache[host] = rp
            else:
                robots_cache[host] = None
        except Exception:
            robots_cache[host] = None
    rp = robots_cache[host]
    if rp is None:
        return True
    return rp.can_fetch("FoundrPingVerifier", url)


async def _fetch_page_text(
    url: str,
    client: httpx.AsyncClient,
    robots_cache: dict[str, RobotFileParser | None],
) -> tuple[int, str, str]:
    if not await _robots_allowed(url, client, robots_cache):
        return 999, url, ""
    try:
        r = await client.get(url, timeout=5.5)
        final_url = str(r.url)
        if r.status_code >= 400:
            return r.status_code, final_url, ""
        soup = BeautifulSoup(r.text, "html.parser")
        yc_extra = ""
        if "ycombinator.com/companies/" in final_url:
            dp_div = soup.find(attrs={"data-page": True})
            if dp_div:
                try:
                    dp = json.loads(html.unescape(dp_div["data-page"]))
                    co = dp.get("props", {}).get("company", {})
                    f_bits = [
                        f"{f.get('full_name', '')} {f.get('title', '')} {f.get('founder_bio', '') or ''}"
                        for f in co.get("founders", [])
                    ]
                    yc_extra = f" {co.get('long_description', '')} {' '.join(f_bits)}"
                except Exception:
                    pass
        for tag in soup(["script", "style", "noscript"]):
            if tag.name == "script" and tag.get("type") == "application/ld+json":
                continue
            tag.decompose()
        text = " ".join(soup.get_text(" ", strip=True).split())
        metas = " ".join(
            m.get("content", "") for m in soup.find_all("meta") if m.get("content")
        )
        return r.status_code, final_url, f"{metas} {text} {yc_extra}"
    except Exception:
        return 0, url, ""


def _role_tokens(role: str) -> list[str]:
    base = [
        "founder",
        "founders",
        "co-founder",
        "co-founders",
        "cofounder",
        "cofounders",
        "founding",
        "ceo",
        "cto",
        "coo",
        "cpo",
        "cbo",
        "president",
        "chairman",
    ]
    extra = [w.lower() for w in re.findall(r"[a-zA-Z]{3,}", role)]
    return list(dict.fromkeys(base + extra))


def _name_variants(name: str) -> list[str]:
    clean = re.sub(r"\s+", " ", name.replace(".", " ")).strip().lower()
    orig = re.sub(r"\s+", " ", name).strip().lower()
    variants = [orig, clean]
    parts = clean.split()
    if len(parts) >= 2:
        variants.append(f"{parts[0]} {parts[-1]}")
    return list(dict.fromkeys(v for v in variants if len(v) >= 4))


def _check_founder_in_text(founder_name: str, founder_role: str, text: str) -> tuple[bool, str]:
    if not text:
        return False, ""
    lower = text.lower()
    matched_name = None
    pos = -1
    for nv in _name_variants(founder_name):
        idx = lower.find(nv)
        if idx != -1:
            matched_name = nv
            pos = idx
            break
    if not matched_name:
        return False, ""

    window = lower[max(0, pos - 240) : min(len(lower), pos + 280)]
    tokens = _role_tokens(founder_role)
    for tok in tokens:
        if re.search(rf"\b{re.escape(tok)}\b", window):
            snippet = text[max(0, pos - 60) : min(len(text), pos + 140)].strip()
            return True, snippet
    for tok in tokens:
        if re.search(rf"\b{re.escape(tok)}\b", lower):
            snippet = text[max(0, pos - 60) : min(len(text), pos + 140)].strip()
            return True, snippet
    return False, ""


async def _verify_startup(
    s: dict,
    s_founders: list[dict],
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    robots_cache: dict[str, RobotFileParser | None],
):
    sid = s["id"]
    base_url = s["website"].rstrip("/")
    candidate_urls: list[str] = []
    for u in s["source_urls"].split("|"):
        if u.strip() and u.strip() not in candidate_urls:
            candidate_urls.append(u.strip())
    for fr in s_founders:
        for u in fr["source_urls"].split("|"):
            if u.strip() and u.strip() not in candidate_urls:
                candidate_urls.append(u.strip())
    for path in ("/about", "/about-us", "/team", "/company"):
        sub = f"{base_url}{path}"
        if sub not in candidate_urls:
            candidate_urls.append(sub)
    if base_url not in candidate_urls:
        candidate_urls.insert(0, base_url)

    site_status = 0
    fetched_pages: list[tuple[str, int, str]] = []
    async with sem:
        for url in candidate_urls[:7]:
            st, final_u, txt = await _fetch_page_text(url, client, robots_cache)
            if url == base_url or url.rstrip("/") == base_url:
                site_status = st
            if st and st < 400 and txt:
                fetched_pages.append((final_u, st, txt))
            await asyncio.sleep(0.15)

    site_ok = 200 <= site_status < 400 or any(
        urlparse(u).netloc == urlparse(base_url).netloc and 200 <= st < 400
        for u, st, _ in fetched_pages
    )
    s_ev = {
        "website": s["website"],
        "site_resolves": site_ok,
        "site_status": site_status,
        "pages_opened": [u for u, _, _ in fetched_pages],
    }

    f_evs = {}
    ordered_pages = sorted(
        fetched_pages,
        key=lambda x: 0 if (urlparse(x[0]).path not in ("", "/") or "ycombinator" in x[0] or "wikipedia" in x[0]) else 1,
    )
    for fr in s_founders:
        fid = fr["id"]
        matched_url = ""
        matched_snippet = ""
        for page_u, _, txt in ordered_pages:
            ok, snip = _check_founder_in_text(fr["name"], fr["role"], txt)
            if ok:
                matched_url = page_u
                matched_snippet = snip
                break

        def _verify_fact_list(raw_pipe: str) -> tuple[list[str], dict[str, str]]:
            verified_items: list[str] = []
            fact_urls: dict[str, str] = {}
            for item in [x.strip() for x in raw_pipe.split("|") if x.strip()]:
                tok = re.sub(r"[-/]+", " ", item.split("(")[0]).strip().lower()
                if not tok:
                    continue
                for page_u, _, txt in ordered_pages:
                    norm_txt = re.sub(r"[-/]+", " ", txt.lower())
                    if tok in norm_txt:
                        verified_items.append(item)
                        fact_urls[item] = page_u
                        break
            return verified_items, fact_urls

        v_edu, edu_urls = _verify_fact_list(fr.get("education", ""))
        v_past, past_urls = _verify_fact_list(fr.get("past_companies", ""))

        f_evs[fid] = {
            "startup_id": sid,
            "name": fr["name"],
            "role": fr["role"],
            "confirmed": bool(matched_url and site_ok),
            "name_role_found_on_page": bool(matched_url),
            "evidence_url": matched_url or None,
            "snippet": matched_snippet,
            "verified_education": v_edu,
            "education_urls": edu_urls,
            "verified_past_companies": v_past,
            "past_company_urls": past_urls,
        }
    return sid, s_ev, f_evs


async def main_async():
    with open(STARTUPS_CSV, "r", encoding="utf-8") as f:
        startups = list(csv.DictReader(f))
    with open(FOUNDERS_CSV, "r", encoding="utf-8") as f:
        founders = list(csv.DictReader(f))

    founders_by_startup: dict[str, list[dict]] = {}
    for fr in founders:
        founders_by_startup.setdefault(fr["startup_id"], []).append(fr)

    evidence = {"startups": {}, "founders": {}}
    sem = asyncio.Semaphore(14)
    robots_cache: dict[str, RobotFileParser | None] = {}

    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=6.0) as client:
        tasks = [
            _verify_startup(s, founders_by_startup.get(s["id"], []), client, sem, robots_cache)
            for s in startups
        ]
        results = await asyncio.gather(*tasks)

    for sid, s_ev, f_evs in results:
        evidence["startups"][sid] = s_ev
        evidence["founders"].update(f_evs)

    CACHE_PATH.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    conf_f = sum(1 for v in evidence["founders"].values() if v["confirmed"])
    print(f"Done. Confirmed {conf_f}/{len(founders)} founders with site_resolves + name + role on opened page.", flush=True)


if __name__ == "__main__":
    asyncio.run(main_async())
