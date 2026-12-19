"""Tests for pagination, theme controls, and search suggestions."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from newshub.news import MAX_PAGE, Article, ArticlePage


def _sample_article() -> Article:
    return Article(
        title="Paged headline",
        source="Test Source",
        url="https://example.com/paged-story",
        description="A story on a later page.",
        published_at=datetime(2026, 12, 16, 9, 0, tzinfo=timezone.utc),
    )


def test_category_page_renders_previous_and_next_links(client, monkeypatch):
    calls = {}

    def fake_headlines(category, **kwargs):
        calls["category"] = category
        calls["page"] = kwargs["page"]
        return ArticlePage(
            [_sample_article()],
            page=2,
            page_size=5,
            total_results=12,
        )

    monkeypatch.setattr("newshub.routes.fetch_top_headlines", fake_headlines)

    response = client.get("/news/technology?page=2")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert calls == {"category": "technology", "page": 2}
    assert "Paged headline" in body
    assert "Page 2 of 3" in body
    assert 'href="/news/technology" rel="prev"' in body
    assert 'href="/news/technology?page=3" rel="next"' in body


def test_category_first_page_only_shows_next_link(client, monkeypatch):
    monkeypatch.setattr(
        "newshub.routes.fetch_top_headlines",
        lambda *args, **kwargs: ArticlePage(
            [_sample_article()],
            page=1,
            page_size=5,
            total_results=12,
        ),
    )

    response = client.get("/news/technology")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Page 1 of 3" in body
    assert 'rel="prev"' not in body
    assert 'href="/news/technology?page=2" rel="next"' in body
    assert 'href="/news/technology">Refresh</a>' in body


def test_last_requestable_page_has_no_next_link(client, monkeypatch):
    monkeypatch.setattr(
        "newshub.routes.fetch_top_headlines",
        lambda *args, **kwargs: ArticlePage(
            [_sample_article()],
            page=kwargs["page"],
            page_size=5,
            total_results=1000,
        ),
    )

    response = client.get(f"/news/technology?page={MAX_PAGE}")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert f"Page {MAX_PAGE} of {MAX_PAGE}" in body
    assert 'rel="prev"' in body
    assert 'rel="next"' not in body


@pytest.mark.parametrize(
    ("raw_page", "expected_page"),
    [
        ("2", 2),
        ("abc", 1),
        ("0", 1),
        ("-5", 1),
        ("999", 100),
    ],
)
def test_category_page_clamps_invalid_page_parameters(
    client, monkeypatch, raw_page, expected_page
):
    calls = {}

    def fake_headlines(category, **kwargs):
        calls["page"] = kwargs["page"]
        return ArticlePage([], page=kwargs["page"], page_size=5, total_results=0)

    monkeypatch.setattr("newshub.routes.fetch_top_headlines", fake_headlines)

    response = client.get(f"/news/technology?page={raw_page}")

    assert response.status_code == 200
    assert calls["page"] == expected_page


def test_category_empty_later_page_links_back_to_first_page(client, monkeypatch):
    monkeypatch.setattr(
        "newshub.routes.fetch_top_headlines",
        lambda *args, **kwargs: ArticlePage(
            [],
            page=2,
            page_size=5,
            total_results=12,
        ),
    )

    response = client.get("/news/technology?page=2")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "No more headlines" in body
    assert "Back to latest headlines" in body
    assert 'href="/news/technology"' in body


def test_search_page_keeps_query_in_pagination_links(client, monkeypatch):
    calls = {}

    def fake_search(query, **kwargs):
        calls["query"] = query
        calls["page"] = kwargs["page"]
        return ArticlePage(
            [_sample_article()],
            page=2,
            page_size=5,
            total_results=12,
        )

    monkeypatch.setattr("newshub.routes.fetch_search_results", fake_search)

    response = client.get("/search?q=flask&page=2")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert calls == {"query": "flask", "page": 2}
    assert "Page 2 of 3" in body
    assert 'href="/search?q=flask" rel="prev"' in body
    assert 'href="/search?q=flask&amp;page=3" rel="next"' in body


def test_search_empty_later_page_links_back_to_first_page(client, monkeypatch):
    monkeypatch.setattr(
        "newshub.routes.fetch_search_results",
        lambda *args, **kwargs: ArticlePage(
            [],
            page=3,
            page_size=5,
            total_results=12,
        ),
    )

    response = client.get("/search?q=flask&page=3")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "No more results" in body
    assert "Back to first page" in body
    assert 'href="/search?q=flask"' in body


def test_search_landing_suggests_topics(client):
    response = client.get("/search")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Suggested topics" in body
    assert 'class="topic-chip"' in body
    assert "Artificial intelligence" in body
    assert "Climate" in body


def test_base_template_includes_theme_bootstrap_and_toggle(client):
    response = client.get("/search")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert 'name="color-scheme"' in body
    assert "newshub-theme" in body
    assert "data-theme-toggle" in body
    assert "/static/js/app.js" in body


def test_static_theme_script_is_served(client):
    response = client.get("/static/js/app.js")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "newshub-theme" in body
    assert "dataset.confirm" in body
