"""
Bookings Router Module

API endpoints for booking management (REQ-3.1 to REQ-3.6).
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from app.database import get_db
from app.schemas import (
    BookingCreateRequest,
    BookingUpdateRequest,
    AvailabilityCheckRequest,
    BookingResponse,
    BookingListResponse,
    AvailabilityResponse,
    MessageResponse
)
from app.crud import (
    create_booking,
    get_booking_by_id,
    get_user_bookings,
    get_all_bookings,
    get_room_availability,
    update_booking,
    cancel_booking,
    delete_booking
)
from app.dependencies import (
    get_current_user,
    require_admin_or_auditor
)

router = APIRouter(prefix="/api/v1/bookings", tags=["bookings"])


# ==================== USER ENDPOINTS ====================

@router.get("/my", response_model=BookingListResponse, summary="Get my bookings (REQ-3.6)")
async def get_my_bookings(
    include_past: bool = Query(False, description="Include past bookings"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieve booking history for current user (REQ-3.6).

    **Access:** All authenticated users

    **Query Parameters:**
    - `include_past` (bool): If true, include past bookings. Default: false (only upcoming).

    **Returns:**
    - List of user's bookings

    **Example:**
    ```
    GET /api/v1/bookings/my?include_past=true
    ```
    """
    user_id = UUID(current_user["user_id"])
    bookings = get_user_bookings(db, user_id, include_past=include_past)
    return BookingListResponse(bookings=bookings, total=len(bookings))


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED, summary="Create booking (REQ-3.2)")
async def create_new_booking(
    booking_data: BookingCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new room booking (REQ-3.2).

    **Access:** All authenticated users

    **Request Body:**
    ```json
    {
        "room_id": "123e4567-e89b-12d3-a456-426614174000",
        "start_time": "2025-01-20T14:00:00",
        "end_time": "2025-01-20T16:00:00",
        "purpose": "Team Meeting",
        "notes": "Quarterly planning"
    }
    ```

    **Validation:**
    - Room must exist and be available
    - Start time must be in the future
    - End time must be after start time
    - No conflicting bookings for the same room

    **Returns:**
    - Created booking object

    **Errors:**
    - `400 Bad Request`: Room unavailable or time conflict
    - `404 Not Found`: Room doesn't exist
    """
    try:
        user_id = UUID(current_user["user_id"])
        booking = await create_booking(db, booking_data, user_id)
        return booking
    except ValueError as e:
        error_msg = str(e)
        if "does not exist" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "ROOM_NOT_FOUND",
                        "message": error_msg,
                        "details": "The requested room does not exist or is not available"
                    }
                }
            )
        elif "already booked" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": {
                        "code": "BOOKING_CONFLICT",
                        "message": error_msg,
                        "details": "Choose a different time or room"
                    }
                }
            )
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "VALIDATION_ERROR", "message": error_msg}})


@router.get("/{booking_id}", response_model=BookingResponse, summary="Get booking by ID")
async def get_booking(
    booking_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieve details of a specific booking.

    **Access:** Owner or admin/auditor

    **Path Parameters:**
    - `booking_id` (UUID): Booking unique identifier

    **Returns:**
    - Booking object

    **Errors:**
    - `404 Not Found`: Booking doesn't exist
    - `403 Forbidden`: Not owner or admin
    """
    booking = get_booking_by_id(db, booking_id)

    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "BOOKING_NOT_FOUND", "message": f"Booking with ID '{booking_id}' not found"}}
        )

    # Check ownership or admin
    user_id = current_user["user_id"]
    user_role = current_user["role"]

    if str(booking.user_id) != user_id and user_role not in ["admin", "auditor", "facility_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": {"code": "ACCESS_DENIED", "message": "You can only view your own bookings"}}
        )

    return booking


