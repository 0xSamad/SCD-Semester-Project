"""News retrieval and normalization for NewsHub.

The application uses the NewsAPI.org top-headlines endpoint for categories and
the everything endpoint for keyword searches. Keeping the HTTP and
response-parsing code in one module makes the web routes easy to test and lets
us swap in another provider later without changing the interface.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import requests

NEWS_TOP_HEADLINES_ENDPOINT = "https://newsapi.org/v2/top-headlines"
NEWS_EVERYTHING_ENDPOINT = "https://newsapi.org/v2/everything"
DEFAULT_PAGE_SIZE = 12
DEFAULT_TIMEOUT = 10.0
USER_AGENT = "NewsHub/0.1 (Software Construction and Development project)"

# Public category names are part of our URL structure. Each one maps to the
# category accepted by NewsAPI.org.
CATEGORIES: dict[str, dict[str, str]] = {
    "technology": {"label": "Technology", "api_category": "technology"},
    "sports": {"label": "Sports", "api_category": "sports"},
    "business": {"label": "Business", "api_category": "business"},
    "world": {"label": "World", "api_category": "general"},
}


class NewsError(Exception):
    """Base class for errors that the web layer can show to the user."""


class NewsConfigurationError(NewsError):
    """Raised when the news API key is missing."""


class InvalidCategoryError(NewsError):
    """Raised when a category is not one of the supported values."""


class NewsServiceError(NewsError):
    """Raised when the upstream news service fails or returns bad data."""


class InvalidQueryError(NewsError):
    """Raised when a search is submitted without a keyword."""


@dataclass(frozen=True)
class Article:
    """A news article normalized for the NewsHub interface."""

    title: str
    source: str
    url: str
    description: str = ""
    published_at: datetime | None = None
    image_url: str | None = None
    author: str | None = None


def categories() -> dict[str, str]:
    """Return a mapping of category slugs to display names."""
    return {slug: meta["label"] for slug, meta in CATEGORIES.items()}


def get_category_label(category: str) -> str:
    """Return the display label for a category."""
    try:
        return CATEGORIES[category]["label"]
    except KeyError as exc:
        raise InvalidCategoryError(f"Unknown news category: {category}") from exc


def fetch_top_headlines(
    category: str,
    *,
    api_key: str | None = None,
    page_size: int = DEFAULT_PAGE_SIZE,
    timeout: float = DEFAULT_TIMEOUT,
    session: requests.Session | None = None,
) -> list[Article]:
    """Fetch the latest headlines for one category.

    The HTTP client and API key are injectable so tests can run without a live
    API key or network connection.
    """
    try:
        api_category = CATEGORIES[category]["api_category"]
    except KeyError as exc:
        raise InvalidCategoryError(f"Unknown news category: {category}") from exc

    params = {
        "category": api_category,
        "language": "en",
        "pageSize": _clamp_page_size(page_size),
    }
    return _fetch_articles(
        NEWS_TOP_HEADLINES_ENDPOINT,
        params,
        api_key=api_key,
        timeout=timeout,
        session=session,
    )


def fetch_search_results(
    query: str,
    *,
    api_key: str | None = None,
    page_size: int = DEFAULT_PAGE_SIZE,
    timeout: float = DEFAULT_TIMEOUT,
    session: requests.Session | None = None,
) -> list[Article]:
    """Search recent articles for a keyword.

    NewsAPI.org recommends its everything endpoint for keyword searches. The
    results are sorted newest first so the search page matches the category
    pages.
    """
    cleaned_query = query.strip()
    if not cleaned_query:
        raise InvalidQueryError("Enter a keyword to search for news.")

    params = {
        "q": cleaned_query,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": _clamp_page_size(page_size),
    }
    return _fetch_articles(
        NEWS_EVERYTHING_ENDPOINT,
        params,
        api_key=api_key,
        timeout=timeout,
        session=session,
    )


def _fetch_articles(
    endpoint: str,
    params: dict[str, object],
    *,
    api_key: str | None,
    timeout: float,
    session: requests.Session | None,
) -> list[Article]:
    """Request one endpoint and return its normalized articles."""
    key = (
        api_key if api_key is not None else os.environ.get("NEWS_API_KEY", "")
    ).strip()
    if not key:
        raise NewsConfigurationError(
            "NewsAPI key is not configured. Add NEWS_API_KEY to your .env file."
        )

    client = session or requests.Session()
    try:
        response = client.get(
            endpoint,
            params={**params, "apiKey": key},
            timeout=timeout,
            headers={"User-Agent": USER_AGENT},
        )
    except requests.RequestException as exc:
        raise NewsServiceError(
            "Could not reach the news service. Check your connection and try again."
        ) from exc

    try:
        payload = response.json()
    except ValueError as exc:
        raise NewsServiceError(
            "The news service returned a response we could not read."
        ) from exc

    if not isinstance(payload, dict):
        raise NewsServiceError("The news service returned an unexpected response.")

    if response.status_code != 200 or payload.get("status") != "ok":
        message = payload.get("message") or "The news service rejected the request."
        raise NewsServiceError(str(message))

    articles = payload.get("articles")
    if not isinstance(articles, list):
        raise NewsServiceError("The news service returned an unexpected response.")

    normalized: list[Article] = []
    for item in articles:
        article = _normalize_article(item)
        if article is not None:
            normalized.append(article)
    return normalized


def _clamp_page_size(page_size: int) -> int:
    """Keep the requested page size inside the range NewsAPI accepts."""
    try:
        value = int(page_size)
    except (TypeError, ValueError):
        return DEFAULT_PAGE_SIZE
    return max(1, min(value, 100))


def _normalize_article(item: Any) -> Article | None:
    """Convert one NewsAPI article into an Article, or skip it if unusable."""
    if not isinstance(item, dict):
        return None

    title = _clean_text(item.get("title"))
    url = _clean_text(item.get("url"))
    if not title or title == "[Removed]" or not _is_http_url(url):
        return None

    source_data = item.get("source")
    source = (
        _clean_text(source_data.get("name")) if isinstance(source_data, dict) else ""
    )
    image_url = _clean_text(item.get("urlToImage"))

    return Article(
        title=title,
        source=source or "Unknown source",
        url=url,
        description=_clean_text(item.get("description")),
        published_at=_parse_datetime(item.get("publishedAt")),
        image_url=image_url if _is_http_url(image_url) else None,
        author=_clean_text(item.get("author")) or None,
    )


def _clean_text(value: Any) -> str:
    """Return a trimmed string, or an empty string for non-string values."""
    return value.strip() if isinstance(value, str) else ""


def _is_http_url(value: str) -> bool:
    """Only allow regular web links in article and image URLs."""
    return value.startswith("http://") or value.startswith("https://")


def _parse_datetime(value: Any) -> datetime | None:
    """Parse an ISO 8601 timestamp from the API into an aware datetime."""
    if not isinstance(value, str) or not value:
        return None

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed
