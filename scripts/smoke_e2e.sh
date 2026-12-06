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

def req(method, path, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    r = urllib.request.Request(f"{base}{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(r, timeout=15) as resp:
        raw = resp.read().decode("utf-8")
        ctype = resp.headers.get("Content-Type", "")
        if "application/json" in ctype:
            return resp.status, json.loads(raw)
        return resp.status, raw

# 1. Health + UI static root
st, home = req("GET", "/")
assert st == 200 and "FoundrPing" in home, "Root SPA failed"
st, health = req("GET", "/api/health")
assert st == 200 and health["startups_verified"] >= 1
assert health["real_founder_send_enabled"] is False

# 2. Sample profile -> confirm facts (writes to SQLite)
_, sample = req("GET", "/api/profile/sample")
st, confirmed = req("POST", "/api/profile/confirm", sample)
assert st == 200 and confirmed["name"] == sample["name"]

# 3. Ranked people
_, ranked = req("GET", "/api/founders?limit=10")
assert ranked["has_profile"] is True and len(ranked["items"]) >= 5
top5 = ranked["items"][:5]
print("Scorer backend:", top5[0]["score_breakdown"]["scorer_backend"])

# 4. Founder profile
_, detail = req("GET", f"/api/founders/{top5[0]['founder']['id']}")
assert detail["founder"]["id"] == top5[0]["founder"]["id"]

# 5. Generate 5 emails (writes to SQLite)
_, emails = req("POST", "/api/emails/generate", {
    "founder_ids": [it["founder"]["id"] for it in top5],
    "tone": "friendly",
    "use_ollama": False,
})
assert len(emails) == 5 and all(e["validation_passed"] for e in emails)

# 6. Edit email + test-send check
e0 = emails[0]
_, updated_email = req("PUT", f"/api/emails/{e0['id']}", {
    "subject": e0["subject"],
    "body": e0["body"],
    "status": "Marked as sent",
})
assert updated_email["status"] == "Marked as sent"

_, ts = req("POST", f"/api/emails/{e0['id']}/test-send")
assert ts["real_founder_send_blocked"] is True

# 7. Save outreach item -> update tracker -> CSV export (writes + reads SQLite)
_, item = req("POST", "/api/outreach", {
    "founder_id": top5[0]["founder"]["id"],
    "email_subject": updated_email["subject"],
    "email_body": updated_email["body"],
    "status": "Sent",
    "notes": "Non-root container smoke test",
})
_, patched = req("PATCH", f"/api/outreach/{item['id']}", {"status": "Replied"})
assert patched["status"] == "Replied"

st, csv_text = req("GET", "/api/outreach/export.csv")
assert st == 200 and "Replied" in csv_text

# 8. Cleanup session
req("DELETE", "/api/profile")
print("SMOKE_E2E_PASSED")
PY
