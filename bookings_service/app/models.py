"""
Database Models Module for Bookings Service

Defines SQLAlchemy ORM models for bookings with conflict detection.

Part II Enhancement: Database Indexing
Added composite indexes for optimized conflict detection and history queries.
"""

import uuid
import enum
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Boolean, Text, CheckConstraint, Index
from sqlalchemy.dialects.postgresql import UUID, ENUM as SQLEnum
from app.database import Base


class BookingStatus(str, enum.Enum):
    """
    Booking status enumeration.

    Values:
        PENDING: Booking created but not confirmed
        CONFIRMED: Booking confirmed and active
        CANCELLED: Booking cancelled by user or admin
        COMPLETED: Booking time has passed
    """
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class Booking(Base):
    """
    Booking model representing a room reservation.

    Attributes:
        id (UUID): Unique identifier for the booking (Primary Key)
        user_id (UUID): Foreign key to Users Service
        room_id (UUID): Foreign key to Rooms Service
        start_time (datetime): Booking start time
        end_time (datetime): Booking end time
        status (BookingStatus): Current booking status
        purpose (str): Optional purpose/title of meeting
        notes (str): Optional additional notes
        is_active (bool): Soft delete flag (True = active, False = deleted)
        created_at (datetime): Timestamp of booking creation
        updated_at (datetime): Timestamp of last update

    Table Name:
        bookings

    Indexes:
        - id (primary key)
        - user_id (for user booking history)
        - room_id (for room availability checks)
        - start_time (for time-based queries)
        - end_time (for time-based queries)
        - status (for filtering by status)
        - Composite index on (room_id, start_time, end_time) for conflict detection

    Constraints:
        - start_time < end_time
        - start_time >= current timestamp (can't book in the past)
        - No overlapping bookings for same room (enforced in CRUD layer)
    """

    __tablename__ = "bookings"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False,
        index=True,
        doc="Unique identifier for the booking"
    )

    user_id = Column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
        doc="User who made the booking (Foreign Key to Users Service)"
    )

    room_id = Column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
        doc="Room being booked (Foreign Key to Rooms Service)"
    )

    start_time = Column(
        DateTime,
        nullable=False,
        index=True,
        doc="Booking start time"
    )

    end_time = Column(
        DateTime,
        nullable=False,
        index=True,
        doc="Booking end time"
    )

    status = Column(
        SQLEnum(BookingStatus),
        default=BookingStatus.CONFIRMED,
        nullable=False,
        index=True,
        doc="Current status of the booking"
    )

    purpose = Column(
        String(200),
        nullable=True,
        doc="Purpose or title of the meeting"
    )

    notes = Column(
        Text,
        nullable=True,
        doc="Additional notes about the booking"
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
        doc="Soft delete flag (True = active, False = deleted)"
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        doc="Timestamp of booking creation"
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
        doc="Timestamp of last update"
    )

    # Table constraints and Part II Enhancement: Database Indexing
    __table_args__ = (
        CheckConstraint('start_time < end_time', name='check_start_before_end'),
        # Composite indexes for optimized queries
        Index('idx_bookings_room_time', 'room_id', 'start_time', 'end_time'),
        # Optimizes conflict detection: SELECT * FROM bookings WHERE room_id = ? AND start_time < ? AND end_time > ?
        Index('idx_bookings_user_active', 'user_id', 'is_active'),
        # Optimizes user history: SELECT * FROM bookings WHERE user_id = ? AND is_active = true
        Index('idx_bookings_status_time', 'status', 'start_time'),
        # Optimizes status filtering: SELECT * FROM bookings WHERE status = 'confirmed' ORDER BY start_time
    )

    def __repr__(self):
        """String representation of Booking object."""
        return f"<Booking(id={self.id}, user_id={self.user_id}, room_id={self.room_id}, start={self.start_time}, status={self.status.value})>"

    def to_dict(self):
        """
        Convert Booking model to dictionary.

        Returns:
            dict: Booking data as dictionary
        """
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "room_id": str(self.room_id),
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "status": self.status.value,
            "purpose": self.purpose,
            "notes": self.notes,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }

    def is_past(self) -> bool:
        """
        Check if booking end time has passed.

        Returns:
            bool: True if booking is in the past, False otherwise
        """
        return self.end_time < datetime.utcnow()

    def is_upcoming(self) -> bool:
        """
        Check if booking is upcoming (start time in the future).

        Returns:
            bool: True if booking hasn't started yet, False otherwise
        """
        return self.start_time > datetime.utcnow()

    def is_active_now(self) -> bool:
        """
        Check if booking is currently active (between start and end time).

        Returns:
            bool: True if booking is active right now, False otherwise
        """
        now = datetime.utcnow()
        return self.start_time <= now <= self.end_time
