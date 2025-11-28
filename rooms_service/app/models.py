"""
Database Models Module for Rooms Service

Defines SQLAlchemy ORM models for rooms.

Part II Enhancement: Database Indexing
Added composite indexes for optimized availability and search queries.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Boolean, Integer, Text, Index
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from app.database import Base


class Room(Base):
    """
    Room model representing a meeting room.

    Attributes:
        id (UUID): Unique identifier for the room (Primary Key)
        name (str): Room name (max 100 chars, unique)
        capacity (int): Maximum number of people
        equipment (list): List of available equipment (projector, whiteboard, etc.)
        location (str): Physical location/floor (max 200 chars)
        description (str): Optional room description
        is_available (bool): Room availability status (True = available, False = booked/maintenance)
        is_active (bool): Soft delete flag (True = active, False = deleted)
        created_at (datetime): Timestamp of room creation
        updated_at (datetime): Timestamp of last update

    Table Name:
        rooms

    Indexes:
        - id (primary key)
        - name (unique)
        - is_available
        - location
    """

    __tablename__ = "rooms"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False,
        index=True,
        doc="Unique identifier for the room"
    )

    name = Column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
        doc="Room name (must be unique)"
    )

    capacity = Column(
        Integer,
        nullable=False,
        doc="Maximum number of people the room can accommodate"
    )

    equipment = Column(
        ARRAY(String),
        nullable=True,
        default=list,
        doc="List of available equipment (e.g., ['projector', 'whiteboard', 'TV'])"
    )

    location = Column(
        String(200),
        nullable=False,
        index=True,
        doc="Physical location (e.g., 'Building A, Floor 2, Room 201')"
    )

    description = Column(
        Text,
        nullable=True,
        doc="Optional detailed description of the room"
    )

    is_available = Column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
        doc="Availability status (True = available for booking, False = unavailable)"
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
        doc="Timestamp of room creation"
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
        doc="Timestamp of last update"
    )

    # Part II Enhancement: Database Indexing
    # Composite indexes for optimized room search and availability queries
    __table_args__ = (
        Index('idx_rooms_available_active', 'is_available', 'is_active'),
        # Optimizes: SELECT * FROM rooms WHERE is_available = true AND is_active = true
        Index('idx_rooms_capacity_available', 'capacity', 'is_available'),
        # Optimizes: SELECT * FROM rooms WHERE capacity >= ? AND is_available = true
    )

    def __repr__(self):
        """String representation of Room object."""
        return f"<Room(id={self.id}, name='{self.name}', capacity={self.capacity}, available={self.is_available})>"

    def to_dict(self):
        """
        Convert Room model to dictionary.

        Returns:
            dict: Room data as dictionary
        """
        return {
            "id": str(self.id),
            "name": self.name,
            "capacity": self.capacity,
            "equipment": self.equipment or [],
            "location": self.location,
            "description": self.description,
            "is_available": self.is_available,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }
