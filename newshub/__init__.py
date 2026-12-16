"""NewsHub application factory."""

from __future__ import annotations

from datetime import datetime

from flask import Flask, render_template, session

from .bookmarks import bookmarked_urls
from .config import Config
from .news import CATEGORIES


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the NewsHub Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    from .routes import bp

    app.register_blueprint(bp)

    @app.context_processor
    def inject_navigation() -> dict[str, object]:
        saved_urls = bookmarked_urls(session)
        return {
            "categories": {
                slug: meta["label"] for slug, meta in CATEGORIES.items()
            },
            "bookmarked_urls": saved_urls,
            "bookmark_count": len(saved_urls),
        }

    @app.template_filter("format_datetime")
    def format_datetime(value: datetime | None) -> str:
        if value is None:
            return "Date unavailable"
        return value.strftime("%d %b %Y · %H:%M UTC")

    @app.errorhandler(404)
    def page_not_found(_error):  # noqa: ANN001
        return (
            render_template(
                "error.html",
                title="Page not found",
                message="The page you are looking for does not exist.",
                status_code=404,
            ),
            404,
        )

    return app
