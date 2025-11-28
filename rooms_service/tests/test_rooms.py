"""
Test Suite for Rooms Service API Endpoints

Tests all room management operations (REQ-2.1 to REQ-2.5).
"""

import pytest
from tests.conftest import get_auth_headers
from uuid import uuid4


# ==================== HEALTH CHECK TESTS ====================

def test_health_check(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "rooms_service"
    assert data["port"] == 9002
    assert "status" in data
    assert "database" in data


def test_root_endpoint(client):
    """Test root endpoint with service information."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "rooms_service"
    assert data["version"] == "1.0.0"
    assert "endpoints" in data


# ==================== CREATE ROOM TESTS (REQ-2.1) ====================

def test_create_room_success_admin(client, admin_token):
    """Test creating a new room as admin (REQ-2.1)."""
    room_data = {
        "name": "New Conference Room",
        "capacity": 25,
        "equipment": ["projector", "whiteboard", "TV"],
        "location": "Building C, Floor 1",
        "description": "Newly created conference room"
    }

    response = client.post(
        "/api/v1/rooms",
        json=room_data,
        headers=get_auth_headers(admin_token)
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "New Conference Room"
    assert data["capacity"] == 25
    assert set(data["equipment"]) == set(["projector", "whiteboard", "tv"])  # Lowercase
    assert data["location"] == "Building C, Floor 1"
    assert data["is_available"] is True
    assert data["is_active"] is True
    assert "id" in data
    assert "created_at" in data


def test_create_room_success_facility_manager(client, facility_manager_token):
    """Test creating a new room as facility manager (REQ-2.1)."""
    room_data = {
        "name": "FM Created Room",
        "capacity": 15,
        "equipment": ["whiteboard"],
        "location": "Building A, Floor 3"
    }

    response = client.post(
        "/api/v1/rooms",
        json=room_data,
        headers=get_auth_headers(facility_manager_token)
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "FM Created Room"


def test_create_room_forbidden_regular_user(client, regular_user_token):
    """Test that regular users cannot create rooms."""
    room_data = {
        "name": "Unauthorized Room",
        "capacity": 10,
        "location": "Building A, Floor 1"
    }

    response = client.post(
        "/api/v1/rooms",
        json=room_data,
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 403
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "INSUFFICIENT_PERMISSIONS"


def test_create_room_duplicate_name(client, admin_token, sample_room):
    """Test creating a room with duplicate name fails."""
    room_data = {
        "name": sample_room.name,  # Duplicate name
        "capacity": 10,
        "location": "Building X"
    }

    response = client.post(
        "/api/v1/rooms",
        json=room_data,
        headers=get_auth_headers(admin_token)
    )

    assert response.status_code == 400
    data = response.json()
    assert data["error"]["code"] == "ROOM_NAME_EXISTS"


def test_create_room_invalid_capacity(client, admin_token):
    """Test creating a room with invalid capacity fails."""
    room_data = {
        "name": "Invalid Room",
        "capacity": 0,  # Invalid (must be >= 1)
        "location": "Building A"
    }

    response = client.post(
        "/api/v1/rooms",
        json=room_data,
        headers=get_auth_headers(admin_token)
    )

    assert response.status_code == 422  # Validation error


def test_create_room_no_auth(client):
    """Test creating a room without authentication fails."""
    room_data = {
        "name": "Unauthorized Room",
        "capacity": 10,
        "location": "Building A"
    }

    response = client.post("/api/v1/rooms", json=room_data)

    assert response.status_code == 403  # Missing credentials


# ==================== LIST ROOMS TESTS ====================

def test_list_all_rooms(client, regular_user_token, multiple_rooms):
    """Test listing all available rooms."""
    response = client.get(
        "/api/v1/rooms",
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert "rooms" in data
    assert "total" in data
    assert data["total"] == 4  # All rooms from multiple_rooms fixture
    assert len(data["rooms"]) == 4


def test_list_rooms_include_unavailable(client, admin_token, sample_room, sample_room_unavailable):
    """Test listing rooms including unavailable ones."""
    # Default (exclude unavailable)
    response = client.get(
        "/api/v1/rooms",
        headers=get_auth_headers(admin_token)
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1  # Only available room

    # Include unavailable
    response = client.get(
        "/api/v1/rooms?include_unavailable=true",
        headers=get_auth_headers(admin_token)
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2  # Both rooms


def test_list_rooms_excludes_deleted(client, regular_user_token, sample_room, sample_room_deleted):
    """Test that soft-deleted rooms are not included in list."""
    response = client.get(
        "/api/v1/rooms",
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1  # Only active room
    assert data["rooms"][0]["name"] == sample_room.name


# ==================== GET ROOM TESTS ====================

def test_get_room_by_id(client, regular_user_token, sample_room):
    """Test retrieving a specific room by ID."""
    response = client.get(
        f"/api/v1/rooms/{sample_room.id}",
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(sample_room.id)
    assert data["name"] == sample_room.name
    assert data["capacity"] == sample_room.capacity
    assert data["location"] == sample_room.location


def test_get_room_not_found(client, regular_user_token):
    """Test retrieving a non-existent room returns 404."""
    fake_id = str(uuid4())
    response = client.get(
        f"/api/v1/rooms/{fake_id}",
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 404
    data = response.json()
    assert data["error"]["code"] == "ROOM_NOT_FOUND"


def test_get_deleted_room_not_found(client, regular_user_token, sample_room_deleted):
    """Test that soft-deleted rooms return 404."""
    response = client.get(
        f"/api/v1/rooms/{sample_room_deleted.id}",
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 404


# ==================== SEARCH ROOMS TESTS (REQ-2.4) ====================

def test_search_rooms_by_capacity(client, regular_user_token, multiple_rooms):
    """Test searching rooms by minimum capacity (REQ-2.4)."""
    search_params = {"capacity": 20}

    response = client.post(
        "/api/v1/rooms/search",
        json=search_params,
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2  # Large Room 1 (50) and Executive Suite (30)
    for room in data["rooms"]:
        assert room["capacity"] >= 20


def test_search_rooms_by_equipment(client, regular_user_token, multiple_rooms):
    """Test searching rooms by required equipment (REQ-2.4)."""
    search_params = {"equipment": ["video_conference"]}

    response = client.post(
        "/api/v1/rooms/search",
        json=search_params,
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2  # Large Room 1 and Executive Suite
    for room in data["rooms"]:
        assert "video_conference" in room["equipment"]


def test_search_rooms_by_location(client, regular_user_token, multiple_rooms):
    """Test searching rooms by location (REQ-2.4)."""
    search_params = {"location": "Building B"}

    response = client.post(
        "/api/v1/rooms/search",
        json=search_params,
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2  # Large Room 1 and Executive Suite
    for room in data["rooms"]:
        assert "Building B" in room["location"]


def test_search_rooms_combined_filters(client, regular_user_token, multiple_rooms):
    """Test searching rooms with multiple filters (REQ-2.4)."""
    search_params = {
        "capacity": 25,
        "equipment": ["projector", "video_conference"],
        "location": "Building B"
    }

    response = client.post(
        "/api/v1/rooms/search",
        json=search_params,
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2  # Large Room 1 (50) and Executive Suite (30)


def test_search_rooms_no_results(client, regular_user_token, multiple_rooms):
    """Test searching with filters that match no rooms."""
    search_params = {
        "capacity": 100,  # No room has capacity >= 100
        "equipment": ["helicopter_pad"]
    }

    response = client.post(
        "/api/v1/rooms/search",
        json=search_params,
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert len(data["rooms"]) == 0


def test_search_only_available_rooms(client, regular_user_token, sample_room, sample_room_unavailable):
    """Test that search only returns available rooms."""
    search_params = {}  # Empty search (all rooms)

    response = client.post(
        "/api/v1/rooms/search",
        json=search_params,
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1  # Only available room
    assert data["rooms"][0]["name"] == sample_room.name


# ==================== UPDATE ROOM TESTS (REQ-2.2) ====================

def test_update_room_capacity_admin(client, admin_token, sample_room):
    """Test updating room capacity as admin (REQ-2.2)."""
    update_data = {"capacity": 30}

    response = client.put(
        f"/api/v1/rooms/{sample_room.id}",
        json=update_data,
        headers=get_auth_headers(admin_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert data["capacity"] == 30
    assert data["name"] == sample_room.name  # Other fields unchanged


def test_update_room_equipment_facility_manager(client, facility_manager_token, sample_room):
    """Test updating room equipment as facility manager (REQ-2.2)."""
    update_data = {"equipment": ["projector", "whiteboard", "TV", "sound_system"]}

    response = client.put(
        f"/api/v1/rooms/{sample_room.id}",
        json=update_data,
        headers=get_auth_headers(facility_manager_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["equipment"]) == 4


def test_update_room_multiple_fields(client, admin_token, sample_room):
    """Test updating multiple room fields at once (REQ-2.2)."""
    update_data = {
        "capacity": 35,
        "equipment": ["projector", "video_conference"],
        "description": "Updated description"
    }

    response = client.put(
        f"/api/v1/rooms/{sample_room.id}",
        json=update_data,
        headers=get_auth_headers(admin_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert data["capacity"] == 35
    assert len(data["equipment"]) == 2
    assert data["description"] == "Updated description"


def test_update_room_forbidden_regular_user(client, regular_user_token, sample_room):
    """Test that regular users cannot update rooms."""
    update_data = {"capacity": 100}

    response = client.put(
        f"/api/v1/rooms/{sample_room.id}",
        json=update_data,
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 403
    data = response.json()
    assert data["error"]["code"] == "INSUFFICIENT_PERMISSIONS"


def test_update_room_not_found(client, admin_token):
    """Test updating a non-existent room returns 404."""
    fake_id = str(uuid4())
    update_data = {"capacity": 25}

    response = client.put(
        f"/api/v1/rooms/{fake_id}",
        json=update_data,
        headers=get_auth_headers(admin_token)
    )

    assert response.status_code == 404


def test_update_room_duplicate_name(client, admin_token, multiple_rooms):
    """Test updating room name to an existing name fails."""
    room1 = multiple_rooms[0]
    room2 = multiple_rooms[1]

    update_data = {"name": room2.name}  # Try to use room2's name

    response = client.put(
        f"/api/v1/rooms/{room1.id}",
        json=update_data,
        headers=get_auth_headers(admin_token)
    )

    assert response.status_code == 400
    data = response.json()
    assert data["error"]["code"] == "ROOM_NAME_EXISTS"


# ==================== DELETE ROOM TESTS (REQ-2.3) ====================

def test_delete_room_admin(client, admin_token, sample_room):
    """Test soft deleting a room as admin (REQ-2.3)."""
    response = client.delete(
        f"/api/v1/rooms/{sample_room.id}",
        headers=get_auth_headers(admin_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert sample_room.name in data["message"]

    # Verify room is soft deleted (not in list)
    response = client.get(
        "/api/v1/rooms",
        headers=get_auth_headers(admin_token)
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0


def test_delete_room_facility_manager(client, facility_manager_token, sample_room):
    """Test deleting a room as facility manager (REQ-2.3)."""
    response = client.delete(
        f"/api/v1/rooms/{sample_room.id}",
        headers=get_auth_headers(facility_manager_token)
    )

    assert response.status_code == 200


def test_delete_room_forbidden_regular_user(client, regular_user_token, sample_room):
    """Test that regular users cannot delete rooms."""
    response = client.delete(
        f"/api/v1/rooms/{sample_room.id}",
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 403


def test_delete_room_not_found(client, admin_token):
    """Test deleting a non-existent room returns 404."""
    fake_id = str(uuid4())

    response = client.delete(
        f"/api/v1/rooms/{fake_id}",
        headers=get_auth_headers(admin_token)
    )

    assert response.status_code == 404


# ==================== TOGGLE AVAILABILITY TESTS (REQ-2.5) ====================

def test_toggle_availability_to_unavailable(client, admin_token, sample_room):
    """Test marking room as unavailable (REQ-2.5)."""
    response = client.patch(
        f"/api/v1/rooms/{sample_room.id}/availability?is_available=false",
        headers=get_auth_headers(admin_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert data["is_available"] is False

    # Verify room doesn't appear in search
    search_response = client.post(
        "/api/v1/rooms/search",
        json={},
        headers=get_auth_headers(admin_token)
    )
    assert search_response.json()["total"] == 0


def test_toggle_availability_to_available(client, facility_manager_token, sample_room_unavailable):
    """Test marking room as available (REQ-2.5)."""
    response = client.patch(
        f"/api/v1/rooms/{sample_room_unavailable.id}/availability?is_available=true",
        headers=get_auth_headers(facility_manager_token)
    )

    assert response.status_code == 200
    data = response.json()
    assert data["is_available"] is True


def test_toggle_availability_forbidden_regular_user(client, regular_user_token, sample_room):
    """Test that regular users cannot toggle availability."""
    response = client.patch(
        f"/api/v1/rooms/{sample_room.id}/availability?is_available=false",
        headers=get_auth_headers(regular_user_token)
    )

    assert response.status_code == 403


def test_toggle_availability_not_found(client, admin_token):
    """Test toggling availability for non-existent room returns 404."""
    fake_id = str(uuid4())

    response = client.patch(
        f"/api/v1/rooms/{fake_id}/availability?is_available=false",
        headers=get_auth_headers(admin_token)
    )

    assert response.status_code == 404


# ==================== RBAC TESTS ====================

def test_moderator_can_view_rooms(client, moderator_token, sample_room):
    """Test that moderators can view rooms."""
    response = client.get(
        "/api/v1/rooms",
        headers=get_auth_headers(moderator_token)
    )

    assert response.status_code == 200


def test_moderator_cannot_create_rooms(client, moderator_token):
    """Test that moderators cannot create rooms."""
    room_data = {
        "name": "Unauthorized Room",
        "capacity": 10,
        "location": "Building A"
    }

    response = client.post(
        "/api/v1/rooms",
        json=room_data,
        headers=get_auth_headers(moderator_token)
    )

    assert response.status_code == 403


def test_service_account_can_search_rooms(client, service_account_token, multiple_rooms):
    """Test that service accounts can search rooms."""
    search_params = {"capacity": 10}

    response = client.post(
        "/api/v1/rooms/search",
        json=search_params,
        headers=get_auth_headers(service_account_token)
    )

    assert response.status_code == 200
