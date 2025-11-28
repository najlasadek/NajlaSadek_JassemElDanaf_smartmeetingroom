"""
Rooms Router Module

API endpoints for room management (REQ-2.1 to REQ-2.5).
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List
from uuid import UUID

from app.database import get_db
from app.schemas import (
    RoomCreateRequest,
    RoomUpdateRequest,
    RoomSearchRequest,
    RoomResponse,
    RoomListResponse,
    MessageResponse
)
from app.crud import (
    create_room,
    get_room_by_id,
    get_all_rooms,
    search_rooms,
    update_room,
    delete_room,
    toggle_room_availability,
    room_name_exists
)
from app.dependencies import (
    get_current_user,
    require_admin_or_facility_manager
)

router = APIRouter(prefix="/api/v1/rooms", tags=["rooms"])


# ==================== PUBLIC/USER ENDPOINTS ====================

@router.get("", response_model=RoomListResponse, summary="List all rooms")
def list_rooms(
    include_unavailable: bool = Query(False, description="Include unavailable rooms"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieve all active rooms.

    **Access:** All authenticated users

    **Query Parameters:**
    - `include_unavailable` (bool): If true, include unavailable rooms. Default: false.

    **Returns:**
    - List of room objects with total count

    **Example Response:**
    ```json
    {
        "rooms": [
            {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "name": "Conference Room A",
                "capacity": 20,
                "equipment": ["projector", "whiteboard", "tv"],
                "location": "Building A, Floor 2, Room 201",
                "description": "Large conference room",
                "is_available": true,
                "is_active": true,
                "created_at": "2025-01-15T10:00:00",
                "updated_at": "2025-01-15T10:00:00"
            }
        ],
        "total": 1
    }
    ```
    """
    rooms = get_all_rooms(db, include_unavailable=include_unavailable)
    return RoomListResponse(rooms=rooms, total=len(rooms))


@router.get("/{room_id}", response_model=RoomResponse, summary="Get specific room")
def get_room(
    room_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieve details of a specific room by ID.

    **Access:** All authenticated users

    **Path Parameters:**
    - `room_id` (UUID): Room unique identifier

    **Returns:**
    - Room object with full details

    **Errors:**
    - `404 Not Found`: Room does not exist or has been deleted
    """
    room = get_room_by_id(db, room_id)

    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "ROOM_NOT_FOUND",
                    "message": f"Room with ID '{room_id}' not found",
                    "details": "The room may have been deleted or does not exist"
                }
            }
        )

    return room


@router.post("/search", response_model=RoomListResponse, summary="Search available rooms (REQ-2.4)")
def search_available_rooms(
    search_params: RoomSearchRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Search for available rooms by capacity, equipment, and location (REQ-2.4).

    **Access:** All authenticated users

    **Request Body:**
    ```json
    {
        "capacity": 15,
        "equipment": ["projector", "whiteboard"],
        "location": "Building A"
    }
    ```

    **Search Logic:**
    - `capacity`: Finds rooms with capacity >= requested value
    - `equipment`: Finds rooms that have ALL requested equipment (AND logic)
    - `location`: Partial case-insensitive match
    - Only returns available rooms (is_available=true)

    **Returns:**
    - List of matching rooms sorted by capacity (descending)

    **Example Use Cases:**
    - Find rooms for 15+ people: `{"capacity": 15}`
    - Find rooms with projector in Building A: `{"equipment": ["projector"], "location": "Building A"}`
    - Find large rooms with video conference: `{"capacity": 50, "equipment": ["video_conference"]}`
    """
    rooms = search_rooms(db, search_params)
    return RoomListResponse(rooms=rooms, total=len(rooms))


# ==================== ADMIN/FACILITY MANAGER ENDPOINTS ====================

@router.post("", response_model=RoomResponse, status_code=status.HTTP_201_CREATED, summary="Create new room (REQ-2.1)")
def create_new_room(
    room_data: RoomCreateRequest,
    current_user: dict = Depends(require_admin_or_facility_manager),
    db: Session = Depends(get_db)
):
    """
    Add a new meeting room to the system (REQ-2.1).

    **Access:** Admin, Facility Manager only

    **Request Body:**
    ```json
    {
        "name": "Conference Room A",
        "capacity": 20,
        "equipment": ["projector", "whiteboard", "TV", "video_conference"],
        "location": "Building A, Floor 2, Room 201",
        "description": "Large conference room with modern AV equipment"
    }
    ```

    **Validation:**
    - `name`: 3-100 characters, unique, cannot be only whitespace
    - `capacity`: 1-1000 people
    - `equipment`: Optional array of strings, duplicates removed
    - `location`: 5-200 characters, cannot be only whitespace
    - `description`: Optional, max 1000 characters

    **Returns:**
    - Created room object with generated ID and timestamps

    **Errors:**
    - `400 Bad Request`: Room name already exists
    - `403 Forbidden`: User role not authorized (must be admin or facility_manager)
    """
    # Check if room name already exists
    if room_name_exists(db, room_data.name):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": {
                    "code": "ROOM_NAME_EXISTS",
                    "message": f"Room with name '{room_data.name}' already exists",
                    "details": "Room names must be unique. Please choose a different name."
                }
            }
        )

    try:
        room = create_room(db, room_data)
        return room
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": {
                    "code": "DATABASE_ERROR",
                    "message": "Failed to create room due to database constraint",
                    "details": str(e)
                }
            }
        )


