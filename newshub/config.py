"""Configuration for NewsHub.

Settings are read from environment variables so that API keys and other
environment-specific values stay out of the repository.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv

# Load a local .env file when one exists. The file is ignored by Git.
load_dotenv()


def _env_int(name: str, default: int) -> int:
    """Read an integer environment variable, falling back to a default."""
    try:
        return int(os.environ.get(name, ""))
    except (TypeError, ValueError):
        return default


class Config:
    """Default Flask configuration for the application."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "newshub-local-dev-secret-key")
    NEWS_PROVIDER = os.environ.get("NEWS_PROVIDER", "newsapi").strip().lower()
    NEWS_API_KEY = os.environ.get("NEWS_API_KEY", "").strip()
    WORLD_NEWS_API_KEY = os.environ.get("WORLD_NEWS_API_KEY", "").strip()
    NEWS_PAGE_SIZE = max(1, min(_env_int("NEWS_PAGE_SIZE", 12), 100))
    NEWS_REQUEST_TIMEOUT = max(1, _env_int("NEWS_REQUEST_TIMEOUT", 10))
