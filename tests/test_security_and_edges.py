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
    assert is_safe_public_url("http://127.0.0.1:8000", resolve_dns=False) is False
    assert is_safe_public_url("http://169.254.169.254/latest/meta-data", resolve_dns=False) is False
    assert is_safe_public_url("http://192.168.1.10/", resolve_dns=False) is False
    assert is_safe_public_url("http://10.0.0.5/", resolve_dns=False) is False
    assert is_safe_public_url("http://172.16.0.1/", resolve_dns=False) is False
    assert is_safe_public_url("http://localhost:7860", resolve_dns=False) is False
    assert is_safe_public_url("file:///etc/passwd", resolve_dns=False) is False
    assert is_safe_public_url("https://[::1]/", resolve_dns=False) is False
    assert is_safe_public_url("https://[fc00::1]/", resolve_dns=False) is False
    assert is_safe_public_url("https://[fe80::1]/", resolve_dns=False) is False
    assert is_safe_public_url("http://[::ffff:127.0.0.1]/", resolve_dns=False) is False
    assert is_safe_public_url("http://[::127.0.0.1]/", resolve_dns=False) is False
    assert is_safe_public_url("http://[64:ff9b::127.0.0.1]/", resolve_dns=False) is False
    assert is_safe_public_url("http://[2002:7f00:1::]/", resolve_dns=False) is False
    assert is_safe_public_url("http://100.64.0.1/", resolve_dns=False) is False
    assert is_safe_public_url("http://0177.0.0.1/", resolve_dns=False) is False
    assert is_safe_public_url("http://0x7f.0.0.1/", resolve_dns=False) is False
    assert is_safe_public_url("https://example.com:8443/", resolve_dns=False) is False
    assert is_safe_public_url("https://user:pass@example.com/", resolve_dns=False) is False
    assert is_safe_public_url("http://%31%32%37.0.0.1/", resolve_dns=False) is False
    assert is_safe_public_url("https://example.com\\@127.0.0.1/", resolve_dns=False) is False

    from email_finder import finder
    from backend import main as backend_main

    # Avoid live network in offline sandbox while preserving real syntax validation
    monkeypatch.setattr(finder, "lookup_mx", lambda domain: (True, ["aspmx.l.google.com"], "Google Workspace"))
    monkeypatch.setattr(
        backend_main,
        "is_safe_public_url",
        lambda url, resolve_dns=True, allowed_domain=None: finder.is_safe_public_url(
            url, resolve_dns=False, allowed_domain=allowed_domain
        ),
    )

    with TestClient(app) as client:
        for bad_url in (
            "file:///etc/passwd",
            "http://127.0.0.1:8000",
            "http://100.64.0.1",
            "https://[::1]/",
            "https://signoz.io:8443",
        ):
            r = client.post(
                "/api/email-finder/check",
                json={"founder_name": "Pranay Prateek", "website": bad_url, "check_public_page": True},
            )
            assert r.status_code == 400, f"Expected 400 for {bad_url}"

        # Unknown founder_id must return 404 rather than using attacker-supplied website
        missing = client.post(
            "/api/email-finder/check",
            json={
                "founder_id": "does-not-exist",
                "founder_name": "Attacker Name",
                "website": "https://evil-attacker.example",
                "check_public_page": False,
            },
        )
        assert missing.status_code == 404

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


def test_ssrf_connection_pinning_and_redirect_blocking(monkeypatch):
    import socket
    import httpcore
    import httpx
    import pytest
    from email_finder import finder

    backend = finder._SafePublicNetworkBackend()

    # Private / loopback DNS resolution (including DNS rebinding / IPv4-mapped IPv6) must abort at TCP connect
    for bad_ip in ("127.0.0.1", "10.0.0.5", "169.254.169.254", "100.64.0.1", "::1", "::ffff:127.0.0.1"):
        monkeypatch.setattr(
            socket,
            "getaddrinfo",
            lambda h, p, type=0, _ip=bad_ip: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (_ip, p))],
        )
        with pytest.raises(httpcore.ConnectError):
            backend.connect_tcp("rebind.example.com", 443)

    # Non-80/443 ports must fail before DNS/socket
    with pytest.raises(httpcore.ConnectError):
        backend.connect_tcp("example.com", 22)

    # Public IP must pin connect_tcp directly to the validated IP (preventing TOCTOU/rebinding)
    seen_targets = []
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda h, p, type=0: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", p))],
    )
    monkeypatch.setattr(
        httpcore.SyncBackend,
        "connect_tcp",
        lambda self, host, port, timeout=None, local_address=None, socket_options=None: seen_targets.append((host, port)),
    )
    backend.connect_tcp("example.com", 443)
    assert seen_targets == [("93.184.216.34", 443)]

    # Redirects to loopback or unrelated hosts must be dropped by _safe_fetch_text
    calls = []

    class _FakeResp:
        def __init__(self, status_code, location=None, body=b"ok"):
            self.status_code = status_code
            self.headers = {"location": location} if location else {}
            self._body = body
            self.encoding = "utf-8"

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def iter_bytes(self):
            yield self._body

    class _RedirectClient:
        def stream(self, method, url):
            calls.append(url)
            if "loopback-redir" in url:
                return _FakeResp(302, "http://127.0.0.1:8000/secret")
            if "cross-domain" in url:
                return _FakeResp(302, "https://attacker-other.com/about")
            if "loop-" in url:
                return _FakeResp(302, "https://signoz.io/loop-next")
            return _FakeResp(200, body=b"x" * (finder.MAX_RESPONSE_BYTES + 2048))

    assert finder._safe_fetch_text(_RedirectClient(), "https://signoz.io/loopback-redir", allowed_domain="signoz.io") == (0, "")
    assert "http://127.0.0.1:8000/secret" not in calls

    assert finder._safe_fetch_text(_RedirectClient(), "https://signoz.io/cross-domain", allowed_domain="signoz.io") == (0, "")
    assert "https://attacker-other.com/about" not in calls

    # Excessive redirect loop terminates safely
    assert finder._safe_fetch_text(_RedirectClient(), "https://signoz.io/loop-0", allowed_domain="signoz.io") == (0, "")

    # Oversized body is capped strictly at MAX_RESPONSE_BYTES
    st, txt = finder._safe_fetch_text(_RedirectClient(), "https://signoz.io/big", allowed_domain="signoz.io")
    assert st == 200 and len(txt) == finder.MAX_RESPONSE_BYTES


