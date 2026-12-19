"""Tests for article bookmarking in NewsHub."""

from __future__ import annotations

from datetime import datetime, timezone

from newshub.bookmarks import (
    bookmark_sources,
    bookmarks_to_markdown,
    filter_bookmarks,
)
from newshub.news import Article


def _saved_article_payload(url: str = "https://example.com/saved-tech") -> dict[str, str]:
    return {
        "title": "Saved Tech Headline",
        "source": "Tech Daily",
        "url": url,
        "description": "An article worth reading later.",
        "published_at": "2026-12-16T10:30:00+00:00",
        "image_url": "https://example.com/image.jpg",
        "next": "/news/technology",
    }


def test_bookmarks_page_shows_empty_state_initially(client):
    response = client.get("/bookmarks")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "No bookmarked articles yet" in body


def test_toggle_bookmark_saves_and_removes_article(client):
    payload = {
        "title": "Saved Tech Headline",
        "source": "Tech Daily",
        "url": "https://example.com/saved-tech",
        "description": "An article worth reading later.",
        "published_at": "2026-12-16T10:30:00+00:00",
        "image_url": "https://example.com/image.jpg",
        "next": "/news/technology",
    }

    save_response = client.post("/bookmarks/toggle", data=payload)
    assert save_response.status_code == 302
    assert save_response.headers["Location"].endswith("/news/technology")

    bookmarks_page = client.get("/bookmarks")
    body = bookmarks_page.get_data(as_text=True)
    assert bookmarks_page.status_code == 200
    assert "Saved Tech Headline" in body
    assert "Tech Daily" in body
    assert "Bookmarks (1)" in body

    remove_response = client.post("/bookmarks/toggle", data=payload)
    assert remove_response.status_code == 302

    empty_page = client.get("/bookmarks")
    assert "No bookmarked articles yet" in empty_page.get_data(as_text=True)


def test_toggle_bookmark_ignores_invalid_url(client):
    response = client.post(
        "/bookmarks/toggle",
        data={
            "title": "Bad Link",
            "url": "javascript:alert(1)",
            "next": "https://evil.example.com",
        },
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/"

    bookmarks_page = client.get("/bookmarks")
    assert "Bad Link" not in bookmarks_page.get_data(as_text=True)


def test_category_page_marks_bookmarked_articles_as_saved(client, monkeypatch):
    sample = Article(
        title="Bookmarked Story",
        source="World Desk",
        url="https://example.com/world-story",
        published_at=datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc),
    )
    monkeypatch.setattr(
        "newshub.routes.fetch_top_headlines", lambda *args, **kwargs: [sample]
    )

    client.post(
        "/bookmarks/toggle",
        data={
            "title": sample.title,
            "source": sample.source,
            "url": sample.url,
            "next": "/news/world",
        },
    )

    response = client.get("/news/world")
    body = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Saved" in body


def test_bookmarks_page_shows_export_and_clear_controls(client):
    client.post("/bookmarks/toggle", data=_saved_article_payload())

    response = client.get("/bookmarks")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "1 saved article in this session." in body
    assert "Export reading list" in body
    assert "Clear all" in body
    assert "data-confirm" in body


def test_export_bookmarks_returns_markdown_reading_list(client):
    client.post("/bookmarks/toggle", data=_saved_article_payload())

    response = client.get("/bookmarks/export")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert response.mimetype == "text/markdown"
    assert (
        response.headers["Content-Disposition"]
        == 'attachment; filename="newshub-reading-list.md"'
    )
    assert "# NewsHub Reading List" in body
    assert "## [Saved Tech Headline](https://example.com/saved-tech)" in body
    assert "- **Source:** Tech Daily" in body
    assert "- **Published:** 16 Dec 2026 · 10:30 UTC" in body
    assert "An article worth reading later." in body


def test_export_empty_bookmarks_still_returns_markdown(client):
    response = client.get("/bookmarks/export")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert response.mimetype == "text/markdown"
    assert "# NewsHub Reading List" in body
    assert "No bookmarked articles saved yet." in body


def test_bookmarks_to_markdown_escapes_link_text_and_normalizes_whitespace():
    article = Article(
        title="Markdown [guide]\nfor readers",
        source="  Example   Source ",
        url="https://example.com/markdown",
        description="Line one\nline two",
    )

    markdown = bookmarks_to_markdown([article])

    assert r"## [Markdown \[guide\] for readers](https://example.com/markdown)" in markdown
    assert "- **Source:** Example Source" in markdown
    assert "Line one line two" in markdown


def test_clear_all_bookmarks_empties_the_reading_list(client):
    client.post("/bookmarks/toggle", data=_saved_article_payload("https://example.com/one"))
    client.post("/bookmarks/toggle", data=_saved_article_payload("https://example.com/two"))

    response = client.post("/bookmarks/clear")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/bookmarks")

    page = client.get("/bookmarks")
    body = page.get_data(as_text=True)
    assert "No bookmarked articles yet" in body
    assert "Bookmarks (2)" not in body
    assert "Export reading list" not in body


def test_filter_bookmarks_by_keyword_and_source():
    articles = [
        Article(
            title="Python 3.15 Released",
            source="Tech Daily",
            url="https://example.com/python",
            description="Faster interpreter improvements.",
        ),
        Article(
            title="Champions League Final",
            source="Sports Desk",
            url="https://example.com/football",
            description="Match preview and lineups.",
        ),
    ]

    assert bookmark_sources(articles) == ["Sports Desk", "Tech Daily"]
    assert [a.url for a in filter_bookmarks(articles, query="python")] == [
        "https://example.com/python"
    ]
    assert [a.url for a in filter_bookmarks(articles, source="Sports Desk")] == [
        "https://example.com/football"
    ]
    assert filter_bookmarks(articles, query="python", source="Sports Desk") == []


def test_bookmarks_page_filters_by_query_and_source(client):
    client.post(
        "/bookmarks/toggle",
        data={
            **_saved_article_payload("https://example.com/tech-1"),
            "title": "AI Chips Breakthrough",
            "source": "Tech Daily",
        },
    )
    client.post(
        "/bookmarks/toggle",
        data={
            **_saved_article_payload("https://example.com/sports-1"),
            "title": "Derby Match Report",
            "source": "Sports Desk",
        },
    )

    by_query = client.get("/bookmarks?q=chips")
    query_body = by_query.get_data(as_text=True)
    assert by_query.status_code == 200
    assert "AI Chips Breakthrough" in query_body
    assert "Derby Match Report" not in query_body
    assert "Showing 1 of 2 saved articles." in query_body
    assert 'id="site-search" type="search" name="q" value=""' in query_body

    by_source = client.get("/bookmarks?source=Sports%20Desk")
    source_body = by_source.get_data(as_text=True)
    assert by_source.status_code == 200
    assert "Derby Match Report" in source_body
    assert "AI Chips Breakthrough" not in source_body

    no_match = client.get("/bookmarks?q=nonexistent")
    assert "No matching bookmarks" in no_match.get_data(as_text=True)
