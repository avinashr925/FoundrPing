"""Email-finding and verification ladder (cheapest-first, zero paid APIs).

Ladder:
1. Domain resolution from startup website
2. Public page check (homepage / /contact / /about) honoring robots.txt
3. Candidate generation ordered by startup prior likelihood
4. Syntax validation
5. Disposable & role-address filtering
6. DNS MX lookup via dnspython (plus provider classification)
7. Catch-all heuristic + optional, rate-limited SMTP RCPT TO probe (default OFF)

Confidence tiers (never overstated):
- 'verified-public': exact email publicly listed on the startup's own website
- 'pattern+MX-ok': valid domain pattern + valid MX records found (still unconfirmed mailbox)
- 'unverified': pattern guess only (no MX found, offline, or non-company domain)
"""

import ipaddress
import random
import re
import smtplib
import socket
import string
import time
from dataclasses import asdict, dataclass, field
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import dns.resolver
import httpx

SYNTAX_RE = re.compile(r"^[a-z0-9][a-z0-9._%+-]{0,62}@[a-z0-9-]+(?:\.[a-z0-9-]+)+$")
EMAIL_EXTRACT_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

DISPOSABLE_DOMAINS = {
    "mailinator.com", "guerrillamail.com", "tempmail.com", "10minutemail.com",
    "yopmail.com", "trashmail.com", "sharklasers.com",
}

ROLE_LOCAL_PARTS = {
    "info", "support", "hello", "contact", "sales", "careers", "jobs",
    "hr", "admin", "team", "press", "media", "noreply", "no-reply", "billing",
}

EMAIL_PATTERNS = [
    ("first", lambda f, l, d: f"{f}@{d}", 0.42, "Most common at early-stage Indian startups"),
    ("first.last", lambda f, l, d: f"{f}.{l}@{d}", 0.30, "Standard corporate Workspace naming"),
    ("firstlast", lambda f, l, d: f"{f}{l}@{d}", 0.12, "Common when first@ collides"),
    ("f.last", lambda f, l, d: f"{f[0]}.{l}@{d}", 0.09, "Compact initial + surname format"),
    ("first_last", lambda f, l, d: f"{f}_{l}@{d}", 0.04, "Underscore variant"),
    ("flast", lambda f, l, d: f"{f[0]}{l}@{d}", 0.03, "Legacy initial+surname variant"),
]

_LAST_SMTP_PROBE_AT = 0.0


@dataclass
class CandidateResult:
    email: str
    pattern: str
    prior_likelihood: float
    syntax_ok: bool
    is_role_or_disposable: bool
    mx_ok: bool
    confidence: str
    reason: str


@dataclass
class VerificationReport:
    founder_name: str
    website: str
    domain: str
    public_emails_found: list[str] = field(default_factory=list)
    mx_records: list[str] = field(default_factory=list)
    mx_provider: str = "unknown"
    mx_ok: bool = False
    catch_all_status: str = "not_probed"
    smtp_probe_note: str = "SMTP RCPT TO disabled by default (port 25 blocked on most clouds; Workspace/M365 often catch-all/throttle)."
    candidates: list[CandidateResult] = field(default_factory=list)
    best_confidence: str = "unverified"

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


def extract_domain(website: str) -> str:
    if not website:
        return ""
    if "://" not in website:
        website = f"https://{website}"
    host = urlparse(website).netloc.lower().split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    return host


def is_valid_syntax(email: str) -> bool:
    return bool(SYNTAX_RE.match(email.strip().lower()))


def is_disposable_or_role(email: str) -> bool:
    email = email.strip().lower()
    if "@" not in email:
        return True
    local, domain = email.split("@", 1)
    return domain in DISPOSABLE_DOMAINS or local in ROLE_LOCAL_PARTS


