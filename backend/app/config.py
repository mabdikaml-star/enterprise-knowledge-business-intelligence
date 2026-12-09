"""
backend/app/config.py
---------------------
Configuration for the EKBI Flask application.

Values are read from environment variables (see `.env.example`) so the same
code runs on a developer machine (SQLite) and a server (PostgreSQL) without
code changes.
"""

import os
import secrets
from datetime import timedelta

from dotenv import load_dotenv

# Project root = the folder that contains backend/, database/, frontend/ ...
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load .env if present (never committed — see .gitignore)
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _database_uri() -> str:
    """DATABASE_URL wins; otherwise fall back to SQLite in the project root."""
    url = os.getenv("DATABASE_URL")
    if url:
        return url
    return "sqlite:///" + os.path.join(BASE_DIR, "ekbi.db")


DEFAULT_SECRET_KEY = "dev-only-change-me-in-production"


def _secret_key() -> str:
    """
    Return a secret key that is stable across every worker process.

    If SECRET_KEY is set in the environment it wins. Otherwise a key is generated
    once and written to `.secret_key` in the project folder, so that all gunicorn
    workers (and every restart) sign sessions with the same key. Without this, two
    workers each invent their own key, sessions are rejected half the time and
    every CSRF-protected form fails — which is exactly what happened on the first
    deployment.
    """
    from_env = os.getenv("SECRET_KEY")
    if from_env:
        return from_env

    key_file = os.path.join(BASE_DIR, ".secret_key")
    try:
        if os.path.exists(key_file):
            with open(key_file, "r", encoding="utf-8") as handle:
                stored = handle.read().strip()
            if stored:
                return stored
        generated = secrets.token_hex(32)
        with open(key_file, "w", encoding="utf-8") as handle:
            handle.write(generated)
        return generated
    except OSError:
        return DEFAULT_SECRET_KEY


class Config:
    """Base configuration shared by every environment."""

    # --- Flask core -------------------------------------------------------
    SECRET_KEY = _secret_key()

    # --- Database ---------------------------------------------------------
    SQLALCHEMY_DATABASE_URI = _database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # --- Sessions & cookies (POPIA-aware hardening) -----------------------
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True          # JS cannot read the session cookie
    SESSION_COOKIE_SAMESITE = "Lax"         # blocks most CSRF-style cookie sends
    REMEMBER_COOKIE_HTTPONLY = True

    # --- Forms / CSRF -----------------------------------------------------
    WTF_CSRF_ENABLED = os.getenv("WTF_CSRF_ENABLED", "1") != "0"

    # --- Preview / iframe embedding ---------------------------------------
    # When the app is embedded in a cross-site iframe (Arena's live preview),
    # SameSite=Lax cookies are not sent and the session can never be established.
    # Preview mode switches to SameSite=None + Secure, which modern browsers
    # accept over HTTPS. Off by default so local development keeps Lax cookies.
    EKBI_PREVIEW_MODE = os.getenv("EKBI_PREVIEW_MODE", "0") == "1"

    # --- Framing / clickjacking -------------------------------------------
    # Development may embed the app in a preview iframe; production must not.
    EKBI_ALLOW_FRAMING = os.getenv("EKBI_ALLOW_FRAMING", "0") == "1"

    # --- File uploads (Knowledge Portal, Phase 7) --------------------------
    EKBI_UPLOAD_FOLDER = os.path.join(BASE_DIR, "backend", "uploads", "documents")
    MAX_CONTENT_LENGTH = 6 * 1024 * 1024      # request cap, slightly above the 5 MB file limit

    # --- JSON -------------------------------------------------------------
    JSON_SORT_KEYS = False


class DevelopmentConfig(Config):
    DEBUG = True
    # Allows the running app to be embedded in a demo/preview iframe.
    EKBI_ALLOW_FRAMING = True


class TestingConfig(Config):
    TESTING = True
    DEBUG = False
    WTF_CSRF_ENABLED = False            # tests drive endpoints directly
    SECRET_KEY = "testing-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "ekbi.db")


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True        # HTTPS only
    EKBI_ALLOW_FRAMING = False          # clickjacking protection on


def get_config(name: str | None = None):
    """Return a config class by name, defaulting to FLASK_ENV/Development."""
    name = name or os.getenv("FLASK_ENV", "development")
    return {
        "development": DevelopmentConfig,
        "testing": TestingConfig,
        "production": ProductionConfig,
    }.get(name, DevelopmentConfig)
