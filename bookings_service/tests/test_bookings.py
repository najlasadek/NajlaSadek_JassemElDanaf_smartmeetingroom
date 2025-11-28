"""
Test suite for Bookings Service
Tests all REQ-3 requirements including conflict detection and RBAC
"""
import pytest
from datetime import datetime, timedelta
import uuid

from app.models import BookingStatus


class TestBookingCreation:
    """Test REQ-3.2: Make a Booking"""

    def test_create_booking_success(self, client, auth_headers, sample_booking_data):
        """Test successful booking creation"""
        response = client.post(
            "/api/v1/bookings",
            json=sample_booking_data,
            headers=auth_headers
        )
        assert response.status_code == 201
        data = response.json()
        assert data["room_id"] == sample_booking_data["room_id"]
        assert data["purpose"] == sample_booking_data["purpose"]
        assert data["status"] == "confirmed"
        assert "id" in data

    def test_create_booking_unauthorized(self, client, sample_booking_data):
        """Test booking creation without authentication"""
        response = client.post(
            "/api/v1/bookings",
            json=sample_booking_data
        )
        assert response.status_code == 403

    def test_create_booking_invalid_time_range(self, client, auth_headers, sample_room_id):
        """Test booking with end time before start time"""
        booking_data = {
            "room_id": sample_room_id,
            "start_time": (datetime.utcnow() + timedelta(days=1, hours=2)).isoformat(),
            "end_time": (datetime.utcnow() + timedelta(days=1)).isoformat(),  # End before start
            "purpose": "Invalid Meeting"
        }
        response = client.post(
            "/api/v1/bookings",
            json=booking_data,
            headers=auth_headers
        )
        assert response.status_code == 400

    def test_create_booking_missing_required_fields(self, client, auth_headers):
        """Test booking creation with missing required fields"""
        booking_data = {
            "purpose": "Incomplete Meeting"
        }
        response = client.post(
            "/api/v1/bookings",
            json=booking_data,
            headers=auth_headers
        )
        assert response.status_code == 422  # Validation error


class TestConflictDetection:
    """Test conflict detection algorithm (critical feature)"""

    def test_detect_exact_overlap(self, client, auth_headers, create_booking, sample_room_id):
        """Test detection of exact time overlap"""
        # Create first booking
        start_time = datetime.utcnow() + timedelta(days=1, hours=10)
        end_time = start_time + timedelta(hours=1)
        create_booking(
            room_id=sample_room_id,
            start_time=start_time,
            end_time=end_time
        )

        # Try to create conflicting booking (exact same time)
        booking_data = {
            "room_id": sample_room_id,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "purpose": "Conflicting Meeting"
        }
        response = client.post(
            "/api/v1/bookings",
            json=booking_data,
            headers=auth_headers
        )
        assert response.status_code == 400
        assert "conflict" in response.json()["detail"]["error"]["message"].lower()

    def test_detect_partial_overlap_start(self, client, auth_headers, create_booking, sample_room_id):
        """Test detection when new booking starts during existing booking"""
        # Existing: 10:00 - 11:00
        start_time = datetime.utcnow() + timedelta(days=1, hours=10)
        end_time = start_time + timedelta(hours=1)
        create_booking(
            room_id=sample_room_id,
            start_time=start_time,
            end_time=end_time
        )

        # New: 10:30 - 11:30 (starts during existing)
        booking_data = {
            "room_id": sample_room_id,
            "start_time": (start_time + timedelta(minutes=30)).isoformat(),
            "end_time": (end_time + timedelta(minutes=30)).isoformat(),
            "purpose": "Partially Overlapping Meeting"
        }
        response = client.post(
            "/api/v1/bookings",
            json=booking_data,
            headers=auth_headers
        )
        assert response.status_code == 400

    def test_detect_partial_overlap_end(self, client, auth_headers, create_booking, sample_room_id):
        """Test detection when new booking ends during existing booking"""
        # Existing: 10:00 - 11:00
        start_time = datetime.utcnow() + timedelta(days=1, hours=10)
        end_time = start_time + timedelta(hours=1)
        create_booking(
            room_id=sample_room_id,
            start_time=start_time,
            end_time=end_time
        )

        # New: 9:30 - 10:30 (ends during existing)
        booking_data = {
            "room_id": sample_room_id,
            "start_time": (start_time - timedelta(minutes=30)).isoformat(),
            "end_time": (start_time + timedelta(minutes=30)).isoformat(),
            "purpose": "Partially Overlapping Meeting"
        }
        response = client.post(
            "/api/v1/bookings",
            json=booking_data,
            headers=auth_headers
        )
        assert response.status_code == 400

    def test_detect_complete_overlap(self, client, auth_headers, create_booking, sample_room_id):
        """Test detection when new booking completely contains existing booking"""
        # Existing: 10:00 - 11:00
        start_time = datetime.utcnow() + timedelta(days=1, hours=10)
        end_time = start_time + timedelta(hours=1)
        create_booking(
            room_id=sample_room_id,
            start_time=start_time,
            end_time=end_time
        )

        # New: 9:00 - 12:00 (completely contains existing)
        booking_data = {
            "room_id": sample_room_id,
            "start_time": (start_time - timedelta(hours=1)).isoformat(),
            "end_time": (end_time + timedelta(hours=1)).isoformat(),
            "purpose": "Completely Overlapping Meeting"
        }
        response = client.post(
            "/api/v1/bookings",
            json=booking_data,
            headers=auth_headers
        )
        assert response.status_code == 400

    def test_no_conflict_adjacent_bookings(self, client, auth_headers, create_booking, sample_room_id):
        """Test that adjacent bookings (back-to-back) don't conflict"""
        # Existing: 10:00 - 11:00
        start_time = datetime.utcnow() + timedelta(days=1, hours=10)
        end_time = start_time + timedelta(hours=1)
        create_booking(
            room_id=sample_room_id,
            start_time=start_time,
            end_time=end_time
        )

        # New: 11:00 - 12:00 (starts exactly when previous ends)
        booking_data = {
            "room_id": sample_room_id,
            "start_time": end_time.isoformat(),
            "end_time": (end_time + timedelta(hours=1)).isoformat(),
            "purpose": "Adjacent Meeting"
        }
        response = client.post(
            "/api/v1/bookings",
            json=booking_data,
            headers=auth_headers
        )
        assert response.status_code == 201  # Should succeed

    def test_no_conflict_different_rooms(self, client, auth_headers, create_booking):
        """Test that bookings in different rooms don't conflict"""
        room1_id = str(uuid.uuid4())
        room2_id = str(uuid.uuid4())

        # Create booking in room 1
        start_time = datetime.utcnow() + timedelta(days=1, hours=10)
        end_time = start_time + timedelta(hours=1)
        create_booking(
            room_id=room1_id,
            start_time=start_time,
            end_time=end_time
        )

        # Create same time booking in room 2 (should succeed)
        booking_data = {
            "room_id": room2_id,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "purpose": "Meeting in Different Room"
        }
        response = client.post(
            "/api/v1/bookings",
            json=booking_data,
            headers=auth_headers
        )
        assert response.status_code == 201

    def test_cancelled_booking_not_conflict(self, client, auth_headers, create_booking, sample_room_id):
        """Test that cancelled bookings don't cause conflicts"""
        # Create cancelled booking
        start_time = datetime.utcnow() + timedelta(days=1, hours=10)
        end_time = start_time + timedelta(hours=1)
        create_booking(
            room_id=sample_room_id,
            start_time=start_time,
            end_time=end_time,
            status=BookingStatus.CANCELLED
        )

        # Create new booking at same time (should succeed)
        booking_data = {
            "room_id": sample_room_id,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "purpose": "New Meeting (Cancelled doesn't conflict)"
        }
        response = client.post(
            "/api/v1/bookings",
            json=booking_data,
            headers=auth_headers
        )
        assert response.status_code == 201


