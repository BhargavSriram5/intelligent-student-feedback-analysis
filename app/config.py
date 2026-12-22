"""Application configuration module.
Loads environment variables and configuration settings for Flask, SQLAlchemy,
and NLP models.
"""

from __future__ import annotations

import json
import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

# Base directory of the repository (parent of app/)
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# Ensure data directory exists
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Load environment variables from .env file if present
load_dotenv(BASE_DIR / ".env")


def get_tuned_thresholds() -> tuple[float, float]:
    """Retrieve tuned VADER thresholds from evaluation_report.json if available,

    otherwise fallback to environment variables or defaults.
    """
    report_file = DATA_DIR / "evaluation_report.json"
    if report_file.exists():
        try:
            with open(report_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                best_thresholds = data.get("best_thresholds", {})
                pos = best_thresholds.get("positive_threshold")
                neg = best_thresholds.get("negative_threshold")
                if pos is not None and neg is not None:
                    return float(pos), float(neg)
        except Exception:
            pass

    pos_env = float(os.getenv("VADER_POS_THRESHOLD", "0.05"))
    neg_env = float(os.getenv("VADER_NEG_THRESHOLD", "-0.05"))
    return pos_env, neg_env


class Config:
    """Base application configuration."""

    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", "student-feedback-nlp-secret-key-3489240"
    )

    @staticmethod
    def _database_uri() -> str:
        env_uri = os.getenv("DATABASE_URL")
        if env_uri:
            return env_uri
        # On Vercel the project folder is read-only; only /tmp is writable.
        if os.getenv("VERCEL") or os.getenv("VERCEL_ENV"):
            return "sqlite:////tmp/feedback.db"
        return f"sqlite:///{DATA_DIR / 'feedback.db'}"

    SQLALCHEMY_DATABASE_URI: str = _database_uri.__func__()
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False

    # Session settings
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Admin credentials
    ADMIN_USERNAME: str = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "adminpassword123")

    # NLP thresholds
    _pos, _neg = get_tuned_thresholds()
    VADER_POS_THRESHOLD: float = _pos
    VADER_NEG_THRESHOLD: float = _neg

    # Rate limiting (seconds between submissions per session)
    RATELIMIT_SECONDS: int = int(os.getenv("RATELIMIT_SECONDS", "2"))

    # Server settings
    PORT: int = int(os.getenv("PORT", "5000"))
    DEBUG: bool = os.getenv("FLASK_DEBUG", "0") in ("1", "true", "True")


class TestConfig(Config):
    """Configuration for testing."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    RATELIMIT_SECONDS = 0
