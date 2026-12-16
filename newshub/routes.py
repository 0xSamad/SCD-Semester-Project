"""Web routes for NewsHub."""

from __future__ import annotations

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from .news import CATEGORIES, NewsError, fetch_search_results, fetch_top_headlines

bp = Blueprint("main", __name__)

MAX_QUERY_LENGTH = 100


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
