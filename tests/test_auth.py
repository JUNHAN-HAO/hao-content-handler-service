"""Test authentication endpoints and user management."""

import pytest
import tempfile
import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from src.doc_handler.api.main import app
from src.doc_handler.db.models import Base
from src.doc_handler.db.session import get_db


# Create a temporary database file for testing
@pytest.fixture(scope="session")
def test_db():
    """Create test database."""
    db_fd, db_path = tempfile.mkstemp()
    yield f"sqlite:///{db_path}"
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture(scope="session")
def engine(test_db):
    """Create test engine."""
    engine = create_engine(
        test_db,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="session")
def TestingSessionLocal(engine):
    """Create session factory."""
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def override_get_db(TestingSessionLocal):
    """Override database dependency for testing."""
    def _override_get_db():
        try:
            db = TestingSessionLocal()
            yield db
        finally:
            db.close()
    return _override_get_db


@pytest.fixture(autouse=True)
def setup_app(override_get_db, engine):
    """Setup app with test database."""
    app.dependency_overrides[get_db] = override_get_db
    yield
    
    # Clean up after test
    connection = engine.connect()
    transaction = connection.begin()
    try:
        connection.execute(text("PRAGMA foreign_keys=OFF"))
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())
        connection.execute(text("PRAGMA foreign_keys=ON"))
        transaction.commit()
    except Exception:
        transaction.rollback()
        raise
    finally:
        connection.close()
    
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


class TestAuth:
    """Test authentication endpoints."""

    def test_register_success(self, client):
        """Test successful user registration."""
        response = client.post(
            "/v1/auth/register",
            json={
                "email": "newuser@example.com",
                "password": "securepass123",
                "full_name": "New User"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["full_name"] == "New User"
        assert data["role"] == "user"
        assert data["is_active"] is True
        assert "id" in data
        assert "hashed_password" not in data

    def test_register_duplicate_email(self, client):
        """Test registration with duplicate email."""
        email = "duplicate@example.com"
        password = "pass123"

        # First registration
        client.post(
            "/v1/auth/register",
            json={"email": email, "password": password, "full_name": "First User"}
        )

        # Second registration with same email
        response = client.post(
            "/v1/auth/register",
            json={"email": email, "password": password, "full_name": "Second User"}
        )

        assert response.status_code == 400
        assert "already registered" in response.json()["detail"].lower()

    def test_login_success(self, client):
        """Test successful user login."""
        email = "loginuser@example.com"
        password = "pass123"

        # Register
        client.post(
            "/v1/auth/register",
            json={"email": email, "password": password, "full_name": "Login User"}
        )

        # Login
        response = client.post(
            "/v1/auth/login",
            json={"email": email, "password": password}
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_invalid_password(self, client):
        """Test login with invalid password."""
        email = "invalidpass@example.com"

        # Register
        client.post(
            "/v1/auth/register",
            json={"email": email, "password": "correct", "full_name": "User"}
        )

        # Login with wrong password
        response = client.post(
            "/v1/auth/login",
            json={"email": email, "password": "wrong"}
        )

        assert response.status_code == 401
        assert "Invalid" in response.json()["detail"]

    def test_login_nonexistent_user(self, client):
        """Test login for non-existent user."""
        response = client.post(
            "/v1/auth/login",
            json={"email": "notexist@example.com", "password": "pass123"}
        )

        assert response.status_code == 401
        assert "Invalid" in response.json()["detail"]

    def test_get_current_user_with_token(self, client):
        """Test getting current user info with valid token."""
        email = "authmea@example.com"
        password = "pass123"

        # Register and login
        client.post(
            "/v1/auth/register",
            json={
                "email": email,
                "password": password,
                "full_name": "Auth Me User"
            }
        )

        login_response = client.post(
            "/v1/auth/login",
            json={"email": email, "password": password}
        )

        token = login_response.json()["access_token"]

        # Get current user
        response = client.get(
            "/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["email"] == email
        assert data["full_name"] == "Auth Me User"

    def test_get_current_user_without_token(self, client):
        """Test accessing /me without token."""
        response = client.get("/v1/auth/me")
        assert response.status_code == 401

    def test_get_current_user_invalid_token(self, client):
        """Test accessing /me with invalid token."""
        response = client.get(
            "/v1/auth/me",
            headers={"Authorization": "Bearer invalid_token"}
        )
        assert response.status_code == 401

    def test_register_invalid_email(self, client):
        """Test registration with invalid email."""
        response = client.post(
            "/v1/auth/register",
            json={
                "email": "not_an_email",
                "password": "pass123",
                "full_name": "Invalid Email User"
            }
        )
        assert response.status_code == 422


class TestRender:
    """Test document rendering endpoints."""

    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_render_success(self, client):
        """Test successful document rendering."""
        email = "renderuser@example.com"
        password = "pass123"

        client.post(
            "/v1/auth/register",
            json={"email": email, "password": password, "full_name": "Render User"}
        )

        login_response = client.post(
            "/v1/auth/login",
            json={"email": email, "password": password}
        )

        token = login_response.json()["access_token"]

        response = client.post(
            "/v1/render",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "template": "Hello {{name}}!",
                "data": {"name": "World"}
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "document_id" in data
        assert "filename" in data
        assert "download_url" in data

    def test_render_invalid_template(self, client):
        """Test rendering with invalid Jinja2 template."""
        email = "invalidtmpl@example.com"
        password = "pass123"

        client.post(
            "/v1/auth/register",
            json={"email": email, "password": password, "full_name": "Invalid User"}
        )

        login_response = client.post(
            "/v1/auth/login",
            json={"email": email, "password": password}
        )

        token = login_response.json()["access_token"]

        response = client.post(
            "/v1/render",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "template": "{{name",
                "data": {"name": "World"}
            }
        )

        assert response.status_code == 400
        assert "Template render error" in response.json()["detail"]

    def test_render_without_token(self, client):
        """Test rendering without token."""
        response = client.post(
            "/v1/render",
            json={
                "template": "Hello {{name}}!",
                "data": {"name": "World"}
            }
        )

        assert response.status_code == 401