@router.put("/{room_id}", response_model=RoomResponse, summary="Update room details (REQ-2.2)")
def update_room_details(
    room_id: UUID,
    room_data: RoomUpdateRequest,
    current_user: dict = Depends(require_admin_or_facility_manager),
    db: Session = Depends(get_db)
):
    """
    Update room details (REQ-2.2).

    **Access:** Admin, Facility Manager only

    **Path Parameters:**
    - `room_id` (UUID): Room unique identifier

    **Request Body (all fields optional):**
    ```json
    {
        "capacity": 25,
        "equipment": ["projector", "whiteboard", "TV", "video_conference", "screen"],
        "is_available": true
    }
    ```

    **Validation:**
    - Only provided fields will be updated
    - `name`: Must be unique if changed
    - `capacity`: 1-1000 people
    - `equipment`: Array of strings, duplicates removed

    **Returns:**
    - Updated room object

    **Errors:**
    - `404 Not Found`: Room does not exist
    - `400 Bad Request`: Room name already exists (if name is being changed)
    - `403 Forbidden`: User role not authorized
    """
    # Check if room exists
    existing_room = get_room_by_id(db, room_id)
    if not existing_room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "ROOM_NOT_FOUND",
                    "message": f"Room with ID '{room_id}' not found",
                    "details": "Cannot update a room that does not exist"
                }
            }
        )

    # Check if new name already exists (if name is being changed)
    if room_data.name and room_data.name != existing_room.name:
        if room_name_exists(db, room_data.name, exclude_room_id=room_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": {
                        "code": "ROOM_NAME_EXISTS",
                        "message": f"Room with name '{room_data.name}' already exists",
                        "details": "Room names must be unique. Please choose a different name."
                    }
                }
            )

    try:
        updated_room = update_room(db, room_id, room_data)
        return updated_room
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": {
                    "code": "DATABASE_ERROR",
                    "message": "Failed to update room due to database constraint",
                    "details": str(e)
                }
            }
        )


@router.delete("/{room_id}", response_model=MessageResponse, summary="Delete room (REQ-2.3)")
def delete_room_endpoint(
    room_id: UUID,
    current_user: dict = Depends(require_admin_or_facility_manager),
    db: Session = Depends(get_db)
):
    """
    Delete a room (soft delete) (REQ-2.3).

    **Access:** Admin, Facility Manager only

    **Path Parameters:**
    - `room_id` (UUID): Room unique identifier

    **Behavior:**
    - This is a soft delete - sets `is_active=false`
    - Room data is preserved for historical bookings and reviews
    - Room will no longer appear in search results or room lists

    **Returns:**
    ```json
    {
        "message": "Room 'Conference Room A' has been successfully deleted"
    }
    ```

    **Errors:**
    - `404 Not Found`: Room does not exist or already deleted
    - `403 Forbidden`: User role not authorized
    """
    room = get_room_by_id(db, room_id)

    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "ROOM_NOT_FOUND",
                    "message": f"Room with ID '{room_id}' not found",
                    "details": "Cannot delete a room that does not exist"
                }
            }
        )

    success = delete_room(db, room_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "DELETE_FAILED",
                    "message": "Failed to delete room",
                    "details": "An unexpected error occurred"
                }
            }
        )

    return MessageResponse(message=f"Room '{room.name}' has been successfully deleted")


@router.patch("/{room_id}/availability", response_model=RoomResponse, summary="Toggle room availability (REQ-2.5)")
def toggle_availability(
    room_id: UUID,
    is_available: bool = Query(..., description="New availability status"),
    current_user: dict = Depends(require_admin_or_facility_manager),
    db: Session = Depends(get_db)
):
    """
    Toggle room availability status (REQ-2.5).

    **Access:** Admin, Facility Manager only

    **Path Parameters:**
    - `room_id` (UUID): Room unique identifier

    **Query Parameters:**
    - `is_available` (bool): New availability status (true=available, false=unavailable)

    **Use Cases:**
    - Set to `false`: Room under maintenance, renovation, or temporarily closed
    - Set to `true`: Room is ready for booking again

    **Returns:**
    - Updated room object with new availability status

    **Example Request:**
    ```
    PATCH /api/v1/rooms/{room_id}/availability?is_available=false
    ```

    **Errors:**
    - `404 Not Found`: Room does not exist
    - `403 Forbidden`: User role not authorized
    """
    room = toggle_room_availability(db, room_id, is_available)

    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "ROOM_NOT_FOUND",
                    "message": f"Room with ID '{room_id}' not found",
                    "details": "Cannot update availability for a room that does not exist"
                }
            }
        )

    status_text = "available" if is_available else "unavailable"
    return room
