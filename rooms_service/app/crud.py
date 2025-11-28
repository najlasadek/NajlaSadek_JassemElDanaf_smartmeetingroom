"""
CRUD Operations Module for Rooms Service

Database operations for room management (REQ-2.1 to REQ-2.5).
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import List, Optional
from uuid import UUID
from app.models import Room
from app.schemas import RoomCreateRequest, RoomUpdateRequest, RoomSearchRequest


def create_room(db: Session, room_data: RoomCreateRequest) -> Room:
    """
    Create a new meeting room (REQ-2.1).

    Args:
        db (Session): Database session
        room_data (RoomCreateRequest): Room creation data

    Returns:
        Room: Created room object

    Raises:
        IntegrityError: If room name already exists

    Example:
        ```python
        room = create_room(db, RoomCreateRequest(
            name="Conference Room A",
            capacity=20,
            equipment=["projector", "whiteboard"],
            location="Building A, Floor 2"
        ))
        ```
    """
    db_room = Room(
        name=room_data.name,
        capacity=room_data.capacity,
        equipment=room_data.equipment or [],
        location=room_data.location,
        description=room_data.description,
        is_available=True,
        is_active=True
    )

    db.add(db_room)
    db.commit()
    db.refresh(db_room)

    return db_room


def get_room_by_id(db: Session, room_id: UUID) -> Optional[Room]:
    """
    Retrieve a specific room by ID.

    Args:
        db (Session): Database session
        room_id (UUID): Room unique identifier

    Returns:
        Room: Room object if found, None otherwise

    Example:
        ```python
        room = get_room_by_id(db, UUID("123e4567-e89b-12d3-a456-426614174000"))
        ```
    """
    return db.query(Room).filter(
        and_(
            Room.id == room_id,
            Room.is_active == True
        )
    ).first()


def get_room_by_name(db: Session, name: str) -> Optional[Room]:
    """
    Retrieve a specific room by name.

    Args:
        db (Session): Database session
        name (str): Room name

    Returns:
        Room: Room object if found, None otherwise

    Example:
        ```python
        room = get_room_by_name(db, "Conference Room A")
        ```
    """
    return db.query(Room).filter(
        and_(
            Room.name == name,
            Room.is_active == True
        )
    ).first()


def get_all_rooms(db: Session, include_unavailable: bool = False) -> List[Room]:
    """
    Retrieve all active rooms.

    Args:
        db (Session): Database session
        include_unavailable (bool): If False, only return available rooms

    Returns:
        List[Room]: List of room objects

    Example:
        ```python
        rooms = get_all_rooms(db)  # Only available rooms
        all_rooms = get_all_rooms(db, include_unavailable=True)  # All rooms
        ```
    """
    query = db.query(Room).filter(Room.is_active == True)

    if not include_unavailable:
        query = query.filter(Room.is_available == True)

    return query.order_by(Room.name).all()


def search_rooms(db: Session, search_params: RoomSearchRequest) -> List[Room]:
    """
    Search for available rooms by capacity, equipment, and location (REQ-2.4).

    Args:
        db (Session): Database session
        search_params (RoomSearchRequest): Search criteria

    Returns:
        List[Room]: List of matching rooms

    Example:
        ```python
        # Find rooms with capacity >= 15, projector, in Building A
        rooms = search_rooms(db, RoomSearchRequest(
            capacity=15,
            equipment=["projector"],
            location="Building A"
        ))
        ```

    Search Logic:
        - capacity: Find rooms with capacity >= requested capacity
        - equipment: Find rooms that have ALL requested equipment (AND logic)
        - location: Partial case-insensitive match
        - Only returns available and active rooms
    """
    query = db.query(Room).filter(
        and_(
            Room.is_active == True,
            Room.is_available == True
        )
    )

    # Filter by minimum capacity
    if search_params.capacity is not None:
        query = query.filter(Room.capacity >= search_params.capacity)

    # Filter by required equipment (room must have ALL requested equipment)
    if search_params.equipment:
        for item in search_params.equipment:
            # PostgreSQL ARRAY contains operator
            query = query.filter(Room.equipment.contains([item]))

    # Filter by location (partial match, case-insensitive)
    if search_params.location:
        query = query.filter(Room.location.ilike(f"%{search_params.location}%"))

    return query.order_by(Room.capacity.desc()).all()


def update_room(db: Session, room_id: UUID, room_data: RoomUpdateRequest) -> Optional[Room]:
    """
    Update room details (REQ-2.2).

    Args:
        db (Session): Database session
        room_id (UUID): Room unique identifier
        room_data (RoomUpdateRequest): Updated room data

    Returns:
        Room: Updated room object if found, None otherwise

    Example:
        ```python
        room = update_room(db, room_id, RoomUpdateRequest(
            capacity=25,
            equipment=["projector", "whiteboard", "TV", "video_conference"]
        ))
        ```

    Note:
        Only provided fields will be updated. None/null fields are ignored.
    """
    db_room = get_room_by_id(db, room_id)

    if not db_room:
        return None

    # Update only provided fields
    update_data = room_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(db_room, field, value)

    db.commit()
    db.refresh(db_room)

    return db_room


def delete_room(db: Session, room_id: UUID) -> bool:
    """
    Soft delete a room (REQ-2.3).

    Args:
        db (Session): Database session
        room_id (UUID): Room unique identifier

    Returns:
        bool: True if room was deleted, False if not found

    Example:
        ```python
        success = delete_room(db, room_id)
        ```

    Note:
        This is a soft delete - sets is_active=False instead of removing from database.
        This preserves room history for bookings and reviews.
    """
    db_room = get_room_by_id(db, room_id)

    if not db_room:
        return False

    db_room.is_active = False
    db.commit()

    return True


def toggle_room_availability(db: Session, room_id: UUID, is_available: bool) -> Optional[Room]:
    """
    Toggle room availability status (REQ-2.5).

    Args:
        db (Session): Database session
        room_id (UUID): Room unique identifier
        is_available (bool): New availability status

    Returns:
        Room: Updated room object if found, None otherwise

    Example:
        ```python
        # Mark room as unavailable (e.g., for maintenance)
        room = toggle_room_availability(db, room_id, False)

        # Mark room as available again
        room = toggle_room_availability(db, room_id, True)
        ```

    Use Cases:
        - Set to False: Room under maintenance, renovation, or temporarily closed
        - Set to True: Room is ready for booking again
    """
    db_room = get_room_by_id(db, room_id)

    if not db_room:
        return None

    db_room.is_available = is_available
    db.commit()
    db.refresh(db_room)

    return db_room


def room_name_exists(db: Session, name: str, exclude_room_id: Optional[UUID] = None) -> bool:
    """
    Check if a room name already exists.

    Args:
        db (Session): Database session
        name (str): Room name to check
        exclude_room_id (UUID): Optional room ID to exclude (for updates)

    Returns:
        bool: True if name exists, False otherwise

    Example:
        ```python
        # Check if name exists (for creation)
        if room_name_exists(db, "Conference Room A"):
            raise HTTPException(400, "Room name already exists")

        # Check if name exists excluding current room (for updates)
        if room_name_exists(db, "Conference Room A", exclude_room_id=current_room_id):
            raise HTTPException(400, "Room name already exists")
        ```
    """
    query = db.query(Room).filter(
        and_(
            Room.name == name,
            Room.is_active == True
        )
    )

    if exclude_room_id:
        query = query.filter(Room.id != exclude_room_id)

    return query.first() is not None


def get_room_count(db: Session) -> int:
    """
    Get total count of active rooms.

    Args:
        db (Session): Database session

    Returns:
        int: Number of active rooms

    Example:
        ```python
        total = get_room_count(db)
        ```
    """
    return db.query(Room).filter(Room.is_active == True).count()
