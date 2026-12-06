"""Honest, frugal founder email finding & verification ladder."""

from email_finder.finder import (
    EMAIL_PATTERNS,
    is_disposable_or_role,
    is_valid_syntax,
    lookup_mx,
    verify_founder_emails,
)

__all__ = [
    "EMAIL_PATTERNS",
    "is_disposable_or_role",
    "is_valid_syntax",
    "lookup_mx",
    "verify_founder_emails",
]
