"""Centralised configuration for the dashboard."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(slots=True)
class Settings:
    """Application settings loaded from environment variables."""

    environment: str = os.getenv("APP_ENV", "local")
    ebay_marketplace_id: str = os.getenv("EBAY_MARKETPLACE_ID", "EBAY_US")
    country_filter: str = os.getenv("EBAY_ITEM_COUNTRY", "KR")
    oauth_token: str | None = os.getenv("EBAY_OAUTH_TOKEN")
    base_url: str = os.getenv("EBAY_BASE_URL", "https://api.ebay.com")
    default_query: str = os.getenv("EBAY_DEFAULT_QUERY", "")
    db_path: Path = Path(os.getenv("DASHBOARD_DB_PATH", "data/cache.db"))
    default_limit: int = int(os.getenv("EBAY_PAGE_SIZE", "200"))
    max_pages: int = int(os.getenv("EBAY_MAX_PAGES", "5"))
    timeout_seconds: int = int(os.getenv("HTTP_TIMEOUT", "30"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings."""

    settings = Settings()
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    return settings