def is_safe_public_url(url: str) -> bool:
    """Blocks non-HTTP(S) schemes and loopback/private/link-local targets (SSRF guard)."""
    if not url:
        return False
    if "://" not in url:
        url = f"https://{url}"
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return False
    host = (parsed.hostname or "").lower()
    if not host or host in ("localhost", "ip6-localhost") or host.endswith(".local"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False
    except ValueError:
        try:
            infos = socket.getaddrinfo(host, None)
            for info in infos:
                addr = info[4][0]
                ip = ipaddress.ip_address(addr)
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                    return False
        except Exception:
            # DNS failure or sandboxed lookup should fail safely without crashing
            return False
    return True


def _can_fetch_polite(url: str, user_agent: str = "FoundrPingEmailFinder/1.0") -> bool:
    if not is_safe_public_url(url):
        return False
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        r = httpx.get(robots_url, timeout=3.5, follow_redirects=True)
        if r.status_code == 200:
            rp.parse(r.text.splitlines())
            return rp.can_fetch(user_agent, url)
    except Exception:
        return True
    return True


def find_public_emails_on_site(website: str, domain: str) -> list[str]:
    """Politely checks homepage and /contact or /about if robots.txt allows."""
    if not domain or domain == "ycombinator.com":
        return []
    if "://" not in website:
        website = f"https://{website}"
    if not is_safe_public_url(website):
        return []
    base = website.rstrip("/")
    urls = [base, f"{base}/contact", f"{base}/about"]
    found: list[str] = []
    headers = {"User-Agent": "FoundrPingEmailFinder/1.0 (+educational-non-bulk)"}
    with httpx.Client(timeout=4.5, follow_redirects=True, headers=headers) as client:
        for url in urls:
            if not _can_fetch_polite(url):
                continue
            try:
                resp = client.get(url)
                if resp.status_code != 200:
                    continue
                for match in EMAIL_EXTRACT_RE.findall(resp.text):
                    em = match.lower()
                    if em.endswith(f"@{domain}") and is_valid_syntax(em) and not is_disposable_or_role(em):
                        if em not in found:
                            found.append(em)
            except Exception:
                continue
            time.sleep(0.2)
    return found


def classify_mx_provider(mx_hosts: list[str]) -> str:
    joined = " ".join(mx_hosts).lower()
    if not joined:
        return "none"
    if "google" in joined or "aspmx" in joined or "googlemail" in joined:
        return "Google Workspace"
    if "outlook" in joined or "protection.outlook" in joined:
        return "Microsoft 365"
    if "zoho" in joined:
        return "Zoho Mail"
    if "proton" in joined:
        return "Proton Mail"
    if "amazonses" in joined:
        return "Amazon SES"
    if "mimecast" in joined or "pphosted" in joined:
        return "Enterprise Gateway"
    return "Custom / Other MX"


def lookup_mx(domain: str) -> tuple[bool, list[str], str]:
    """Performs DNS MX lookup via dnspython."""
    if not domain or "." not in domain:
        return False, [], "none"
    try:
        resolver = dns.resolver.Resolver()
    except Exception:
        resolver = dns.resolver.Resolver(configure=False)
        resolver.nameservers = ["1.1.1.1", "8.8.8.8"]
    resolver.lifetime = 4.0
    resolver.timeout = 2.0
    try:
        answers = resolver.resolve(domain, "MX")
        hosts = sorted(
            [(int(r.preference), str(r.exchange).rstrip(".").lower()) for r in answers],
            key=lambda x: x[0],
        )
        mx_list = [h for _, h in hosts if h]
        return bool(mx_list), mx_list, classify_mx_provider(mx_list)
    except Exception:
        return False, [], "none"


def _rate_limited_smtp_catchall_probe(domain: str, mx_host: str) -> tuple[str, str]:
    """Optional, single-probe catch-all check (OFF by default)."""
    global _LAST_SMTP_PROBE_AT
    elapsed = time.time() - _LAST_SMTP_PROBE_AT
    if elapsed < 1.5:
        time.sleep(1.5 - elapsed)
    _LAST_SMTP_PROBE_AT = time.time()

    fake_local = "fp_probe_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
    probe_addr = f"{fake_local}@{domain}"
    try:
        with smtplib.SMTP(mx_host, 25, timeout=4) as smtp:
            smtp.helo("foundrping.local")
            smtp.mail("verify@foundrping.local")
            code, _ = smtp.rcpt(probe_addr)
            if code == 250:
                return "likely_catch_all", f"SMTP RCPT TO accepted nonexistent {probe_addr} (250) -> catch-all domain"
            if code in (550, 551, 553):
                return "rejects_unknown", f"SMTP RCPT TO rejected nonexistent probe ({code})"
            return f"inconclusive_{code}", f"SMTP probe returned code {code}"
    except Exception as exc:
        return "probe_blocked_or_timeout", f"Port 25 probe unavailable ({type(exc).__name__})"


def generate_pattern_candidates(founder_name: str, domain: str) -> list[tuple[str, str, float, str]]:
    if not domain or domain == "ycombinator.com":
        return []
    cleaned = "".join(c if c.isalpha() or c == " " else " " for c in founder_name)
    parts = [p.lower() for p in cleaned.split() if len(p) >= 1]
    if not parts:
        return []
    first = parts[0]
    last = parts[-1] if len(parts) > 1 else ""
    out: list[tuple[str, str, float, str]] = []
    for pat_name, fn, prior, desc in EMAIL_PATTERNS:
        if not last and "last" in pat_name:
            continue
        if len(first) == 1 and pat_name in {"f.last", "flast"}:
            continue
        out.append((fn(first, last, domain), pat_name, prior, desc))
    return out


def verify_founder_emails(
    founder_name: str,
    website: str,
    enable_smtp_probe: bool = False,
    check_public_page: bool = True,
) -> VerificationReport:
    """Runs the full honest email finding & verification ladder for one founder."""
    domain = extract_domain(website)
    report = VerificationReport(founder_name=founder_name, website=website, domain=domain)

    if not domain:
        return report

    public_emails = find_public_emails_on_site(website, domain) if check_public_page else []
    report.public_emails_found = public_emails

    mx_ok, mx_hosts, provider = lookup_mx(domain)
    report.mx_ok = mx_ok
    report.mx_records = mx_hosts
    report.mx_provider = provider

    if mx_ok and provider in ("Google Workspace", "Microsoft 365"):
        report.catch_all_status = "provider_often_accepts_or_throttles"
    elif mx_ok:
        report.catch_all_status = "not_probed"

    if enable_smtp_probe and mx_ok and mx_hosts:
        status, note = _rate_limited_smtp_catchall_probe(domain, mx_hosts[0])
        report.catch_all_status = status
        report.smtp_probe_note = note

    first_name_tok = "".join(c for c in founder_name.split()[0].lower() if c.isalpha()) if founder_name.split() else ""
    seen: set[str] = set()
    candidates: list[CandidateResult] = []

    # Prefer publicly listed founder-matching emails first
    for pub_em in public_emails:
        if first_name_tok and first_name_tok in pub_em.split("@")[0]:
            seen.add(pub_em)
            candidates.append(
                CandidateResult(
                    email=pub_em,
                    pattern="public-page",
                    prior_likelihood=0.95,
                    syntax_ok=is_valid_syntax(pub_em),
                    is_role_or_disposable=is_disposable_or_role(pub_em),
                    mx_ok=mx_ok,
                    confidence="verified-public",
                    reason="Found publicly on startup's own website",
                )
            )

    for email, pat, prior, desc in generate_pattern_candidates(founder_name, domain):
        if email in seen:
            continue
        seen.add(email)
        syn = is_valid_syntax(email)
        role_or_disp = is_disposable_or_role(email)
        if syn and not role_or_disp and mx_ok:
            conf = "pattern+MX-ok"
            reason = f"{desc}; MX active ({provider}) — mailbox unconfirmed"
        else:
            conf = "unverified"
            reason = f"{desc}; no MX confirmation"
        candidates.append(
            CandidateResult(
                email=email,
                pattern=pat,
                prior_likelihood=prior,
                syntax_ok=syn,
                is_role_or_disposable=role_or_disp,
                mx_ok=mx_ok,
                confidence=conf,
                reason=reason,
            )
        )

    report.candidates = candidates
    if any(c.confidence == "verified-public" for c in candidates):
        report.best_confidence = "verified-public"
    elif any(c.confidence == "pattern+MX-ok" for c in candidates):
        report.best_confidence = "pattern+MX-ok"
    else:
        report.best_confidence = "unverified"
    return report
