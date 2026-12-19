"""Web routes for NewsHub."""

from __future__ import annotations

from urllib.parse import urlsplit

from flask import (
    Blueprint,
    Response,
    current_app,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .bookmarks import (
    bookmark_sources,
    bookmarks_to_markdown,
    clear_bookmarks,
    filter_bookmarks,
    get_bookmarks,
    toggle_bookmark,
)
from .news import (
    CATEGORIES,
    MAX_PAGE,
    Article,
    NewsConfigurationError,
    NewsError,
    _clean_text,
    _is_http_url,
    _parse_datetime,
    fetch_search_results,
    fetch_top_headlines,
)

bp = Blueprint("main", __name__)

MAX_QUERY_LENGTH = 100
SUGGESTED_TOPICS = (
    "Artificial intelligence",
    "Climate",
    "Stock market",
    "Champions League",
    "Space exploration",
)


def _news_options() -> dict:
    """Select the configured provider and its own credentials."""
    config = current_app.config
    provider = config["NEWS_PROVIDER"]
    key_names = {"newsapi": "NEWS_API_KEY", "worldnewsapi": "WORLD_NEWS_API_KEY"}
    if provider not in key_names:
        raise NewsConfigurationError(
            "Set NEWS_PROVIDER to newsapi or worldnewsapi in your .env file."
        )
    return {
        "provider": provider,
        "api_key": config[key_names[provider]],
        "page_size": config["NEWS_PAGE_SIZE"],
        "timeout": config["NEWS_REQUEST_TIMEOUT"],
    }


def _parse_page(raw_page: str | None) -> int:
    """Read a page query parameter, falling back to the first page."""
    try:
        page = int(raw_page or "1")
    except (TypeError, ValueError):
        return 1
    return max(1, min(page, MAX_PAGE))


def _pagination(
    result: list[Article],
    requested_page: int,
    endpoint: str,
    **route_values: str,
) -> dict[str, object]:
    """Build template data for previous/next links."""

    def page_url(page_number: int) -> str:
        values: dict[str, object] = dict(route_values)
        if page_number > 1:
            values["page"] = page_number
        return url_for(endpoint, **values)

    current_page = int(getattr(result, "page", requested_page))
    total_pages = max(current_page, int(getattr(result, "total_pages", 1)))
    has_previous = bool(getattr(result, "has_previous", current_page > 1))
    has_next = bool(getattr(result, "has_next", False))

    return {
        "current_page": current_page,
        "total_pages": total_pages,
        "has_previous": has_previous,
        "has_next": has_next,
        "previous_url": page_url(current_page - 1) if has_previous else None,
        "next_url": page_url(current_page + 1) if has_next else None,
        "first_page_url": page_url(1),
        "refresh_url": page_url(current_page),
    }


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

    page = _parse_page(request.args.get("page"))
    articles: list[Article] = []
    error_message = None

    try:
        articles = fetch_top_headlines(
            category,
            page=page,
            **_news_options(),
        )
    except NewsError as exc:
        error_message = str(exc)

    return render_template(
        "news.html",
        active_category=category,
        category_label=CATEGORIES[category]["label"],
        articles=articles,
        pagination=_pagination(articles, page, "main.category", category=category),
        error_message=error_message,
    )


@bp.get("/search")
def search():
    """Search recent articles by keyword."""
    query = request.args.get("q", "").strip()[:MAX_QUERY_LENGTH]
    page = _parse_page(request.args.get("page"))
    articles: list[Article] = []
    error_message = None

    if query:
        try:
            articles = fetch_search_results(
                query,
                page=page,
                **_news_options(),
            )
        except NewsError as exc:
            error_message = str(exc)

    return render_template(
        "search.html",
        query=query,
        articles=articles,
        pagination=_pagination(articles, page, "main.search", q=query),
        suggested_topics=SUGGESTED_TOPICS,
        error_message=error_message,
    )


@bp.get("/bookmarks")
def bookmarks():
    """Display articles saved by the user, with optional keyword/source filtering."""
    saved_articles = get_bookmarks(session)
    query = request.args.get("q", "").strip()[:MAX_QUERY_LENGTH]
    selected_source = request.args.get("source", "").strip()
    sources = bookmark_sources(saved_articles)
    filtered_articles = filter_bookmarks(
        saved_articles,
        query=query,
        source=selected_source,
    )

    return render_template(
        "bookmarks.html",
        active_page="bookmarks",
        articles=filtered_articles,
        total_count=len(saved_articles),
        sources=sources,
        query=query,
        selected_source=selected_source,
    )


@bp.get("/bookmarks/export")
def export_bookmarks():
    """Download the saved reading list as a Markdown file."""
    saved_articles = get_bookmarks(session)
    return Response(
        bookmarks_to_markdown(saved_articles),
        mimetype="text/markdown",
        headers={
            "Content-Disposition": 'attachment; filename="newshub-reading-list.md"'
        },
    )


@bp.post("/bookmarks/clear")
def clear_all_bookmarks():
    """Remove every bookmarked article from the current session."""
    clear_bookmarks(session)
    return redirect(url_for("main.bookmarks"))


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
