"""Tests for the NewsAPI client and article normalization."""

from __future__ import annotations

from datetime import timezone

import pytest
import requests

from newshub import news


class FakeResponse:
    """Minimal stand-in for requests.Response."""

    def __init__(self, payload, status_code: int = 200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload


class FakeSession:
    """Minimal stand-in for requests.Session."""

    def __init__(self, response=None, error: Exception | None = None):
        self.response = response
        self.error = error
        self.calls: list[dict] = []

    def get(self, url, **kwargs):
        self.calls.append({"url": url, "kwargs": kwargs})
        if self.error is not None:
            raise self.error
        return self.response


@pytest.fixture()
def sample_payload():
    return {
        "status": "ok",
        "totalResults": 2,
        "articles": [
            {
                "source": {"id": "example", "name": "Example News"},
                "author": "A. Reporter",
                "title": "A headline from the API",
                "description": "A short description.",
                "url": "https://example.com/story",
                "urlToImage": "https://example.com/story.jpg",
                "publishedAt": "2026-12-14T10:30:00Z",
            },
            {
                "source": {"name": "Removed"},
                "title": "[Removed]",
                "url": "https://example.com/removed",
            },
        ],
    }


def test_fetch_top_headlines_normalizes_articles(sample_payload):
    session = FakeSession(FakeResponse(sample_payload))

    articles = news.fetch_top_headlines(
        "technology",
        api_key="test-key",
        page_size=5,
        session=session,
    )

    assert len(articles) == 1
    article = articles[0]
    assert article.title == "A headline from the API"
    assert article.source == "Example News"
    assert article.url == "https://example.com/story"
    assert article.description == "A short description."
    assert article.image_url == "https://example.com/story.jpg"
    assert article.author == "A. Reporter"
    assert article.published_at is not None
    assert article.published_at.tzinfo == timezone.utc

    call = session.calls[0]
    assert call["url"] == news.NEWS_TOP_HEADLINES_ENDPOINT
    assert call["kwargs"]["params"]["category"] == "technology"
    assert call["kwargs"]["params"]["apiKey"] == "test-key"
    assert call["kwargs"]["params"]["pageSize"] == 5


def test_fetch_top_headlines_maps_world_to_general():
    session = FakeSession(FakeResponse({"status": "ok", "articles": []}))

    news.fetch_top_headlines("world", api_key="test-key", session=session)

    assert session.calls[0]["kwargs"]["params"]["category"] == "general"


def test_fetch_top_headlines_requires_an_api_key(monkeypatch):
    monkeypatch.delenv("NEWS_API_KEY", raising=False)

    with pytest.raises(news.NewsConfigurationError):
        news.fetch_top_headlines("technology", session=FakeSession())


def test_fetch_top_headlines_rejects_unknown_category():
    with pytest.raises(news.InvalidCategoryError):
        news.fetch_top_headlines("weather", api_key="test-key")


def test_fetch_top_headlines_reports_api_errors():
    payload = {
        "status": "error",
        "code": "apiKeyInvalid",
        "message": "Your API key is invalid.",
    }

    with pytest.raises(news.NewsServiceError, match="invalid"):
        news.fetch_top_headlines(
            "business",
            api_key="bad-key",
            session=FakeSession(FakeResponse(payload, status_code=401)),
        )


def test_fetch_top_headlines_reports_network_errors():
    session = FakeSession(error=requests.ConnectionError("offline"))

    with pytest.raises(news.NewsServiceError, match="Could not reach"):
        news.fetch_top_headlines("sports", api_key="test-key", session=session)


def test_fetch_top_headlines_handles_empty_results():
    session = FakeSession(FakeResponse({"status": "ok", "articles": []}))

    assert news.fetch_top_headlines(
        "technology", api_key="test-key", session=session
    ) == []


def test_fetch_search_results_uses_everything_endpoint(sample_payload):
    session = FakeSession(FakeResponse(sample_payload))

    articles = news.fetch_search_results(
        "  climate policy  ",
        api_key="test-key",
        page_size=7,
        session=session,
    )

    assert len(articles) == 1
    assert articles[0].title == "A headline from the API"

    call = session.calls[0]
    assert call["url"] == news.NEWS_EVERYTHING_ENDPOINT
    assert call["kwargs"]["params"]["q"] == "climate policy"
    assert call["kwargs"]["params"]["language"] == "en"
    assert call["kwargs"]["params"]["sortBy"] == "publishedAt"
    assert call["kwargs"]["params"]["pageSize"] == 7
    assert call["kwargs"]["params"]["apiKey"] == "test-key"


def test_fetch_search_results_rejects_blank_query():
    with pytest.raises(news.InvalidQueryError):
        news.fetch_search_results("   ", api_key="test-key")


def test_fetch_search_results_requires_an_api_key(monkeypatch):
    monkeypatch.delenv("NEWS_API_KEY", raising=False)

    with pytest.raises(news.NewsConfigurationError):
        news.fetch_search_results("flask", session=FakeSession())


def test_fetch_search_results_reports_api_errors():
    payload = {
        "status": "error",
        "code": "rateLimited",
        "message": "You have made too many requests.",
    }

    with pytest.raises(news.NewsServiceError, match="too many"):
        news.fetch_search_results(
            "flask",
            api_key="test-key",
            session=FakeSession(FakeResponse(payload, status_code=429)),
        )


def test_fetch_top_headlines_returns_page_metadata(sample_payload):
    sample_payload["totalResults"] = 25
    session = FakeSession(FakeResponse(sample_payload))

    page = news.fetch_top_headlines(
        "technology",
        api_key="test-key",
        page_size=5,
        page=2,
        session=session,
    )

    assert isinstance(page, list)
    assert len(page) == 1
    assert page.page == 2
    assert page.page_size == 5
    assert page.total_results == 25
    assert page.total_pages == 5
    assert page.has_previous is True
    assert page.has_next is True
    assert session.calls[0]["kwargs"]["params"]["page"] == 2
    assert session.calls[0]["kwargs"]["params"]["pageSize"] == 5


def test_fetch_top_headlines_last_page_has_no_next_page(sample_payload):
    sample_payload["totalResults"] = 6
    session = FakeSession(FakeResponse(sample_payload))

    page = news.fetch_top_headlines(
        "sports",
        api_key="test-key",
        page_size=5,
        page=2,
        session=session,
    )

    assert page.total_pages == 2
    assert page.has_previous is True
    assert page.has_next is False


def test_fetch_search_results_sends_page_and_clamps_page_numbers(sample_payload):
    sample_payload["totalResults"] = 12
    session = FakeSession(FakeResponse(sample_payload))

    page = news.fetch_search_results(
        "flask",
        api_key="test-key",
        page_size=5,
        page=2,
        session=session,
    )

    assert page.page == 2
    assert page.total_pages == 3
    assert page.has_previous is True
    assert page.has_next is True
    assert session.calls[0]["kwargs"]["params"]["page"] == 2

    clamped = news.fetch_search_results(
        "flask",
        api_key="test-key",
        page=999,
        session=FakeSession(FakeResponse({"status": "ok", "articles": []})),
    )
    assert clamped.page == news.MAX_PAGE


def test_fetch_results_handles_missing_total_results(sample_payload):
    payload = {"status": "ok", "articles": sample_payload["articles"]}
    page = news.fetch_top_headlines(
        "business",
        api_key="test-key",
        page=3,
        session=FakeSession(FakeResponse(payload)),
    )

    assert page.total_results == 0
    assert page.total_pages == 1
    assert page.has_previous is True
    assert page.has_next is False


@pytest.mark.parametrize("category", ["technology", "world"])
def test_world_news_api_category_page(category):
    session = FakeSession(FakeResponse({
        "available": 8,
        "news": [
            {
                "title": "World News headline",
                "url": "https://www.example.org/story",
                "summary": "A short summary.",
                "image": "https://www.example.org/photo.jpg",
                "publish_date": "2026-12-14 10:30:00",
            },
            {"title": "Article with a missing host", "url": "https:///story"},
        ],
    }))

    page = news.fetch_top_headlines(
        category, provider="worldnewsapi", api_key="world-test-key", page=2, page_size=3,
        session=session,
    )

    assert len(page) == 1
    assert page.total_pages == 3
    assert page.has_next
    assert page[0].source == "example.org"
    assert page[0].description == "A short summary."
    assert page[0].image_url == "https://www.example.org/photo.jpg"
    assert page[0].published_at.tzinfo == timezone.utc

    call = session.calls[0]
    assert call["url"] == news.WORLD_NEWS_SEARCH_ENDPOINT
    assert call["kwargs"]["headers"]["x-api-key"] == "world-test-key"
    assert call["kwargs"]["allow_redirects"] is False
    expected_params = {
        "language": "en",
        "sort": "publish-time",
        "sort-direction": "DESC",
        "offset": 3,
        "number": 3,
    }
    if category != "world":
        expected_params["categories"] = category
    assert call["kwargs"]["params"] == expected_params


def test_world_news_api_rate_limit_has_friendly_message():
    session = FakeSession(FakeResponse({"message": "rate limited"}, status_code=429))

    with pytest.raises(news.NewsServiceError, match="too many requests"):
        news.fetch_search_results(
            "earthquake", provider="worldnewsapi", api_key="world-test-key", session=session
        )
