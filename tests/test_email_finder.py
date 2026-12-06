"""Tests for email_finder syntax, disposable/role filters, and mocked MX lookup."""

from types import SimpleNamespace

from email_finder import finder


def test_syntax_and_role_filters():
    assert finder.is_valid_syntax("tanmai@hasura.io")
    assert not finder.is_valid_syntax("not an email")
    assert finder.is_disposable_or_role("info@hasura.io")
    assert finder.is_disposable_or_role("test@mailinator.com")
    assert not finder.is_disposable_or_role("tanmai@hasura.io")


def test_pattern_generation_and_mx_confidence(monkeypatch):
    def fake_resolve(domain, rtype):
        assert domain == "example-startup.in"
        assert rtype == "MX"
        return [SimpleNamespace(preference=1, exchange="aspmx.l.google.com.")]

    monkeypatch.setattr(finder.dns.resolver.Resolver, "resolve", lambda self, d, t: fake_resolve(d, t))

    report = finder.verify_founder_emails(
        founder_name="Pranay Prateek",
        website="https://www.example-startup.in",
        enable_smtp_probe=False,
        check_public_page=False,
    )
    assert report.mx_ok is True
    assert report.mx_provider == "Google Workspace"
    assert report.best_confidence == "pattern+MX-ok"
    assert report.candidates[0].email == "pranay@example-startup.in"
    assert report.candidates[1].email == "pranay.prateek@example-startup.in"
    # Never claims confirmed when only pattern+MX
    assert all(c.confidence != "verified-public" for c in report.candidates)
