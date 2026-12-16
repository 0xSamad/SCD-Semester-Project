"""Tests for the NewsHub web routes."""

from __future__ import annotations

from datetime import datetime, timezone

from newshub.news import Article, NewsConfigurationError, NewsServiceError


def test_home_redirects_to_default_category(client):
    response = client.get("/")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/news/technology")


def test_news_root_redirects_to_default_category(client):
    response = client.get("/news")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/news/technology")


def test_category_page_lists_articles(client, monkeypatch):
    sample = Article(
        title="A test headline",
        source="Test Source",
        url="https://example.com/test-story",
        description="A short test description.",
        published_at=datetime(2026, 12, 14, 9, 15, tzinfo=timezone.utc),
        image_url="https://example.com/test-image.jpg",
    )
    monkeypatch.setattr(
        "newshub.routes.fetch_top_headlines", lambda *args, **kwargs: [sample]
    )

    response = client.get("/news/sports")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Sports" in body
    assert "A test headline" in body
    assert "Test Source" in body
    assert "https://example.com/test-story" in body
    assert "Read full article" in body


def test_category_page_shows_error_message(client, monkeypatch):
    def raise_error(*args, **kwargs):
        raise NewsConfigurationError(
            "NewsAPI key is not configured. Add NEWS_API_KEY to your .env file."
        )

    monkeypatch.setattr("newshub.routes.fetch_top_headlines", raise_error)

    response = client.get("/news/business")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "NewsAPI key is not configured" in body
    assert "newsapi.org/register" in body


def test_category_page_shows_empty_state(client, monkeypatch):
    monkeypatch.setattr(
        "newshub.routes.fetch_top_headlines", lambda *args, **kwargs: []
    )

    response = client.get("/news/world")

    assert response.status_code == 200
    assert "No headlines right now" in response.get_data(as_text=True)


def test_unknown_category_returns_404(client):
    response = client.get("/news/weather")

    assert response.status_code == 404
    assert "Category not found" in response.get_data(as_text=True)


def test_search_page_prompts_for_keyword(client):
    response = client.get("/search")

    assert response.status_code == 200
    assert "Start with a keyword" in response.get_data(as_text=True)


def test_search_page_lists_results(client, monkeypatch):
    sample = Article(
        title="Search result headline",
        source="Search Source",
        url="https://example.com/search-story",
        description="A matching story.",
        published_at=datetime(2026, 12, 15, 8, 0, tzinfo=timezone.utc),
    )
    calls = {}

    def fake_search(query, **kwargs):
        calls["query"] = query
        return [sample]

    monkeypatch.setattr("newshub.routes.fetch_search_results", fake_search)

    response = client.get("/search?q=flask")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert calls["query"] == "flask"
    assert "Results for" in body
    assert "flask" in body
    assert "Search result headline" in body
    assert "https://example.com/search-story" in body
    assert "Refresh" in body


def test_search_page_trims_the_query(client, monkeypatch):
    calls = {}

    def fake_search(query, **kwargs):
        calls["query"] = query
        return []

    monkeypatch.setattr("newshub.routes.fetch_search_results", fake_search)

    client.get("/search?q=  sports  ")

    assert calls["query"] == "sports"


def test_search_page_shows_empty_state(client, monkeypatch):
    monkeypatch.setattr(
        "newshub.routes.fetch_search_results", lambda *args, **kwargs: []
    )

    response = client.get("/search?q=unknown-topic")

    assert response.status_code == 200
    assert "No matching headlines" in response.get_data(as_text=True)


def test_search_page_shows_error_message(client, monkeypatch):
    def raise_error(*args, **kwargs):
        raise NewsServiceError("The news service rejected the request.")

    monkeypatch.setattr("newshub.routes.fetch_search_results", raise_error)

    response = client.get("/search?q=flask")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "News could not be loaded" in body
    assert "The news service rejected the request." in body


def test_unknown_page_returns_404(client):
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert "Page not found" in response.get_data(as_text=True)
