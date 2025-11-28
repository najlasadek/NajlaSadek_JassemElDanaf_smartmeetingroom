"""
Pydantic Schemas Module

This module defines Pydantic models for request/response validation and serialization.
Schemas ensure type safety and data validation for API endpoints.
"""

from pydantic import BaseModel, EmailStr, Field, field_validator, ConfigDict
from typing import Optional, List
from datetime import datetime
from uuid import UUID
import re
from app.models import UserRole


# ==================== Request Schemas ====================

class UserRegisterRequest(BaseModel):
    """
    Schema for user registration request.

    Attributes:
        username (str): Desired username (3-30 alphanumeric + underscore)
        email (EmailStr): Valid email address
        password (str): Password (min 8 characters)
        name (str): Full name (2-100 characters)
        role (UserRole): User role (optional, defaults to regular_user)

    Example:
        ```json
        {
            "username": "john_doe",
            "email": "john@example.com",
            "password": "SecurePass123",
            "name": "John Doe",
            "role": "regular_user"
        }
        ```
    """
    username: str = Field(
        ...,
        min_length=3,
        max_length=30,
        description="Username (3-30 alphanumeric characters or underscore)"
    )
    email: EmailStr = Field(..., description="Valid email address")
    password: str = Field(..., min_length=8, description="Password (minimum 8 characters)")
    name: str = Field(..., min_length=2, max_length=100, description="Full name")
    role: Optional[UserRole] = Field(
        default=UserRole.REGULAR_USER,
        description="User role (defaults to regular_user)"
    )

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        """Validate username contains only alphanumeric characters and underscore."""
        if not re.match(r"^[a-zA-Z0-9_]+$", v):
            raise ValueError("Username must contain only alphanumeric characters and underscore")
        return v.lower()

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate name is not just whitespace."""
        if not v.strip():
            raise ValueError("Name cannot be empty or only whitespace")
        return v.strip()


class UserLoginRequest(BaseModel):
    """
    Schema for user login request.

    Attributes:
        username (str): Username for authentication
        password (str): Password for authentication

    Example:
        ```json
        {
            "username": "john_doe",
            "password": "SecurePass123"
        }
        ```
    """
    username: str = Field(..., description="Username")
    password: str = Field(..., description="Password")


class UserUpdateRequest(BaseModel):
    """
    Schema for updating user profile.

    All fields are optional. Only provided fields will be updated.

    Attributes:
        email (EmailStr): New email address
        name (str): New full name
        password (str): New password (min 8 characters)

    Example:
        ```json
        {
            "email": "newemail@example.com",
            "name": "John Updated Doe"
        }
        ```
    """
    email: Optional[EmailStr] = Field(None, description="New email address")
    name: Optional[str] = Field(None, min_length=2, max_length=100, description="New full name")
    password: Optional[str] = Field(None, min_length=8, description="New password")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        """Validate name is not just whitespace if provided."""
        if v is not None and not v.strip():
            raise ValueError("Name cannot be empty or only whitespace")
        return v.strip() if v else v


class RoleUpdateRequest(BaseModel):
    """
    Schema for admin to update user role.

    Attributes:
        role (UserRole): New role to assign

    Example:
        ```json
        {
            "role": "facility_manager"
        }
        ```
    """
    role: UserRole = Field(..., description="New role to assign to user")


class PasswordResetRequest(BaseModel):
    """
    Schema for admin to reset user password.

    Attributes:
        new_password (str): New password (min 8 characters)

    Example:
        ```json
        {
            "new_password": "NewSecurePass456"
        }
        ```
    """
    new_password: str = Field(..., min_length=8, description="New password to set")


# ==================== Response Schemas ====================

class UserResponse(BaseModel):
    """
    Schema for user data in responses.

    This schema excludes sensitive information like password_hash.

    Attributes:
        id (UUID): User unique identifier
        username (str): Username
        email (str): Email address
        name (str): Full name
        role (UserRole): User role
        is_active (bool): Account active status
        created_at (datetime): Account creation timestamp
        updated_at (datetime): Last update timestamp

    Example:
        ```json
        {
            "id": "123e4567-e89b-12d3-a456-426614174000",
            "username": "john_doe",
            "email": "john@example.com",
            "name": "John Doe",
            "role": "regular_user",
            "is_active": true,
            "created_at": "2025-01-15T10:30:00",
            "updated_at": "2025-01-15T10:30:00"
        }
        ```
    """
    id: UUID
    username: str
    email: str
    name: str
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    """
    Schema for JWT token response after successful login.

    Attributes:
        access_token (str): JWT access token
        token_type (str): Token type (always "bearer")
        user (UserResponse): User information

    Example:
        ```json
        {
            "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            "token_type": "bearer",
            "user": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "username": "john_doe",
                "email": "john@example.com",
                "name": "John Doe",
                "role": "regular_user",
                "is_active": true,
                "created_at": "2025-01-15T10:30:00",
                "updated_at": "2025-01-15T10:30:00"
            }
        }
        ```
    """
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class UserListResponse(BaseModel):
    """
    Schema for list of users response.

    Attributes:
        users (List[UserResponse]): List of users
        total (int): Total number of users

    Example:
        ```json
        {
            "users": [...],
            "total": 10
        }
        ```
    """
    users: List[UserResponse]
    total: int


class ErrorResponse(BaseModel):
    """
    Schema for error responses.

    Attributes:
        error (dict): Error details containing code, message, and optional details

    Example:
        ```json
        {
            "error": {
                "code": "USER_NOT_FOUND",
                "message": "User with username 'john_doe' not found",
                "details": {"username": "john_doe"}
            }
        }
        ```
    """
    error: dict = Field(
        ...,
        description="Error information",
        examples=[{
            "code": "USER_NOT_FOUND",
            "message": "User not found",
            "details": {}
        }]
    )


class MessageResponse(BaseModel):
    """
    Schema for simple success message responses.

    Attributes:
        message (str): Success message

    Example:
        ```json
        {
            "message": "User deleted successfully"
        }
        ```
    """
    message: str


# ==================== Booking History Schema (for inter-service) ====================

class BookingHistoryItem(BaseModel):
    """
    Schema for individual booking item in user's booking history.

    This schema is used when fetching booking history from Bookings Service.

    Attributes:
        booking_id (UUID): Unique booking identifier
        room_name (str): Name of the booked room
        start_time (datetime): Booking start time
        end_time (datetime): Booking end time
        status (str): Booking status (e.g., confirmed, cancelled)

    Example:
        ```json
        {
            "booking_id": "123e4567-e89b-12d3-a456-426614174001",
            "room_name": "Conference Room A",
            "start_time": "2025-11-15T09:00:00",
            "end_time": "2025-11-15T10:00:00",
            "status": "confirmed"
        }
        ```
    """
    booking_id: UUID
    room_name: str
    start_time: datetime
    end_time: datetime
    status: str


class BookingHistoryResponse(BaseModel):
    """
    Schema for user's booking history response.

    Attributes:
        user_id (UUID): User identifier
        username (str): Username
        bookings (List[BookingHistoryItem]): List of bookings
        total (int): Total number of bookings

    Example:
        ```json
        {
            "user_id": "123e4567-e89b-12d3-a456-426614174000",
            "username": "john_doe",
            "bookings": [...],
            "total": 5
        }
        ```
    """
    user_id: UUID
    username: str
    bookings: List[BookingHistoryItem]
    total: int
