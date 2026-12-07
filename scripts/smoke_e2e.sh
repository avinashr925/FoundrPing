#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://127.0.0.1:7860}"
SESSION_ID="smoke-nonroot-$(date +%s)"

echo "Running FoundrPing E2E smoke test against ${BASE_URL} (session=${SESSION_ID})..."

python3 - "$BASE_URL" "$SESSION_ID" <<'PY'
import sys
import json
import urllib.request

base = sys.argv[1].rstrip("/")
sid = sys.argv[2]
headers = {"X-Session-Id": sid, "Content-Type": "application/json"}

def req(method, path, body=None, send_session=True):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req_headers = dict(headers) if send_session else {"Content-Type": "application/json"}
    r = urllib.request.Request(f"{base}{path}", data=data, headers=req_headers, method=method)
    with urllib.request.urlopen(r, timeout=15) as resp:
        raw = resp.read().decode("utf-8")
        ctype = resp.headers.get("Content-Type", "")
        if "application/json" in ctype:
            return resp.status, json.loads(raw), resp.headers
        return resp.status, raw, resp.headers

def expect_status(method, path, expected_code, extra_headers=None, body=None):
    hdrs = {"Content-Type": "application/json"}
    if extra_headers:
        hdrs.update(extra_headers)
    data = json.dumps(body).encode("utf-8") if body is not None else None
    r = urllib.request.Request(f"{base}{path}", data=data, headers=hdrs, method=method)
    try:
        urllib.request.urlopen(r, timeout=10)
        raise AssertionError(f"Expected HTTP {expected_code} on {method} {path}, got 200")
    except urllib.error.HTTPError as e:
        assert e.code == expected_code, f"Expected {expected_code}, got {e.code} on {method} {path}"

try:
    # 0. Missing & invalid session ID rejected (no shared default-session)
    expect_status("GET", "/api/profile", 400)
    expect_status("GET", "/api/emails", 400)
    expect_status("GET", "/api/outreach", 400)
    expect_status("GET", "/api/outreach/export.csv", 400)
    expect_status("GET", "/api/profile", 400, {"X-Session-Id": "../admin"})
    expect_status("GET", "/api/profile", 400, {"X-Session-Id": "short"})

    # 1. Health + UI static root + security headers
    st, home, home_hdrs = req("GET", "/", send_session=False)
    assert st == 200 and "FoundrPing" in home, "Root SPA failed"
    assert "default-src 'self'" in home_hdrs.get("Content-Security-Policy", ""), "Missing CSP"
    st, health, h_hdrs = req("GET", "/api/health", send_session=False)
    assert st == 200 and health["startups_verified"] >= 1
    assert health["real_founder_send_enabled"] is False
    assert h_hdrs.get("X-Content-Type-Options") == "nosniff"
    assert "no-store" in h_hdrs.get("Cache-Control", "")

    # 2. Sample profile -> confirm facts (writes to SQLite)
    _, sample, _ = req("GET", "/api/profile/sample", send_session=False)
    st, confirmed, _ = req("POST", "/api/profile/confirm", sample)
    assert st == 200 and confirmed["name"] == sample["name"]

    # 3. Ranked people
    _, ranked, _ = req("GET", "/api/founders?limit=10")
    assert ranked["has_profile"] is True and len(ranked["items"]) >= 5
    top5 = ranked["items"][:5]
    print("Scorer backend:", top5[0]["score_breakdown"]["scorer_backend"])

    # 4. Founder profile
    _, detail, _ = req("GET", f"/api/founders/{top5[0]['founder']['id']}")
    assert detail["founder"]["id"] == top5[0]["founder"]["id"]

    # 5. Generate 5 emails (writes to SQLite)
    _, emails, _ = req("POST", "/api/emails/generate", {
        "founder_ids": [it["founder"]["id"] for it in top5],
        "tone": "friendly",
        "use_ollama": False,
    })
    assert len(emails) == 5 and all(e["validation_passed"] for e in emails)

    # 6. Edit email + test-send check
    e0 = emails[0]
    _, updated_email, _ = req("PUT", f"/api/emails/{e0['id']}", {
        "subject": e0["subject"],
        "body": e0["body"],
        "status": "Marked as sent",
    })
    assert updated_email["status"] == "Marked as sent"

    _, ts, _ = req("POST", f"/api/emails/{e0['id']}/test-send")
    assert ts["real_founder_send_blocked"] is True

    # 7. Save outreach item -> update tracker -> CSV export (writes + reads SQLite)
    _, item, _ = req("POST", "/api/outreach", {
        "founder_id": top5[0]["founder"]["id"],
        "email_subject": updated_email["subject"],
        "email_body": updated_email["body"],
        "status": "Sent",
        "notes": "Non-root container smoke test",
    })
    _, patched, _ = req("PATCH", f"/api/outreach/{item['id']}", {"status": "Replied"})
    assert patched["status"] == "Replied"

    st, csv_text, _ = req("GET", "/api/outreach/export.csv")
    assert st == 200 and "Replied" in csv_text

    # 8. Cross-session isolation check
    expect_status(
        "PATCH",
        f"/api/outreach/{item['id']}",
        404,
        extra_headers={"X-Session-Id": f"{sid}-other"},
        body={"status": "Closed"},
    )

    print("SMOKE_E2E_PASSED")
finally:
    # 9. Always clean up session even if a step fails
    try:
        req("DELETE", "/api/profile")
    except Exception:
        pass
PY