@router.put("/{booking_id}", response_model=BookingResponse, summary="Update booking (REQ-3.3)")
async def update_booking_endpoint(
    booking_id: UUID,
    booking_data: BookingUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update booking details (REQ-3.3).

    **Access:** Owner or admin

    **Request Body (all fields optional):**
    ```json
    {
        "start_time": "2025-01-20T15:00:00",
        "end_time": "2025-01-20T17:00:00",
        "purpose": "Extended Meeting"
    }
    ```

    **Returns:**
    - Updated booking object

    **Errors:**
    - `404 Not Found`: Booking doesn't exist
    - `403 Forbidden`: Not owner or admin
    - `400 Bad Request`: Time conflict
    """
    existing_booking = get_booking_by_id(db, booking_id)

    if not existing_booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "BOOKING_NOT_FOUND", "message": "Booking not found"}})

    # Check ownership
    user_id = UUID(current_user["user_id"])
    user_role = current_user["role"]

    if existing_booking.user_id != user_id and user_role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": "ACCESS_DENIED", "message": "You can only update your own bookings"}})

    try:
        updated_booking = await update_booking(db, booking_id, booking_data, user_id)
        return updated_booking
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "UPDATE_FAILED", "message": str(e)}})


@router.delete("/{booking_id}", response_model=MessageResponse, summary="Cancel booking (REQ-3.4)")
async def cancel_booking_endpoint(
    booking_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Cancel a booking (REQ-3.4).

    **Access:** Owner or admin

    **Returns:**
    ```json
    {
        "message": "Booking cancelled successfully"
    }
    ```

    **Errors:**
    - `404 Not Found`: Booking doesn't exist
    - `403 Forbidden`: Not owner or admin
    """
    booking = get_booking_by_id(db, booking_id)

    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "BOOKING_NOT_FOUND", "message": "Booking not found"}})

    user_id = UUID(current_user["user_id"])
    user_role = current_user["role"]

    if booking.user_id != user_id and user_role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": "ACCESS_DENIED", "message": "You can only cancel your own bookings"}})

    success = cancel_booking(db, booking_id, user_id)

    if not success:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail={"error": {"code": "CANCEL_FAILED", "message": "Failed to cancel booking"}})

    return MessageResponse(message="Booking cancelled successfully")


@router.post("/availability", response_model=AvailabilityResponse, summary="Check room availability (REQ-3.5)")
async def check_availability(
    availability_data: AvailabilityCheckRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Check if a room is available for a given time period (REQ-3.5).

    **Access:** All authenticated users

    **Request Body:**
    ```json
    {
        "room_id": "123e4567-e89b-12d3-a456-426614174000",
        "start_time": "2025-01-20T14:00:00",
        "end_time": "2025-01-20T16:00:00"
    }
    ```

    **Returns:**
    ```json
    {
        "room_id": "...",
        "start_time": "...",
        "end_time": "...",
        "is_available": true,
        "conflicting_bookings": []
    }
    ```
    """
    is_available, conflicts = get_room_availability(
        db,
        availability_data.room_id,
        availability_data.start_time,
        availability_data.end_time
    )

    return AvailabilityResponse(
        room_id=availability_data.room_id,
        start_time=availability_data.start_time,
        end_time=availability_data.end_time,
        is_available=is_available,
        conflicting_bookings=conflicts
    )


# ==================== ADMIN/AUDITOR ENDPOINTS ====================

@router.get("", response_model=BookingListResponse, summary="Get all bookings (REQ-3.1)")
async def list_all_bookings(
    room_id: Optional[UUID] = Query(None, description="Filter by room"),
    current_user: dict = Depends(require_admin_or_auditor),
    db: Session = Depends(get_db)
):
    """
    Retrieve all bookings (REQ-3.1).

    **Access:** Admin, Auditor, Facility Manager, Moderator only

    **Query Parameters:**
    - `room_id` (optional): Filter by specific room

    **Returns:**
    - List of all bookings

    **Example:**
    ```
    GET /api/v1/bookings
    GET /api/v1/bookings?room_id=123e4567-e89b-12d3-a456-426614174000
    ```
    """
    bookings = get_all_bookings(db, room_id=room_id)
    return BookingListResponse(bookings=bookings, total=len(bookings))


@router.delete("/{booking_id}/force", response_model=MessageResponse, summary="Force delete booking (Admin)")
async def force_delete_booking(
    booking_id: UUID,
    current_user: dict = Depends(require_admin_or_auditor),
    db: Session = Depends(get_db)
):
    """
    Force delete a booking (soft delete).

    **Access:** Admin only

    **Note:** This is different from cancellation - it soft deletes the booking.
    """
    if current_user["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": "ADMIN_ONLY", "message": "Only admins can force delete bookings"}})

    success = delete_booking(db, booking_id)

    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "BOOKING_NOT_FOUND", "message": "Booking not found"}})

    return MessageResponse(message="Booking permanently deleted")
