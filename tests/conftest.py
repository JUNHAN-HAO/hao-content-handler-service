"""Pytest configuration and fixtures."""

import pytest
from fastapi.testclient import TestClient
from src.doc_handler.api.main import app
from src.doc_handler.core.schemas import TokenData


@pytest.fixture
def client():
    """Provide FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def auth_headers():
    """Provide valid authentication headers for testing."""
    # These are test JWT tokens - in real tests we'd generate them properly
    return {
        "Authorization": "Bearer test_token_12345"
    }


@pytest.fixture
def current_user():
    """Provide a test user."""
    return TokenData(
        user_id="test_user_123",
        email="test@example.com",
    )
