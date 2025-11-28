"""
Database Models Module

This module defines SQLAlchemy ORM models for the Users Service.
Models represent database tables and their relationships.

Part II Enhancement: Database Indexing
Added composite indexes for optimized query performance.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Boolean, Enum as SQLEnum, Index
from sqlalchemy.dialects.postgresql import UUID
import enum
from app.database import Base


class UserRole(str, enum.Enum):
    """
    Enumeration of user roles in the system.

    Attributes:
        ADMIN: System administrator with full access
        REGULAR_USER: Standard user with basic permissions
        FACILITY_MANAGER: Manager with room management permissions
        MODERATOR: User with review moderation permissions
        AUDITOR: Read-only access for auditing purposes
        SERVICE_ACCOUNT: Non-human account for inter-service communication
    """
    ADMIN = "admin"
    REGULAR_USER = "regular_user"
    FACILITY_MANAGER = "facility_manager"
    MODERATOR = "moderator"
    AUDITOR = "auditor"
    SERVICE_ACCOUNT = "service_account"


class User(Base):
    """
    User model representing a system user.

    This model stores user account information including authentication credentials,
    personal details, and role-based access control information.

    Attributes:
        id (UUID): Unique identifier for the user (Primary Key)
        username (str): Unique username for login (max 30 chars)
        email (str): Unique email address for the user
        name (str): Full name of the user (max 100 chars)
        password_hash (str): Bcrypt hashed password
        role (UserRole): User's role for RBAC
        is_active (bool): Flag for soft delete (True = active, False = deleted)
        created_at (datetime): Timestamp of user creation
        updated_at (datetime): Timestamp of last update

    Table Name:
        users

    Indexes:
        - username (unique)
        - email (unique)
        - id (primary key)
    """

    __tablename__ = "users"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False,
        index=True,
        doc="Unique identifier for the user"
    )

    username = Column(
        String(30),
        unique=True,
        nullable=False,
        index=True,
        doc="Unique username (3-30 alphanumeric characters + underscore)"
    )

    email = Column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        doc="User's email address (must be valid format)"
    )

    name = Column(
        String(100),
        nullable=False,
        doc="User's full name (2-100 characters)"
    )

    password_hash = Column(
        String(255),
        nullable=False,
        doc="Bcrypt hashed password"
    )

    role = Column(
        SQLEnum(UserRole),
        nullable=False,
        default=UserRole.REGULAR_USER,
        doc="User's role for RBAC permissions"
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
        doc="Timestamp of user account creation"
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
        doc="Timestamp of last update to user account"
    )

    # Part II Enhancement: Database Indexing
    # Composite indexes for optimized filtered queries
    __table_args__ = (
        Index('idx_users_role_active', 'role', 'is_active'),
        # Optimizes queries like: SELECT * FROM users WHERE role = 'admin' AND is_active = true
    )

    def __repr__(self):
        """String representation of User object."""
        return f"<User(id={self.id}, username='{self.username}', role='{self.role.value}')>"

    def to_dict(self):
        """
        Convert User model to dictionary (excluding password_hash).

        Returns:
            dict: User data as dictionary without sensitive information
        """
        return {
            "id": str(self.id),
            "username": self.username,
            "email": self.email,
            "name": self.name,
            "role": self.role.value,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }
