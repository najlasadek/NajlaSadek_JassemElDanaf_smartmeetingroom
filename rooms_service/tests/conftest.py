"""
Pytest Configuration and Fixtures for Rooms Service Tests

Provides test database, client, and authentication fixtures.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
from app.models import Room
from app.auth import create_access_token
from datetime import timedelta
import uuid

# Test database URL (in-memory SQLite)
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

# Create test engine
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Create test session maker
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """
    Create a fresh database session for each test.

    Yields:
        Session: SQLAlchemy database session

    Cleanup:
        Drops all tables after test completes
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
    Create a FastAPI test client with test database.

    Args:
        db_session: Database session fixture

    Yields:
        TestClient: FastAPI test client

    Override dependency:
        Replaces get_db() with test database session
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


# ==================== Authentication Fixtures ====================

@pytest.fixture
def admin_token():
    """
    Generate JWT token for admin user.

    Returns:
        str: Valid JWT token with admin role
    """
    token_data = {
        "sub": str(uuid.uuid4()),
        "username": "admin",
        "role": "admin"
    }
    return create_access_token(token_data, expires_delta=timedelta(minutes=30))


@pytest.fixture
def facility_manager_token():
    """
    Generate JWT token for facility manager user.

    Returns:
        str: Valid JWT token with facility_manager role
    """
    token_data = {
        "sub": str(uuid.uuid4()),
        "username": "facility_manager",
        "role": "facility_manager"
    }
    return create_access_token(token_data, expires_delta=timedelta(minutes=30))


@pytest.fixture
def regular_user_token():
    """
    Generate JWT token for regular user.

    Returns:
        str: Valid JWT token with regular_user role
    """
    token_data = {
        "sub": str(uuid.uuid4()),
        "username": "testuser",
        "role": "regular_user"
    }
    return create_access_token(token_data, expires_delta=timedelta(minutes=30))


@pytest.fixture
def moderator_token():
    """
    Generate JWT token for moderator user.

    Returns:
        str: Valid JWT token with moderator role
    """
    token_data = {
        "sub": str(uuid.uuid4()),
        "username": "moderator",
        "role": "moderator"
    }
    return create_access_token(token_data, expires_delta=timedelta(minutes=30))


@pytest.fixture
def service_account_token():
    """
    Generate JWT token for service account.

    Returns:
        str: Valid JWT token with service_account role
    """
    token_data = {
        "sub": str(uuid.uuid4()),
        "username": "bookings_service",
        "role": "service_account"
    }
    return create_access_token(token_data, expires_delta=timedelta(minutes=30))


# ==================== Room Fixtures ====================

@pytest.fixture
def sample_room(db_session):
    """
    Create a sample room in the test database.

    Args:
        db_session: Database session fixture

    Returns:
        Room: Sample room object
    """
    room = Room(
        name="Conference Room A",
        capacity=20,
        equipment=["projector", "whiteboard", "tv"],
        location="Building A, Floor 2, Room 201",
        description="Large conference room with modern AV equipment",
        is_available=True,
        is_active=True
    )
    db_session.add(room)
    db_session.commit()
    db_session.refresh(room)
    return room


@pytest.fixture
def sample_room_unavailable(db_session):
    """
    Create an unavailable room in the test database.

    Args:
        db_session: Database session fixture

    Returns:
        Room: Unavailable room object
    """
    room = Room(
        name="Meeting Room B",
        capacity=10,
        equipment=["whiteboard"],
        location="Building A, Floor 1, Room 101",
        description="Small meeting room under maintenance",
        is_available=False,  # Unavailable
        is_active=True
    )
    db_session.add(room)
    db_session.commit()
    db_session.refresh(room)
    return room


@pytest.fixture
def sample_room_deleted(db_session):
    """
    Create a soft-deleted room in the test database.

    Args:
        db_session: Database session fixture

    Returns:
        Room: Soft-deleted room object
    """
    room = Room(
        name="Old Room C",
        capacity=15,
        equipment=["projector"],
        location="Building B, Floor 3, Room 301",
        description="This room has been deleted",
        is_available=True,
        is_active=False  # Soft deleted
    )
    db_session.add(room)
    db_session.commit()
    db_session.refresh(room)
    return room


@pytest.fixture
def multiple_rooms(db_session):
    """
    Create multiple rooms with different capacities and equipment.

    Args:
        db_session: Database session fixture

    Returns:
        list[Room]: List of room objects
    """
    rooms = [
        Room(
            name="Small Room 1",
            capacity=5,
            equipment=["whiteboard"],
            location="Building A, Floor 1",
            is_available=True,
            is_active=True
        ),
        Room(
            name="Medium Room 1",
            capacity=15,
            equipment=["projector", "whiteboard"],
            location="Building A, Floor 2",
            is_available=True,
            is_active=True
        ),
        Room(
            name="Large Room 1",
            capacity=50,
            equipment=["projector", "whiteboard", "tv", "video_conference"],
            location="Building B, Floor 1",
            is_available=True,
            is_active=True
        ),
        Room(
            name="Executive Suite",
            capacity=30,
            equipment=["projector", "whiteboard", "tv", "video_conference", "sound_system"],
            location="Building B, Floor 3",
            is_available=True,
            is_active=True
        ),
    ]

    for room in rooms:
        db_session.add(room)

    db_session.commit()

    for room in rooms:
        db_session.refresh(room)

    return rooms


# ==================== Helper Functions ====================

def get_auth_headers(token: str) -> dict:
    """
    Helper function to create authorization headers.

    Args:
        token (str): JWT token

    Returns:
        dict: Headers with Bearer token
    """
    return {"Authorization": f"Bearer {token}"}
