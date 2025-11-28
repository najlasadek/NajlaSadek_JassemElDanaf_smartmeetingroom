"""
Test configuration and fixtures for Bookings Service
Provides database setup, test client, and authentication helpers
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from datetime import datetime, timedelta
import uuid

from app.main import app
from app.database import Base, get_db
from app.models import Booking, BookingStatus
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
def facility_manager_token():
    """Generate facility manager JWT token"""
    return create_access_token(
        data={
            "sub": "fm_user",
            "username": "fm_user",
            "user_id": str(uuid.uuid4()),
            "role": "facility_manager"
        }
    )


@pytest.fixture
def sample_room_id():
    """Sample room UUID for testing"""
    return str(uuid.uuid4())


@pytest.fixture
def sample_booking_data(sample_room_id):
    """Sample booking request data"""
    return {
        "room_id": sample_room_id,
        "start_time": (datetime.utcnow() + timedelta(days=1)).isoformat(),
        "end_time": (datetime.utcnow() + timedelta(days=1, hours=1)).isoformat(),
        "purpose": "Team Meeting",
        "notes": "Weekly sync"
    }


@pytest.fixture
def create_booking(db_session, sample_room_id):
    """Helper function to create a booking in database"""
    def _create_booking(
        user_id: str = None,
        room_id: str = None,
        start_time: datetime = None,
        end_time: datetime = None,
        status: BookingStatus = BookingStatus.CONFIRMED,
        purpose: str = "Test Meeting",
        is_active: bool = True
    ):
        if user_id is None:
            user_id = str(uuid.uuid4())
        if room_id is None:
            room_id = sample_room_id
        if start_time is None:
            start_time = datetime.utcnow() + timedelta(days=1)
        if end_time is None:
            end_time = start_time + timedelta(hours=1)

        booking = Booking(
            id=uuid.uuid4(),
            user_id=uuid.UUID(user_id),
            room_id=uuid.UUID(room_id),
            start_time=start_time,
            end_time=end_time,
            status=status,
            purpose=purpose,
            is_active=is_active
        )
        db_session.add(booking)
        db_session.commit()
        db_session.refresh(booking)
        return booking

    return _create_booking


@pytest.fixture
def auth_headers(user_token):
    """Generate authorization headers with user token"""
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture
def admin_headers(admin_token):
    """Generate authorization headers with admin token"""
    return {"Authorization": f"Bearer {admin_token}"}
