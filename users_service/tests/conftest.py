"""
Pytest Configuration and Fixtures

This module provides test fixtures for database setup and test client.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.models import User, UserRole
from app.auth import hash_password

# Create in-memory SQLite database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """
    Create a fresh database for each test.

    Yields:
        Session: Database session for testing
    """
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """
    Create a test client with overridden database dependency.

    Args:
        db_session: Database session fixture

    Yields:
        TestClient: FastAPI test client
    """
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def test_user(db_session):
    """
    Create a test regular user.

    Args:
        db_session: Database session

    Returns:
        User: Test user object
    """
    user = User(
        username="testuser",
        email="testuser@example.com",
        name="Test User",
        password_hash=hash_password("TestPass123"),
        role=UserRole.REGULAR_USER,
        is_active=True
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def test_admin(db_session):
    """
    Create a test admin user.

    Args:
        db_session: Database session

    Returns:
        User: Test admin object
    """
    admin = User(
        username="testadmin",
        email="testadmin@example.com",
        name="Test Admin",
        password_hash=hash_password("AdminPass123"),
        role=UserRole.ADMIN,
        is_active=True
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    return admin


@pytest.fixture
def test_facility_manager(db_session):
    """
    Create a test facility manager user.

    Args:
        db_session: Database session

    Returns:
        User: Test facility manager object
    """
    manager = User(
        username="testmanager",
        email="testmanager@example.com",
        name="Test Manager",
        password_hash=hash_password("ManagerPass123"),
        role=UserRole.FACILITY_MANAGER,
        is_active=True
    )
    db_session.add(manager)
    db_session.commit()
    db_session.refresh(manager)
    return manager


@pytest.fixture
def user_token(client, test_user):
    """
    Get JWT token for test user.

    Args:
        client: Test client
        test_user: Test user fixture

    Returns:
        str: JWT access token
    """
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": "testuser",
            "password": "TestPass123"
        }
    )
    return response.json()["access_token"]


@pytest.fixture
def admin_token(client, test_admin):
    """
    Get JWT token for test admin.

    Args:
        client: Test client
        test_admin: Test admin fixture

    Returns:
        str: JWT access token
    """
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": "testadmin",
            "password": "AdminPass123"
        }
    )
    return response.json()["access_token"]


@pytest.fixture
def auth_headers_user(user_token):
    """
    Get authorization headers for test user.

    Args:
        user_token: User JWT token

    Returns:
        dict: Authorization headers
    """
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture
def auth_headers_admin(admin_token):
    """
    Get authorization headers for test admin.

    Args:
        admin_token: Admin JWT token

    Returns:
        dict: Authorization headers
    """
    return {"Authorization": f"Bearer {admin_token}"}
