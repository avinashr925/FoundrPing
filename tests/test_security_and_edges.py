"""Security, session isolation, CSV formula safety, SSRF, and validation edge tests."""

from fastapi.testclient import TestClient

from backend.main import app
from email_finder.finder import is_safe_public_url


def test_session_isolation_across_profile_emails_and_outreach():
    h_a = {"X-Session-Id": "session-alpha-iso"}
    h_b = {"X-Session-Id": "session-beta-iso"}

    with TestClient(app) as client:
        client.delete("/api/profile", headers=h_a)
        client.delete("/api/profile", headers=h_b)

        sample = client.get("/api/profile/sample").json()
        assert client.post("/api/profile/confirm", json=sample, headers=h_a).status_code == 200

        # Session B has no confirmed profile and cannot generate or read Session A's data
        assert client.get("/api/profile", headers=h_b).status_code == 404
        assert client.get("/api/emails", headers=h_b).json() == []
        assert client.get("/api/outreach", headers=h_b).json() == []

        ranked = client.get("/api/founders?limit=2", headers=h_a).json()["items"]
        fid = ranked[0]["founder"]["id"]
        emails_a = client.post(
            "/api/emails/generate",
            json={"founder_ids": [fid], "tone": "friendly", "use_ollama": False},
            headers=h_a,
        ).json()
        email_id = emails_a[0]["id"]

        outreach_a = client.post(
            "/api/outreach",
            json={"founder_id": fid, "status": "Sent", "notes": "Session A note"},
            headers=h_a,
        ).json()
        outreach_id = outreach_a["id"]

        # Cross-session access must return 404 / 400 and never modify Session A records
        assert (
            client.put(
                f"/api/emails/{email_id}",
                json={"subject": emails_a[0]["subject"], "body": emails_a[0]["body"]},
                headers=h_b,
            ).status_code
            == 404
        )
        assert (
            client.post(
                f"/api/emails/{email_id}/regenerate",
                json={"tone": "formal", "use_ollama": False},
                headers=h_b,
            ).status_code
            == 404
        )
        assert client.post(f"/api/emails/{email_id}/test-send", headers=h_b).status_code == 404
        assert client.patch(f"/api/outreach/{outreach_id}", json={"status": "Closed"}, headers=h_b).status_code == 404
        assert client.delete(f"/api/outreach/{outreach_id}", headers=h_b).status_code == 404
        assert "Session A note" not in client.get("/api/outreach/export.csv", headers=h_b).text

        # Session A's record remained intact
        assert client.get("/api/outreach", headers=h_a).json()[0]["status"] == "Sent"

        client.delete("/api/profile", headers=h_a)
        client.delete("/api/profile", headers=h_b)


def test_unconfirmed_session_cannot_edit_email_via_sample_fallback():
    """Clearing a session's confirmed profile must block PUT /api/emails/{id} instead of using sample fallback."""
    headers = {"X-Session-Id": "session-unconfirmed-guard"}
    with TestClient(app) as client:
        # Confirm a custom profile, generate an email, then remove profile row while preserving behavior check
        sample = client.get("/api/profile/sample").json()
        client.post("/api/profile/confirm", json=sample, headers=headers)
        ranked = client.get("/api/founders?limit=1", headers=headers).json()["items"]
        emails = client.post(
            "/api/emails/generate",
            json={"founder_ids": [ranked[0]["founder"]["id"]], "tone": "concise"},
            headers=headers,
        ).json()
        email_id = emails[0]["id"]

        # Unconfirm in DB directly to test missing-profile PUT guard
        from backend.database import SessionLocal
        from backend.models import UserProfile

        db = SessionLocal()
        try:
            row = db.get(UserProfile, headers["X-Session-Id"])
            row.confirmed = False
            db.commit()
        finally:
            db.close()

        upd = client.put(
            f"/api/emails/{email_id}",
            json={"subject": emails[0]["subject"], "body": emails[0]["body"]},
            headers=headers,
        )
        assert upd.status_code == 400
        client.delete("/api/profile", headers=headers)


def test_csv_formula_injection_and_date_validation():
    headers = {"X-Session-Id": "session-csv-safety"}
    with TestClient(app) as client:
        client.delete("/api/profile", headers=headers)
        sample = client.get("/api/profile/sample").json()
        client.post("/api/profile/confirm", json=sample, headers=headers)
        fid = client.get("/api/founders?limit=1", headers=headers).json()["items"][0]["founder"]["id"]

        # Invalid ISO date must be rejected (422)
        bad_date = client.post(
            "/api/outreach",
            json={"founder_id": fid, "status": "Sent", "next_followup_date": "12/25/2026"},
            headers=headers,
        )
        assert bad_date.status_code == 422

        # Dangerous spreadsheet formula prefixes must be escaped in exported CSV
        ok = client.post(
            "/api/outreach",
            json={
                "founder_id": fid,
                "status": "Drafted",
                "email_subject": "+SUM(1,2)",
                "notes": "=cmd|' /C calc'!A0",
            },
            headers=headers,
        )
        assert ok.status_code == 200
        csv_text = client.get("/api/outreach/export.csv", headers=headers).text
        assert "'=cmd" in csv_text
        assert "'+SUM(1,2)" in csv_text

        client.delete("/api/profile", headers=headers)


def test_email_finder_ssrf_and_authoritative_founder_website(monkeypatch):
    assert is_safe_public_url("http://127.0.0.1:8000") is False
    assert is_safe_public_url("http://169.254.169.254/latest/meta-data") is False
    assert is_safe_public_url("http://localhost:7860") is False
    assert is_safe_public_url("file:///etc/passwd") is False

    from email_finder import finder
    from backend import main as backend_main

    # Avoid live network in offline sandbox while testing endpoint behavior
    monkeypatch.setattr(finder, "lookup_mx", lambda domain: (True, ["aspmx.l.google.com"], "Google Workspace"))
    monkeypatch.setattr(backend_main, "is_safe_public_url", lambda url: url.startswith("http") and "127.0.0.1" not in url)

    with TestClient(app) as client:
        bad_scheme = client.post(
            "/api/email-finder/check",
            json={"founder_name": "Pranay Prateek", "website": "file:///etc/passwd", "check_public_page": True},
        )
        assert bad_scheme.status_code == 400

        # When founder_id is passed, server uses DB founder/startup website rather than attacker-supplied URL
        res = client.post(
            "/api/email-finder/check",
            json={
                "founder_id": "pranay-prateek",
                "founder_name": "Attacker Name",
                "website": "https://evil-attacker.example",
                "check_public_page": False,
            },
        )
        assert res.status_code == 200
        assert res.json()["domain"] == "signoz.io"
