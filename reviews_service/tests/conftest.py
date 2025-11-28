"""
Test configuration and fixtures for Reviews Service
Provides database setup, test client, and authentication helpers
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from datetime import datetime
import uuid

from app.main import app
from app.database import Base, get_db
from app.models import Review
from app.auth import create_access_token

# Use in-memory SQLite database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database for each test"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with database override"""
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
def admin_token():
    """Generate admin JWT token"""
    return create_access_token(
        data={
            "sub": "admin",
            "username": "admin",
            "user_id": str(uuid.uuid4()),
            "role": "admin"
        }
    )


@pytest.fixture
def user_token():
    """Generate regular user JWT token"""
    return create_access_token(
        data={
            "sub": "testuser",
            "username": "testuser",
            "user_id": str(uuid.uuid4()),
            "role": "user"
        }
    )


@pytest.fixture
def moderator_token():
    """Generate moderator JWT token"""
    return create_access_token(
        data={
            "sub": "moderator",
            "username": "moderator_user",
            "user_id": str(uuid.uuid4()),
            "role": "moderator"
        }
    )


@pytest.fixture
def sample_room_id():
    """Sample room UUID for testing"""
    return str(uuid.uuid4())


@pytest.fixture
def sample_review_data(sample_room_id):
    """Sample review request data"""
    return {
        "room_id": sample_room_id,
        "rating": 5,
        "comment": "Excellent conference room! Great equipment."
    }


@pytest.fixture
def create_review(db_session, sample_room_id):
    """Helper function to create a review in database"""
    def _create_review(
        user_id: str = None,
        room_id: str = None,
        rating: int = 5,
        comment: str = "Test review",
        is_flagged: bool = False,
        is_active: bool = True
    ):
        if user_id is None:
            user_id = str(uuid.uuid4())
        if room_id is None:
            room_id = sample_room_id

        review = Review(
            id=uuid.uuid4(),
            user_id=uuid.UUID(user_id),
            room_id=uuid.UUID(room_id),
            rating=rating,
            comment=comment,
            is_flagged=is_flagged,
            is_active=is_active
        )
        db_session.add(review)
        db_session.commit()
        db_session.refresh(review)
        return review

    return _create_review


@pytest.fixture
def auth_headers(user_token):
    """Generate authorization headers with user token"""
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture
def admin_headers(admin_token):
    """Generate authorization headers with admin token"""
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def moderator_headers(moderator_token):
    """Generate authorization headers with moderator token"""
    return {"Authorization": f"Bearer {moderator_token}"}
