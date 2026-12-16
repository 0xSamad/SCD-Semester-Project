"""Tests for article bookmarking in NewsHub."""

from __future__ import annotations

from datetime import datetime, timezone

from newshub.news import Article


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
