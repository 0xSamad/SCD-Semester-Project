"""Session-backed article bookmarking for NewsHub."""

from __future__ import annotations

from datetime import datetime
from typing import MutableMapping

from .news import Article, _clean_text, _is_http_url, _parse_datetime

SESSION_KEY = "bookmarked_articles"
MAX_BOOKMARKS = 20


def get_bookmarks(session_store: MutableMapping[str, object]) -> list[Article]:
    """Return bookmarked articles from the user's session, newest first."""
    raw_items = session_store.get(SESSION_KEY)
    if not isinstance(raw_items, list):
        return []

    articles: list[Article] = []
    for item in raw_items:
        article = _deserialize_article(item)
        if article is not None:
            articles.append(article)
    return articles


def bookmarked_urls(session_store: MutableMapping[str, object]) -> set[str]:
    """Return the set of URLs currently bookmarked in the session."""
    return {article.url for article in get_bookmarks(session_store)}


def toggle_bookmark(
    session_store: MutableMapping[str, object],
    article: Article,
) -> bool:
    """Add or remove an article bookmark. Returns True if saved, False if removed."""
    existing = get_bookmarks(session_store)
    remaining = [item for item in existing if item.url != article.url]

    if len(remaining) < len(existing):
        session_store[SESSION_KEY] = [_serialize_article(item) for item in remaining]
        return False

    updated = [article, *remaining][:MAX_BOOKMARKS]
    session_store[SESSION_KEY] = [_serialize_article(item) for item in updated]
    return True


def _serialize_article(article: Article) -> dict[str, str | None]:
    """Convert an Article into a compact JSON-serializable dictionary."""
    return {
        "title": article.title[:240],
        "source": article.source[:100],
        "url": article.url,
        "description": article.description[:300],
        "published_at": (
            article.published_at.isoformat()
            if isinstance(article.published_at, datetime)
            else None
        ),
        "image_url": article.image_url,
    }


def _deserialize_article(item: object) -> Article | None:
    """Restore an Article from a stored session dictionary."""
    if not isinstance(item, dict):
        return None

    title = _clean_text(item.get("title"))
    url = _clean_text(item.get("url"))
    if not title or not _is_http_url(url):
        return None

    image_url = _clean_text(item.get("image_url"))
    return Article(
        title=title,
        source=_clean_text(item.get("source")) or "Unknown source",
        url=url,
        description=_clean_text(item.get("description")),
        published_at=_parse_datetime(item.get("published_at")),
        image_url=image_url if _is_http_url(image_url) else None,
    )
