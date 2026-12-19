"""Shared pytest fixtures for NewsHub tests."""

import pytest

from newshub import create_app


@pytest.fixture()
def app():
    """Create an application configured for tests."""
    return create_app(
        {
            "TESTING": True,
            "NEWS_PROVIDER": "newsapi",
            "NEWS_API_KEY": "test-key",
            "NEWS_PAGE_SIZE": 5,
            "NEWS_REQUEST_TIMEOUT": 3,
        }
    )


@pytest.fixture()
def client(app):
    """Return a Flask test client."""
    return app.test_client()
