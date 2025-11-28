"""
Pydantic Schemas Module for Bookings Service

Defines request/response validation models for booking operations.
"""

from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional, List
from datetime import datetime
from uuid import UUID
from app.models import BookingStatus


# ==================== Request Schemas ====================

class BookingCreateRequest(BaseModel):
    """
    Schema for creating a new booking (REQ-3.2).

    Attributes:
        room_id (UUID): Room to book
        start_time (datetime): Booking start time
        end_time (datetime): Booking end time
        purpose (str): Optional purpose/title
        notes (str): Optional notes

    Example:
        ```json
        {
            "room_id": "123e4567-e89b-12d3-a456-426614174000",
            "start_time": "2025-01-20T14:00:00",
            "end_time": "2025-01-20T16:00:00",
            "purpose": "Team Meeting",
            "notes": "Quarterly planning session"
        }
        ```
    """
    room_id: UUID = Field(..., description="Room unique identifier")
    start_time: datetime = Field(..., description="Booking start time (ISO 8601)")
    end_time: datetime = Field(..., description="Booking end time (ISO 8601)")
    purpose: Optional[str] = Field(None, max_length=200, description="Meeting purpose/title")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")

    @field_validator("start_time")
    @classmethod
    def validate_start_time(cls, v: datetime) -> datetime:
        """Validate start time is not in the past."""
        if v < datetime.utcnow():
            raise ValueError("Start time cannot be in the past")
        return v

    @field_validator("end_time")
    @classmethod
    def validate_end_time(cls, v: datetime, info) -> datetime:
        """Validate end time is after start time."""
        if 'start_time' in info.data and v <= info.data['start_time']:
            raise ValueError("End time must be after start time")
        return v

    @field_validator("purpose")
    @classmethod
    def validate_purpose(cls, v: Optional[str]) -> Optional[str]:
        """Validate purpose is not just whitespace."""
        if v is not None and not v.strip():
            raise ValueError("Purpose cannot be empty or only whitespace")
        return v.strip() if v else v


class BookingUpdateRequest(BaseModel):
    """
    Schema for updating a booking (REQ-3.3).

    All fields are optional. Only provided fields will be updated.

    Attributes:
        room_id (UUID): New room
        start_time (datetime): New start time
        end_time (datetime): New end time
        purpose (str): New purpose
        notes (str): New notes
        status (BookingStatus): New status

    Example:
        ```json
        {
            "start_time": "2025-01-20T15:00:00",
            "end_time": "2025-01-20T17:00:00",
            "purpose": "Extended Team Meeting"
        }
        ```
    """
    room_id: Optional[UUID] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    purpose: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = Field(None, max_length=1000)
    status: Optional[BookingStatus] = None

    @field_validator("start_time")
    @classmethod
    def validate_start_time(cls, v: Optional[datetime]) -> Optional[datetime]:
        """Validate start time if provided."""
        if v is not None and v < datetime.utcnow():
            raise ValueError("Start time cannot be in the past")
        return v

    @field_validator("purpose")
    @classmethod
    def validate_purpose(cls, v: Optional[str]) -> Optional[str]:
        """Validate purpose if provided."""
        if v is not None and not v.strip():
            raise ValueError("Purpose cannot be empty or only whitespace")
        return v.strip() if v else v


class AvailabilityCheckRequest(BaseModel):
    """
    Schema for checking room availability (REQ-3.5).

    Attributes:
        room_id (UUID): Room to check
        start_time (datetime): Desired start time
        end_time (datetime): Desired end time

    Example:
        ```json
        {
            "room_id": "123e4567-e89b-12d3-a456-426614174000",
            "start_time": "2025-01-20T14:00:00",
            "end_time": "2025-01-20T16:00:00"
        }
        ```
    """
    room_id: UUID = Field(..., description="Room unique identifier")
    start_time: datetime = Field(..., description="Desired start time")
    end_time: datetime = Field(..., description="Desired end time")

    @field_validator("end_time")
    @classmethod
    def validate_end_time(cls, v: datetime, info) -> datetime:
        """Validate end time is after start time."""
        if 'start_time' in info.data and v <= info.data['start_time']:
            raise ValueError("End time must be after start time")
        return v


# ==================== Response Schemas ====================

class BookingResponse(BaseModel):
    """
    Schema for booking data in responses.

    Attributes:
        id (UUID): Booking unique identifier
        user_id (UUID): User who made the booking
        room_id (UUID): Room being booked
        start_time (datetime): Booking start time
        end_time (datetime): Booking end time
        status (BookingStatus): Current status
        purpose (str): Meeting purpose
        notes (str): Additional notes
        is_active (bool): Active status
        created_at (datetime): Creation timestamp
        updated_at (datetime): Last update timestamp

    Example:
        ```json
        {
            "id": "987e6543-e21b-12d3-a456-426614174000",
            "user_id": "456e7890-e89b-12d3-a456-426614174000",
            "room_id": "123e4567-e89b-12d3-a456-426614174000",
            "start_time": "2025-01-20T14:00:00",
            "end_time": "2025-01-20T16:00:00",
            "status": "confirmed",
            "purpose": "Team Meeting",
            "notes": "Quarterly planning",
            "is_active": true,
            "created_at": "2025-01-15T10:00:00",
            "updated_at": "2025-01-15T10:00:00"
        }
        ```
    """
    id: UUID
    user_id: UUID
    room_id: UUID
    start_time: datetime
    end_time: datetime
    status: BookingStatus
    purpose: Optional[str]
    notes: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BookingListResponse(BaseModel):
    """
    Schema for list of bookings response.

    Attributes:
        bookings (List[BookingResponse]): List of bookings
        total (int): Total number of bookings

    Example:
        ```json
        {
            "bookings": [...],
            "total": 5
        }
        ```
    """
    bookings: List[BookingResponse]
    total: int


class AvailabilityResponse(BaseModel):
    """
    Schema for availability check response (REQ-3.5).

    Attributes:
        room_id (UUID): Room checked
        start_time (datetime): Requested start time
        end_time (datetime): Requested end time
        is_available (bool): Whether room is available
        conflicting_bookings (List[BookingResponse]): List of conflicting bookings if any

    Example:
        ```json
        {
            "room_id": "123e4567-e89b-12d3-a456-426614174000",
            "start_time": "2025-01-20T14:00:00",
            "end_time": "2025-01-20T16:00:00",
            "is_available": false,
            "conflicting_bookings": [...]
        }
        ```
    """
    room_id: UUID
    start_time: datetime
    end_time: datetime
    is_available: bool
    conflicting_bookings: List[BookingResponse] = []


class MessageResponse(BaseModel):
    """
    Schema for simple success message responses.

    Attributes:
        message (str): Success message
    """
    message: str


class ErrorResponse(BaseModel):
    """
    Schema for error responses.

    Attributes:
        error (dict): Error details
    """
    error: dict