def test_session_header_validation_and_security_headers():
    with TestClient(app) as client:
        # Missing X-Session-Id must be rejected on all session-scoped routes (no default-session fallback)
        assert client.get("/api/profile").status_code == 400
        assert client.post("/api/profile/confirm", json=client.get("/api/profile/sample").json()).status_code == 400
        assert client.delete("/api/profile").status_code == 400
        assert client.get("/api/emails").status_code == 400
        assert client.post("/api/emails/generate", json={"founder_ids": ["pranay-prateek"], "tone": "friendly"}).status_code == 400
        assert client.get("/api/outreach").status_code == 400
        assert client.post("/api/outreach", json={"founder_id": "pranay-prateek", "status": "Drafted"}).status_code == 400
        assert client.get("/api/outreach/export.csv").status_code == 400

        # Genuinely public routes work without X-Session-Id
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/profile/sample").status_code == 200
        assert client.get("/api/filters").status_code == 200
        assert client.get("/api/founders?limit=2").json()["has_profile"] is False
        assert client.get("/api/founders/pranay-prateek").status_code == 200

        # Invalid X-Session-Id values must be rejected everywhere
        for bad_sid in ("short", "../admin", "bad session!", "a;drop table", "   "):
            assert client.get("/api/profile", headers={"X-Session-Id": bad_sid}).status_code == 400
            if bad_sid.strip():
                assert client.get("/api/founders", headers={"X-Session-Id": bad_sid}).status_code == 400

        ok = client.get("/api/health")
        assert ok.status_code == 200
        assert ok.headers.get("x-content-type-options") == "nosniff"
        assert ok.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
        assert "no-store" in ok.headers.get("cache-control", "")

        # CORS allows localhost dev & production origins and never reflects arbitrary evil origin
        preflight_ok = client.options(
            "/api/health",
            headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
        )
        assert preflight_ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
        preflight_prod = client.options(
            "/api/health",
            headers={"Origin": "https://foundrping.onrender.com", "Access-Control-Request-Method": "GET"},
        )
        assert preflight_prod.headers.get("access-control-allow-origin") == "https://foundrping.onrender.com"
        preflight_evil = client.options(
            "/api/health",
            headers={"Origin": "https://evil-attacker.example", "Access-Control-Request-Method": "GET"},
        )
        assert "access-control-allow-origin" not in preflight_evil.headers


def test_real_httpx_client_ssrf_integration_and_upload_magic_bytes(monkeypatch):
    import httpcore
    import socket
    from email_finder import finder

    # Verify real httpx.Client from _make_safe_http_client uses SafePublicNetworkBackend & follow_redirects=False
    real_client = finder._make_safe_http_client()
    assert real_client.follow_redirects is False
    assert real_client.trust_env is False
    assert isinstance(real_client._transport._pool._network_backend, finder._SafePublicNetworkBackend)

    # DNS resolving to private IP inside real httpx.Client.stream fails cleanly at network backend connect_tcp
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda h, p, type=0: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", p))],
    )
    import pytest
    with real_client:
        with pytest.raises(Exception):
            finder._safe_fetch_text(real_client, "http://metadata-rebind.example.com/latest", allowed_domain="metadata-rebind.example.com")

    # Magic-byte validation rejects disguised PDF/DOCX uploads & oversized JSON body
    with TestClient(app) as client:
        assert client.post("/api/profile/parse", files={"file": ("fake.pdf", b"not a real pdf binary", "application/pdf")}).status_code == 400
        assert client.post("/api/profile/parse", files={"file": ("fake.docx", b"not a zip archive", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}).status_code == 400
        huge = client.post(
            "/api/profile/parse-text",
            content=b'{"raw_text":"' + (b"a" * (1024 * 1024 + 64)) + b'"}',
            headers={"Content-Type": "application/json"},
        )
        assert huge.status_code == 413