class TestBookingRetrieval:
    """Test REQ-3.6: Booking History and REQ-3.1: View All Bookings"""

    def test_get_my_bookings(self, client, auth_headers, create_booking, user_token):
        """Test REQ-3.6: Get own booking history"""
        # Decode user_id from token
        import jwt
        from app.config import settings
        payload = jwt.decode(user_token, settings.secret_key, algorithms=[settings.algorithm])
        user_id = payload["user_id"]

        # Create bookings for this user
        create_booking(user_id=user_id, purpose="Meeting 1")
        create_booking(user_id=user_id, purpose="Meeting 2")

        response = client.get(
            "/api/v1/bookings/my",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["bookings"]) == 2
        assert data["total"] == 2

    def test_get_all_bookings_admin(self, client, admin_headers, create_booking):
        """Test REQ-3.1: Admin view all bookings"""
        # Create multiple bookings by different users
        create_booking(user_id=str(uuid.uuid4()), purpose="User 1 Meeting")
        create_booking(user_id=str(uuid.uuid4()), purpose="User 2 Meeting")
        create_booking(user_id=str(uuid.uuid4()), purpose="User 3 Meeting")

        response = client.get(
            "/api/v1/bookings",
            headers=admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["bookings"]) == 3
        assert data["total"] == 3

    def test_get_all_bookings_unauthorized(self, client, auth_headers):
        """Test that regular users cannot view all bookings"""
        response = client.get(
            "/api/v1/bookings",
            headers=auth_headers
        )
        assert response.status_code == 403

    def test_get_specific_booking(self, client, auth_headers, create_booking, user_token):
        """Test getting a specific booking by ID"""
        import jwt
        from app.config import settings
        payload = jwt.decode(user_token, settings.secret_key, algorithms=[settings.algorithm])
        user_id = payload["user_id"]

        booking = create_booking(user_id=user_id)

        response = client.get(
            f"/api/v1/bookings/{booking.id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(booking.id)
        assert data["purpose"] == booking.purpose


class TestBookingUpdate:
    """Test REQ-3.3: Update Booking"""

    def test_update_own_booking(self, client, auth_headers, create_booking, user_token):
        """Test updating own booking"""
        import jwt
        from app.config import settings
        payload = jwt.decode(user_token, settings.secret_key, algorithms=[settings.algorithm])
        user_id = payload["user_id"]

        booking = create_booking(user_id=user_id)

        update_data = {
            "purpose": "Updated Meeting Purpose",
            "notes": "Updated notes"
        }
        response = client.put(
            f"/api/v1/bookings/{booking.id}",
            json=update_data,
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["purpose"] == "Updated Meeting Purpose"
        assert data["notes"] == "Updated notes"

    def test_update_booking_conflict_detection(self, client, auth_headers, create_booking, user_token, sample_room_id):
        """Test that update also checks for conflicts"""
        import jwt
        from app.config import settings
        payload = jwt.decode(user_token, settings.secret_key, algorithms=[settings.algorithm])
        user_id = payload["user_id"]

        # Create two bookings
        booking1 = create_booking(
            user_id=user_id,
            room_id=sample_room_id,
            start_time=datetime.utcnow() + timedelta(days=1, hours=10),
            end_time=datetime.utcnow() + timedelta(days=1, hours=11)
        )
        create_booking(
            user_id=user_id,
            room_id=sample_room_id,
            start_time=datetime.utcnow() + timedelta(days=1, hours=14),
            end_time=datetime.utcnow() + timedelta(days=1, hours=15)
        )

        # Try to update booking1 to conflict with booking2
        update_data = {
            "start_time": (datetime.utcnow() + timedelta(days=1, hours=14, minutes=30)).isoformat(),
            "end_time": (datetime.utcnow() + timedelta(days=1, hours=15, minutes=30)).isoformat()
        }
        response = client.put(
            f"/api/v1/bookings/{booking1.id}",
            json=update_data,
            headers=auth_headers
        )
        assert response.status_code == 400

    def test_cannot_update_others_booking(self, client, auth_headers, create_booking):
        """Test that users cannot update bookings they don't own"""
        # Create booking for different user
        other_user_id = str(uuid.uuid4())
        booking = create_booking(user_id=other_user_id)

        update_data = {"purpose": "Trying to update others booking"}
        response = client.put(
            f"/api/v1/bookings/{booking.id}",
            json=update_data,
            headers=auth_headers
        )
        assert response.status_code == 403


class TestBookingCancellation:
    """Test REQ-3.4: Cancel Booking"""

    def test_cancel_own_booking(self, client, auth_headers, create_booking, user_token):
        """Test cancelling own booking (soft delete)"""
        import jwt
        from app.config import settings
        payload = jwt.decode(user_token, settings.secret_key, algorithms=[settings.algorithm])
        user_id = payload["user_id"]

        booking = create_booking(user_id=user_id)

        response = client.delete(
            f"/api/v1/bookings/{booking.id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert "cancelled" in response.json()["message"].lower() or "deleted" in response.json()["message"].lower()

    def test_cannot_cancel_others_booking(self, client, auth_headers, create_booking):
        """Test that users cannot cancel bookings they don't own"""
        other_user_id = str(uuid.uuid4())
        booking = create_booking(user_id=other_user_id)

        response = client.delete(
            f"/api/v1/bookings/{booking.id}",
            headers=auth_headers
        )
        assert response.status_code == 403

    def test_admin_can_cancel_any_booking(self, client, admin_headers, create_booking):
        """Test that admin can cancel any booking"""
        booking = create_booking(user_id=str(uuid.uuid4()))

        response = client.delete(
            f"/api/v1/bookings/{booking.id}",
            headers=admin_headers
        )
        assert response.status_code == 200


class TestAvailabilityCheck:
    """Test REQ-3.5: Check Room Availability"""

    def test_check_availability_free_slot(self, client, auth_headers, sample_room_id):
        """Test checking availability for a free time slot"""
        start_time = datetime.utcnow() + timedelta(days=1, hours=10)
        end_time = start_time + timedelta(hours=1)

        availability_data = {
            "room_id": sample_room_id,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat()
        }
        response = client.post(
            "/api/v1/bookings/availability",
            json=availability_data,
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["available"] is True

    def test_check_availability_occupied_slot(self, client, auth_headers, create_booking, sample_room_id):
        """Test checking availability for an occupied time slot"""
        start_time = datetime.utcnow() + timedelta(days=1, hours=10)
        end_time = start_time + timedelta(hours=1)

        # Create a booking
        create_booking(
            room_id=sample_room_id,
            start_time=start_time,
            end_time=end_time
        )

        # Check availability for same slot
        availability_data = {
            "room_id": sample_room_id,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat()
        }
        response = client.post(
            "/api/v1/bookings/availability",
            json=availability_data,
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["available"] is False
        assert len(data["conflicts"]) > 0


class TestHealthCheck:
    """Test service health endpoint"""

    def test_health_check(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "bookings_service"
        assert "status" in data
