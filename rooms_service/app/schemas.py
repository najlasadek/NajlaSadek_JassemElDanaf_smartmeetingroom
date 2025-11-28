"""
Pydantic Schemas Module for Rooms Service

Defines request/response validation models.
"""

from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional, List
from datetime import datetime
from uuid import UUID


# ==================== Request Schemas ====================

class RoomCreateRequest(BaseModel):
    """
    Schema for creating a new room (REQ-2.1).

    Attributes:
        name (str): Room name (unique, 3-100 chars)
        capacity (int): Maximum people (1-1000)
        equipment (List[str]): List of equipment
        location (str): Physical location (5-200 chars)
        description (str): Optional description

    Example:
        ```json
        {
            "name": "Conference Room A",
            "capacity": 20,
            "equipment": ["projector", "whiteboard", "TV", "video_conference"],
            "location": "Building A, Floor 2, Room 201",
            "description": "Large conference room with modern AV equipment"
        }
        ```
    """
    name: str = Field(..., min_length=3, max_length=100, description="Room name (unique)")
    capacity: int = Field(..., ge=1, le=1000, description="Maximum capacity (1-1000 people)")
    equipment: Optional[List[str]] = Field(default=[], description="List of available equipment")
    location: str = Field(..., min_length=5, max_length=200, description="Physical location")
    description: Optional[str] = Field(None, max_length=1000, description="Room description")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate name is not just whitespace."""
        if not v.strip():
            raise ValueError("Room name cannot be empty or only whitespace")
        return v.strip()

    @field_validator("location")
    @classmethod
    def validate_location(cls, v: str) -> str:
        """Validate location is not just whitespace."""
        if not v.strip():
            raise ValueError("Location cannot be empty or only whitespace")
        return v.strip()

    @field_validator("equipment")
    @classmethod
    def validate_equipment(cls, v: Optional[List[str]]) -> List[str]:
        """Validate and normalize equipment list."""
        if v is None:
            return []
        # Remove empty strings and duplicates
        cleaned = [item.strip().lower() for item in v if item.strip()]
        return list(set(cleaned))  # Remove duplicates


class RoomUpdateRequest(BaseModel):
    """
    Schema for updating room details (REQ-2.2).

    All fields are optional. Only provided fields will be updated.

    Attributes:
        name (str): New room name
        capacity (int): New capacity
        equipment (List[str]): New equipment list
        location (str): New location
        description (str): New description
        is_available (bool): Availability status

    Example:
        ```json
        {
            "capacity": 25,
            "equipment": ["projector", "whiteboard", "TV", "video_conference", "screen"],
            "is_available": true
        }
        ```
    """
    name: Optional[str] = Field(None, min_length=3, max_length=100)
    capacity: Optional[int] = Field(None, ge=1, le=1000)
    equipment: Optional[List[str]] = None
    location: Optional[str] = Field(None, min_length=5, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    is_available: Optional[bool] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        """Validate name if provided."""
        if v is not None and not v.strip():
            raise ValueError("Room name cannot be empty or only whitespace")
        return v.strip() if v else v

    @field_validator("location")
    @classmethod
    def validate_location(cls, v: Optional[str]) -> Optional[str]:
        """Validate location if provided."""
        if v is not None and not v.strip():
            raise ValueError("Location cannot be empty or only whitespace")
        return v.strip() if v else v

    @field_validator("equipment")
    @classmethod
    def validate_equipment(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        """Validate equipment if provided."""
        if v is None:
            return None
        cleaned = [item.strip().lower() for item in v if item.strip()]
        return list(set(cleaned))


class RoomSearchRequest(BaseModel):
    """
    Schema for searching available rooms (REQ-2.4).

    Attributes:
        capacity (int): Minimum required capacity
        equipment (List[str]): Required equipment
        location (str): Location filter (partial match)

    Example:
        ```json
        {
            "capacity": 15,
            "equipment": ["projector", "whiteboard"],
            "location": "Building A"
        }
        ```
    """
    capacity: Optional[int] = Field(None, ge=1, description="Minimum required capacity")
    equipment: Optional[List[str]] = Field(None, description="Required equipment")
    location: Optional[str] = Field(None, description="Location filter (partial match)")

    @field_validator("equipment")
    @classmethod
    def validate_equipment(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        """Normalize equipment search."""
        if v is None:
            return None
        return [item.strip().lower() for item in v if item.strip()]


# ==================== Response Schemas ====================

class RoomResponse(BaseModel):
    """
    Schema for room data in responses.

    Attributes:
        id (UUID): Room unique identifier
        name (str): Room name
        capacity (int): Maximum capacity
        equipment (List[str]): Available equipment
        location (str): Physical location
        description (str): Room description
        is_available (bool): Availability status
        is_active (bool): Active status
        created_at (datetime): Creation timestamp
        updated_at (datetime): Last update timestamp

    Example:
        ```json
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
        ```
    """
    id: UUID
    name: str
    capacity: int
    equipment: List[str]
    location: str
    description: Optional[str]
    is_available: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RoomListResponse(BaseModel):
    """
    Schema for list of rooms response.

    Attributes:
        rooms (List[RoomResponse]): List of rooms
        total (int): Total number of rooms

    Example:
        ```json
        {
            "rooms": [...],
            "total": 5
        }
        ```
    """
    rooms: List[RoomResponse]
    total: int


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
