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

def bookmark_sources(articles: list[Article]) -> list[str]:
    """Return sorted unique source names from a list of bookmarked articles."""
    unique = {article.source for article in articles if article.source}
    return sorted(unique, key=str.lower)


def filter_bookmarks(
    articles: list[Article],
    query: str = "",
    source: str = "",
) -> list[Article]:
    """Filter bookmarked articles by keyword and/or exact source name."""
    normalized_query = " ".join(query.lower().split())
    normalized_source = source.strip().lower()

    results: list[Article] = []
    for article in articles:
        if normalized_source and article.source.lower() != normalized_source:
            continue
        if normalized_query:
            haystack = f"{article.title} {article.description} {article.source}".lower()
            if normalized_query not in haystack:
                continue
        results.append(article)
    return results

def clear_bookmarks(session_store: MutableMapping[str, object]) -> None:
    """Remove every bookmarked article from the session."""
    session_store.pop(SESSION_KEY, None)


def bookmarks_to_markdown(articles: list[Article]) -> str:
    """Build a portable Markdown reading list from bookmarked articles."""
    lines = ["# NewsHub Reading List", ""]
    count = len(articles)
    if count == 0:
        lines.append("_No bookmarked articles saved yet._")
        return "\n".join(lines) + "\n"

    lines.append(f"_{count} saved article{'s' if count != 1 else ''}._")
    lines.append("")

    for article in articles:
        title = _single_line(article.title)
        source = _single_line(article.source)
        lines.append(f"## [{_escape_link_text(title)}]({article.url})")
        lines.append("")
        lines.append(f"- **Source:** {source}")
        if article.published_at is not None:
            published = article.published_at.strftime("%d %b %Y · %H:%M UTC")
            lines.append(f"- **Published:** {published}")
        lines.append("")

        description = _single_line(article.description)
        if description:
            lines.append(description)
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _single_line(text: str) -> str:
    """Collapse whitespace so a value fits neatly in a Markdown list."""
    return " ".join(text.split())


def _escape_link_text(text: str) -> str:
    """Escape characters that would break a Markdown link label."""
    return text.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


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
