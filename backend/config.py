"""Application configuration loaded from environment variables with safe defaults."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'foundrping.db'}")
OLLAMA_URL = os.getenv("OLLAMA_URL", "").strip()
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b").strip()

# Safe-send SMTP settings: test-send ONLY sends to SMTP_TEST_TO_EMAIL, never to founders.
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587") or 587)
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASS = os.getenv("SMTP_PASS", "").strip()
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", "").strip()
SMTP_TEST_TO_EMAIL = os.getenv("SMTP_TEST_TO_EMAIL", "").strip()

# Email finder active SMTP probe is OFF by default.
EMAIL_FINDER_ENABLE_SMTP_PROBE = os.getenv("EMAIL_FINDER_ENABLE_SMTP_PROBE", "false").lower() == "true"

MAX_CV_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB limit for CV uploads
ALLOWED_CV_EXTENSIONS = {".pdf", ".docx"}
