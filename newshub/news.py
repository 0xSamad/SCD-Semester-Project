"""News retrieval and normalization for NewsHub.

The application uses NewsAPI.org by default. World News API can supply the same
article and pagination data when configured as the provider.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable
from urllib.parse import urlsplit

import requests

NEWS_TOP_HEADLINES_ENDPOINT = "https://newsapi.org/v2/top-headlines"
NEWS_EVERYTHING_ENDPOINT = "https://newsapi.org/v2/everything"
WORLD_NEWS_SEARCH_ENDPOINT = "https://api.worldnewsapi.com/search-news"
DEFAULT_PAGE_SIZE = 12
DEFAULT_TIMEOUT = 10.0
MAX_PAGE = 100
USER_AGENT = "NewsHub/1.0 (Software Construction and Development project)"

# Public category names are part of our URL structure. NewsAPI.org uses
# "general" for World, while World News API leaves its category filter empty.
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


class ArticlePage(list[Article]):
    """One page of articles together with pagination metadata.

    This behaves like a regular list so existing callers can keep iterating
    over the returned articles, while the web layer can inspect ``page``,
    ``total_pages``, and the navigation flags.
    """

    def __init__(
        self,
        articles: Iterable[Article] = (),
        *,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
        total_results: int = 0,
    ) -> None:
        super().__init__(articles)
        self.page = _clamp_page(page)
        self.page_size = _clamp_page_size(page_size)
        self.total_results = _parse_total_results(total_results)

    @property
    def total_pages(self) -> int:
        """Return the number of pages the application can request."""
        if self.total_results <= 0:
            return 1
        return min(MAX_PAGE, math.ceil(self.total_results / self.page_size))

    @property
    def has_previous(self) -> bool:
        return self.page > 1

    @property
    def has_next(self) -> bool:
        return bool(self) and self.page < self.total_pages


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
    provider: str = "newsapi",
    api_key: str | None = None,
    page_size: int = DEFAULT_PAGE_SIZE,
    page: int = 1,
    timeout: float = DEFAULT_TIMEOUT,
    session: requests.Session | None = None,
) -> ArticlePage:
    """Fetch one page of the latest headlines for a category.

    The HTTP client and API key are injectable so tests can run without a live
    API key or network connection. The returned ``ArticlePage`` is a list of
    articles with pagination details attached.
    """
    try:
        api_category = CATEGORIES[category]["api_category"]
    except KeyError as exc:
        raise InvalidCategoryError(f"Unknown news category: {category}") from exc

    size = _clamp_page_size(page_size)
    current_page = _clamp_page(page)
    if provider == "worldnewsapi":
        filters = {"categories": category} if category != "world" else {}
        return _fetch_world_news(filters, api_key, size, current_page, timeout, session)

    params = {
        "category": api_category,
        "language": "en",
        "pageSize": size,
        "page": current_page,
    }
    articles, total_results = _fetch_articles(
        NEWS_TOP_HEADLINES_ENDPOINT,
        params,
        api_key=api_key,
        timeout=timeout,
        session=session,
    )
    return ArticlePage(
        articles,
        page=current_page,
        page_size=size,
        total_results=total_results,
    )


def fetch_search_results(
    query: str,
    *,
    provider: str = "newsapi",
    api_key: str | None = None,
    page_size: int = DEFAULT_PAGE_SIZE,
    page: int = 1,
    timeout: float = DEFAULT_TIMEOUT,
    session: requests.Session | None = None,
) -> ArticlePage:
    """Search recent articles for a keyword.

    Results are sorted newest first and can be paged with the ``page`` argument.
    """
    cleaned_query = query.strip()
    if not cleaned_query:
        raise InvalidQueryError("Enter a keyword to search for news.")

    size = _clamp_page_size(page_size)
    current_page = _clamp_page(page)
    if provider == "worldnewsapi":
        if len(cleaned_query) < 3:
            raise InvalidQueryError(
                "World News API searches need at least three characters."
            )
        return _fetch_world_news(
            {"text": cleaned_query}, api_key, size, current_page, timeout, session
        )

    params = {
        "q": cleaned_query,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": size,
        "page": current_page,
    }
    articles, total_results = _fetch_articles(
        NEWS_EVERYTHING_ENDPOINT,
        params,
        api_key=api_key,
        timeout=timeout,
        session=session,
    )
    return ArticlePage(
        articles,
        page=current_page,
        page_size=size,
        total_results=total_results,
    )


def _fetch_articles(
    endpoint: str,
    params: dict[str, object],
    *,
    api_key: str | None,
    timeout: float,
    session: requests.Session | None,
) -> tuple[list[Article], int]:
    """Request one endpoint and return its normalized articles and total count."""
    key = (
        api_key if api_key is not None else os.environ.get("NEWS_API_KEY", "")
    ).strip()
    if not key:
        raise NewsConfigurationError(
            "NewsAPI key is not configured. Add NEWS_API_KEY to your .env file."
        )

    payload, status = _request_json(
        endpoint, {**params, "apiKey": key}, {}, timeout, session
    )
    if status != 200 or payload.get("status") != "ok":
        message = payload.get("message") or "The news service rejected the request."
        raise NewsServiceError(str(message))

    articles = payload.get("articles")
    if not isinstance(articles, list):
        raise NewsServiceError("The news service returned an unexpected response.")

    normalized = [article for item in articles if (article := _normalize_article(item))]
    return normalized, _parse_total_results(payload.get("totalResults"))


def _fetch_world_news(
    filters: dict[str, str],
    api_key: str | None,
    page_size: int,
    page: int,
    timeout: float,
    session: requests.Session | None,
) -> ArticlePage:
    """Request and normalize one page from World News API."""
    key = (
        api_key if api_key is not None else os.environ.get("WORLD_NEWS_API_KEY", "")
    ).strip()
    if not key:
        raise NewsConfigurationError(
            "World News API key is not configured. Add WORLD_NEWS_API_KEY to your .env file."
        )

    params: dict[str, object] = {
        **filters,
        "language": "en",
        "sort": "publish-time",
        "sort-direction": "DESC",
        "offset": (page - 1) * page_size,
        "number": page_size,
    }
    payload, status = _request_json(
        WORLD_NEWS_SEARCH_ENDPOINT,
        params,
        {"x-api-key": key},
        timeout,
        session,
        allow_redirects=False,
    )
    if status != 200:
        error_messages = {
            401: "World News API rejected the configured API key.",
            402: "World News API quota exhausted or the request needs a different plan.",
            403: "World News API denied access. Check the API key and plan.",
            429: "World News API received too many requests. Wait a moment and try again.",
        }
        raise NewsServiceError(
            error_messages.get(status, f"World News API returned HTTP {status}.")
        )

    items = payload.get("news")
    if not isinstance(items, list):
        raise NewsServiceError("World News API returned an unexpected response.")
    articles = [article for item in items if (article := _normalize_world_article(item))]
    return ArticlePage(
        articles, page=page, page_size=page_size, total_results=payload.get("available", 0)
    )


def _request_json(
    endpoint: str,
    params: dict[str, object],
    headers: dict[str, str],
    timeout: float,
    session: requests.Session | None,
    *,
    allow_redirects: bool = True,
) -> tuple[dict[str, Any], int]:
    """Send a news request and decode its JSON object."""
    client = session if session is not None else requests
    try:
        response = client.get(
            endpoint,
            params=params,
            timeout=timeout,
            headers={"User-Agent": USER_AGENT, **headers},
            allow_redirects=allow_redirects,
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

    return payload, response.status_code


def _clamp_page(page: int) -> int:
    """Keep a requested page number inside a sensible range."""
    try:
        value = int(page)
    except (TypeError, ValueError):
        return 1
    return max(1, min(value, MAX_PAGE))


def _clamp_page_size(page_size: int) -> int:
    """Keep the requested page size inside the range NewsAPI accepts."""
    try:
        value = int(page_size)
    except (TypeError, ValueError):
        return DEFAULT_PAGE_SIZE
    return max(1, min(value, 100))


def _parse_total_results(value: Any) -> int:
    """Return a non-negative integer total, or zero when unavailable."""
    if isinstance(value, bool):
        return 0
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return 0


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


def _normalize_world_article(item: Any) -> Article | None:
    """Map World News API fields to the shared article format."""
    if not isinstance(item, dict):
        return None
    url = _clean_text(item.get("url"))
    try:
        hostname = urlsplit(url).hostname
    except ValueError:
        return None
    if not hostname:
        return None
    return _normalize_article(
        {
            "title": item.get("title"),
            "url": url,
            "source": {"name": hostname.removeprefix("www.")},
            "description": item.get("summary"),
            "urlToImage": item.get("image"),
            "publishedAt": item.get("publish_date"),
            "author": item.get("author"),
        }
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
