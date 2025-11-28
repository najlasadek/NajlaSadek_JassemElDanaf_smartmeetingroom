"""
CRUD Operations Module for Bookings Service

Database operations for booking management with conflict detection (REQ-3.1 to REQ-3.6).
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import List, Optional, Tuple
from uuid import UUID
from datetime import datetime
from app.models import Booking, BookingStatus
from app.schemas import BookingCreateRequest, BookingUpdateRequest
import httpx
from app.config import settings
from app.auth import create_service_token


async def validate_room_exists(room_id: UUID) -> bool:
    """
    Validate that room exists in Rooms Service.

    Args:
        room_id (UUID): Room unique identifier

    Returns:
        bool: True if room exists and is available, False otherwise
    """
    try:
        token = create_service_token()
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.rooms_service_url}/api/v1/rooms/{room_id}",
                headers={"Authorization": f"Bearer {token}"},
                timeout=5.0
            )
            if response.status_code == 200:
                room_data = response.json()
                return room_data.get("is_available", False) and room_data.get("is_active", False)
            return False
    except Exception:
        return False


def check_booking_conflicts(
    db: Session,
    room_id: UUID,
    start_time: datetime,
    end_time: datetime,
    exclude_booking_id: Optional[UUID] = None
) -> List[Booking]:
    """
    Check for conflicting bookings in the same room during the given time period.

    Args:
        db (Session): Database session
        room_id (UUID): Room unique identifier
        start_time (datetime): Desired start time
        end_time (datetime): Desired end time
        exclude_booking_id (UUID): Optional booking ID to exclude (for updates)

    Returns:
        List[Booking]: List of conflicting bookings (empty if no conflicts)

    Conflict Logic:
        Two bookings conflict if they overlap in time:
        - Booking A: [start_a, end_a]
        - Booking B: [start_b, end_b]
        - Conflict if: start_a < end_b AND end_a > start_b

    Example:
        ```python
        conflicts = check_booking_conflicts(
            db, room_id,
            datetime(2025, 1, 20, 14, 0),
            datetime(2025, 1, 20, 16, 0)
        )
        if conflicts:
            raise HTTPException(400, "Room is already booked")
        ```
    """
    query = db.query(Booking).filter(
        and_(
            Booking.room_id == room_id,
            Booking.is_active == True,
            Booking.status.in_([BookingStatus.CONFIRMED, BookingStatus.PENDING]),
            # Overlap condition: new_start < existing_end AND new_end > existing_start
            Booking.start_time < end_time,
            Booking.end_time > start_time
        )
    )

    if exclude_booking_id:
        query = query.filter(Booking.id != exclude_booking_id)

    return query.all()


async def create_booking(db: Session, booking_data: BookingCreateRequest, user_id: UUID) -> Booking:
    """
    Create a new booking (REQ-3.2).

    Args:
        db (Session): Database session
        booking_data (BookingCreateRequest): Booking creation data
        user_id (UUID): User making the booking

    Returns:
        Booking: Created booking object

    Raises:
        ValueError: If room doesn't exist or time conflicts occur

    Example:
        ```python
        booking = await create_booking(db, BookingCreateRequest(
            room_id=room_id,
            start_time=datetime(2025, 1, 20, 14, 0),
            end_time=datetime(2025, 1, 20, 16, 0),
            purpose="Team Meeting"
        ), user_id)
        ```
    """
    # Validate room exists and is available
    room_exists = await validate_room_exists(booking_data.room_id)
    if not room_exists:
        raise ValueError("Room does not exist or is not available")

    # Check for conflicts
    conflicts = check_booking_conflicts(
        db,
        booking_data.room_id,
        booking_data.start_time,
        booking_data.end_time
    )

    if conflicts:
        raise ValueError(f"Room is already booked for this time period. Found {len(conflicts)} conflicting booking(s)")

    # Create booking
    db_booking = Booking(
        user_id=user_id,
        room_id=booking_data.room_id,
        start_time=booking_data.start_time,
        end_time=booking_data.end_time,
        purpose=booking_data.purpose,
        notes=booking_data.notes,
        status=BookingStatus.CONFIRMED,
        is_active=True
    )

    db.add(db_booking)
    db.commit()
    db.refresh(db_booking)

    return db_booking


def get_booking_by_id(db: Session, booking_id: UUID) -> Optional[Booking]:
    """
    Retrieve a specific booking by ID.

    Args:
        db (Session): Database session
        booking_id (UUID): Booking unique identifier

    Returns:
        Booking: Booking object if found, None otherwise
    """
    return db.query(Booking).filter(
        and_(
            Booking.id == booking_id,
            Booking.is_active == True
        )
    ).first()


def get_user_bookings(db: Session, user_id: UUID, include_past: bool = False) -> List[Booking]:
    """
    Retrieve all bookings for a specific user (REQ-3.6).

    Args:
        db (Session): Database session
        user_id (UUID): User unique identifier
        include_past: If False, only return upcoming and current bookings

    Returns:
        List[Booking]: List of user's bookings

    Example:
        ```python
        # Get all upcoming bookings
        bookings = get_user_bookings(db, user_id, include_past=False)

        # Get full booking history
        history = get_user_bookings(db, user_id, include_past=True)
        ```
    """
    query = db.query(Booking).filter(
        and_(
            Booking.user_id == user_id,
            Booking.is_active == True
        )
    )

    if not include_past:
        query = query.filter(Booking.end_time >= datetime.utcnow())

    return query.order_by(Booking.start_time.desc()).all()


def get_all_bookings(db: Session, room_id: Optional[UUID] = None) -> List[Booking]:
    """
    Retrieve all bookings (REQ-3.1).

    Args:
        db (Session): Database session
        room_id (UUID): Optional filter by room

    Returns:
        List[Booking]: List of booking objects

    Example:
        ```python
        # Get all bookings
        all_bookings = get_all_bookings(db)

        # Get bookings for specific room
        room_bookings = get_all_bookings(db, room_id=room_id)
        ```
    """
    query = db.query(Booking).filter(Booking.is_active == True)

    if room_id:
        query = query.filter(Booking.room_id == room_id)

    return query.order_by(Booking.start_time.desc()).all()


def get_room_availability(
    db: Session,
    room_id: UUID,
    start_time: datetime,
    end_time: datetime
) -> Tuple[bool, List[Booking]]:
    """
    Check if a room is available for a given time period (REQ-3.5).

    Args:
        db (Session): Database session
        room_id (UUID): Room unique identifier
        start_time (datetime): Desired start time
        end_time (datetime): Desired end time

    Returns:
        Tuple[bool, List[Booking]]: (is_available, conflicting_bookings)

    Example:
        ```python
        is_available, conflicts = get_room_availability(
            db, room_id,
            datetime(2025, 1, 20, 14, 0),
            datetime(2025, 1, 20, 16, 0)
        )
        if is_available:
            print("Room is available!")
        else:
            print(f"Room has {len(conflicts)} conflicting bookings")
        ```
    """
    conflicts = check_booking_conflicts(db, room_id, start_time, end_time)
    is_available = len(conflicts) == 0
    return is_available, conflicts


async def update_booking(
    db: Session,
    booking_id: UUID,
    booking_data: BookingUpdateRequest,
    user_id: UUID
) -> Optional[Booking]:
    """
    Update booking details (REQ-3.3).

    Args:
        db (Session): Database session
        booking_id (UUID): Booking unique identifier
        booking_data (BookingUpdateRequest): Updated booking data
        user_id (UUID): User making the update

    Returns:
        Booking: Updated booking object if found, None otherwise

    Raises:
        ValueError: If time conflicts occur or room doesn't exist

    Example:
        ```python
        booking = await update_booking(db, booking_id, BookingUpdateRequest(
            start_time=datetime(2025, 1, 20, 15, 0),
            end_time=datetime(2025, 1, 20, 17, 0)
        ), user_id)
        ```

    Note:
        Only updates provided fields. Checks for conflicts if time/room changed.
    """
    db_booking = get_booking_by_id(db, booking_id)

    if not db_booking:
        return None

    # Update data dictionary
    update_data = booking_data.model_dump(exclude_unset=True)

    # Determine new time window (use existing if not provided)
    new_room_id = update_data.get("room_id", db_booking.room_id)
    new_start = update_data.get("start_time", db_booking.start_time)
    new_end = update_data.get("end_time", db_booking.end_time)

    # Validate new room exists if room is being changed
    if "room_id" in update_data:
        room_exists = await validate_room_exists(new_room_id)
        if not room_exists:
            raise ValueError("Room does not exist or is not available")

    # Check for conflicts if time or room changed
    if "start_time" in update_data or "end_time" in update_data or "room_id" in update_data:
        conflicts = check_booking_conflicts(
            db,
            new_room_id,
            new_start,
            new_end,
            exclude_booking_id=booking_id
        )

        if conflicts:
            raise ValueError(f"Room is already booked for this time period. Found {len(conflicts)} conflicting booking(s)")

    # Apply updates
    for field, value in update_data.items():
        setattr(db_booking, field, value)

    db.commit()
    db.refresh(db_booking)

    return db_booking


def cancel_booking(db: Session, booking_id: UUID, user_id: UUID) -> bool:
    """
    Cancel a booking (REQ-3.4).

    Args:
        db (Session): Database session
        booking_id (UUID): Booking unique identifier
        user_id (UUID): User cancelling the booking

    Returns:
        bool: True if booking was cancelled, False if not found

    Example:
        ```python
        success = cancel_booking(db, booking_id, user_id)
        ```

    Note:
        Sets status to CANCELLED. Does NOT soft delete (is_active remains True).
        This preserves booking history for reporting.
    """
    db_booking = get_booking_by_id(db, booking_id)

    if not db_booking:
        return False

    db_booking.status = BookingStatus.CANCELLED
    db.commit()

    return True


def delete_booking(db: Session, booking_id: UUID) -> bool:
    """
    Soft delete a booking (admin only).

    Args:
        db (Session): Database session
        booking_id (UUID): Booking unique identifier

    Returns:
        bool: True if booking was deleted, False if not found

    Note:
        This is a soft delete - sets is_active=False.
        Regular users should use cancel_booking() instead.
    """
    db_booking = get_booking_by_id(db, booking_id)

    if not db_booking:
        return False

    db_booking.is_active = False
    db.commit()

    return True


def get_booking_count(db: Session, user_id: Optional[UUID] = None) -> int:
    """
    Get total count of active bookings.

    Args:
        db (Session): Database session
        user_id (UUID): Optional filter by user

    Returns:
        int: Number of active bookings
    """
    query = db.query(Booking).filter(Booking.is_active == True)

    if user_id:
        query = query.filter(Booking.user_id == user_id)

    return query.count()


def mark_completed_bookings(db: Session) -> int:
    """
    Mark past bookings as completed (background task).

    Args:
        db (Session): Database session

    Returns:
        int: Number of bookings marked as completed

    Use Case:
        Called periodically to update booking statuses
    """
    now = datetime.utcnow()

    result = db.query(Booking).filter(
        and_(
            Booking.end_time < now,
            Booking.status == BookingStatus.CONFIRMED,
            Booking.is_active == True
        )
    ).update({"status": BookingStatus.COMPLETED}, synchronize_session=False)

    db.commit()

    return result
