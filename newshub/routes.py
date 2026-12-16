"""Web routes for NewsHub."""

from __future__ import annotations

from urllib.parse import urlsplit

from flask import Blueprint, current_app, redirect, render_template, request, session, url_for

from .bookmarks import get_bookmarks, toggle_bookmark
from .news import (
    CATEGORIES,
    Article,
    NewsError,
    _clean_text,
    _is_http_url,
    _parse_datetime,
    fetch_search_results,
    fetch_top_headlines,
)

bp = Blueprint("main", __name__)

MAX_QUERY_LENGTH = 100


def _safe_redirect_target(next_url: str | None) -> str:
    """Allow only relative internal paths for post-action redirects."""
    if not next_url:
        return url_for("main.index")
    parts = urlsplit(next_url)
    if parts.scheme or parts.netloc or not next_url.startswith("/"):
        return url_for("main.index")
    return next_url


@bp.get("/")
def index():
    """Send visitors to the default news category."""
    return redirect(url_for("main.category", category="technology"))


@bp.get("/news")
def news_root():
    """Send visitors to the default news category."""
    return redirect(url_for("main.category", category="technology"))


@bp.get("/news/<category>")
def category(category: str):
    """Display the latest headlines for one news category."""
    if category not in CATEGORIES:
        return (
            render_template(
                "error.html",
                title="Category not found",
                message=(
                    "That news category does not exist. Choose Technology, "
                    "Sports, Business, or World."
                ),
                status_code=404,
            ),
            404,
        )

    articles = []
    error_message = None

    try:
        articles = fetch_top_headlines(
            category,
            api_key=current_app.config.get("NEWS_API_KEY", ""),
            page_size=current_app.config.get("NEWS_PAGE_SIZE", 12),
            timeout=current_app.config.get("NEWS_REQUEST_TIMEOUT", 10),
        )
    except NewsError as exc:
        error_message = str(exc)

    return render_template(
        "news.html",
        active_category=category,
        category_label=CATEGORIES[category]["label"],
        articles=articles,
        error_message=error_message,
    )


@bp.get("/search")
def search():
    """Search recent articles by keyword."""
    query = request.args.get("q", "").strip()[:MAX_QUERY_LENGTH]
    articles = []
    error_message = None

    if query:
        try:
            articles = fetch_search_results(
                query,
                api_key=current_app.config.get("NEWS_API_KEY", ""),
                page_size=current_app.config.get("NEWS_PAGE_SIZE", 12),
                timeout=current_app.config.get("NEWS_REQUEST_TIMEOUT", 10),
            )
        except NewsError as exc:
            error_message = str(exc)

    return render_template(
        "search.html",
        query=query,
        articles=articles,
        error_message=error_message,
    )


@bp.get("/bookmarks")
def bookmarks():
    """Display articles saved by the user for later reading."""
    saved_articles = get_bookmarks(session)
    return render_template(
        "bookmarks.html",
        active_page="bookmarks",
        articles=saved_articles,
    )


@bp.post("/bookmarks/toggle")
def bookmark_toggle():
    """Save or remove an article bookmark and return to the current page."""
    title = _clean_text(request.form.get("title"))
    url = _clean_text(request.form.get("url"))
    redirect_to = _safe_redirect_target(request.form.get("next"))

    if title and _is_http_url(url):
        image_url = _clean_text(request.form.get("image_url"))
        article = Article(
            title=title,
            source=_clean_text(request.form.get("source")) or "Unknown source",
            url=url,
            description=_clean_text(request.form.get("description")),
            published_at=_parse_datetime(request.form.get("published_at")),
            image_url=image_url if _is_http_url(image_url) else None,
        )
        toggle_bookmark(session, article)

    return redirect(redirect_to)
