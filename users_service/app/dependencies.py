"""
Dependencies Module

This module provides FastAPI dependency functions for authentication and authorization.
Dependencies are used to enforce security and RBAC across API endpoints.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.auth import decode_access_token
from app.models import User, UserRole
from uuid import UUID

# HTTP Bearer token security scheme
security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Dependency to get the current authenticated user from JWT token.

    This function extracts and validates the JWT token from the Authorization header,
    decodes it, and fetches the corresponding user from the database.

    Args:
        credentials (HTTPAuthorizationCredentials): Bearer token from request header
        db (Session): Database session

    Returns:
        User: Authenticated user object

    Raises:
        HTTPException(401): If token is invalid, expired, or user not found
        HTTPException(403): If user account is inactive (soft deleted)

    Example:
        ```python
        @app.get("/profile")
        def get_profile(current_user: User = Depends(get_current_user)):
            return {"username": current_user.username}
        ```

    Security Flow:
        1. Extract token from Authorization header (Bearer <token>)
        2. Decode and validate JWT token
        3. Extract user_id from token payload
        4. Fetch user from database
        5. Check if user is active
        6. Return user object
    """
    token = credentials.credentials

    # Decode token
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Extract user_id from payload
    user_id_str: str = payload.get("sub")
    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Convert string UUID to UUID object
    try:
        user_id = UUID(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID in token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Fetch user from database
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    return user


def require_roles(allowed_roles: List[UserRole]):
    """
    Dependency factory to require specific roles for endpoint access.

    This function creates a dependency that checks if the current user
    has one of the specified roles.

    Args:
        allowed_roles (List[UserRole]): List of roles allowed to access the endpoint

    Returns:
        function: Dependency function that validates user role

    Raises:
        HTTPException(403): If user doesn't have required role

    Example:
        ```python
        @app.delete("/users/{username}")
        def delete_user(
            username: str,
            current_user: User = Depends(require_roles([UserRole.ADMIN]))
        ):
            # Only admins can access this endpoint
            pass
        ```

    RBAC Examples:
        - Admin-only: require_roles([UserRole.ADMIN])
        - Admin or Facility Manager: require_roles([UserRole.ADMIN, UserRole.FACILITY_MANAGER])
        - Read-only roles: require_roles([UserRole.ADMIN, UserRole.AUDITOR])
    """
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        """Inner function that performs the role check."""
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {[role.value for role in allowed_roles]}",
            )
        return current_user

    return role_checker


def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    Dependency to require admin role.

    Convenience dependency that ensures the current user is an admin.

    Args:
        current_user (User): Current authenticated user

    Returns:
        User: Admin user object

    Raises:
        HTTPException(403): If user is not an admin

    Example:
        ```python
        @app.post("/users/{username}/role")
        def assign_role(
            username: str,
            role_data: RoleUpdateRequest,
            admin: User = Depends(get_current_admin)
        ):
            # Only admins can access this
            pass
        ```
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user


def get_current_admin_or_moderator(current_user: User = Depends(get_current_user)) -> User:
    """
    Dependency to require admin or moderator role.

    Useful for endpoints that can be accessed by both admins and moderators,
    such as review moderation endpoints.

    Args:
        current_user (User): Current authenticated user

    Returns:
        User: Admin or moderator user object

    Raises:
        HTTPException(403): If user is neither admin nor moderator

    Example:
        ```python
        @app.put("/reviews/{review_id}/moderate")
        def moderate_review(
            review_id: UUID,
            moderator: User = Depends(get_current_admin_or_moderator)
        ):
            # Admins and moderators can access this
            pass
        ```
    """
    if current_user.role not in [UserRole.ADMIN, UserRole.MODERATOR]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin or moderator access required",
        )
    return current_user


def get_current_facility_manager(current_user: User = Depends(get_current_user)) -> User:
    """
    Dependency to require facility manager or admin role.

    Facility managers can manage rooms but not user accounts.
    Admins have all facility manager permissions plus more.

    Args:
        current_user (User): Current authenticated user

    Returns:
        User: Facility manager or admin user object

    Raises:
        HTTPException(403): If user is neither facility manager nor admin

    Example:
        ```python
        @app.post("/rooms")
        def create_room(
            room_data: RoomCreateRequest,
            manager: User = Depends(get_current_facility_manager)
        ):
            # Facility managers and admins can create rooms
            pass
        ```
    """
    if current_user.role not in [UserRole.ADMIN, UserRole.FACILITY_MANAGER]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Facility manager or admin access required",
        )
    return current_user


def verify_user_or_admin(username: str, current_user: User = Depends(get_current_user)) -> User:
    """
    Dependency to verify user is accessing their own resource or is an admin.

    This dependency allows users to access their own resources while also
    allowing admins to access any user's resources.

    Args:
        username (str): Username being accessed
        current_user (User): Current authenticated user

    Returns:
        User: Current user object if authorized

    Raises:
        HTTPException(403): If user is not the resource owner and not an admin

    Example:
        ```python
        @app.put("/users/{username}")
        def update_user(
            username: str,
            update_data: UserUpdateRequest,
            user: User = Depends(lambda: verify_user_or_admin(username))
        ):
            # Users can update their own profile, admins can update anyone
            pass
        ```

    Use Cases:
        - User updating their own profile
        - User viewing their own booking history
        - User deleting their own account
        - Admin performing operations on any user
    """
    # Admin can access any user's resources
    if current_user.role == UserRole.ADMIN:
        return current_user

    # Regular users can only access their own resources
    if current_user.username != username:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. You can only access your own resources.",
        )

    return current_user


class RBACPermissions:
    """
    Static class defining RBAC permission matrices for the system.

    This class provides clear documentation and validation of which roles
    can perform which actions across all services.

    Usage:
        ```python
        if RBACPermissions.can_delete_user(current_user.role):
            # Perform delete operation
            pass
        ```
    """

    # Admin permissions
    ADMIN_ROLES = [UserRole.ADMIN]

    # Facility management permissions
    FACILITY_MANAGEMENT_ROLES = [UserRole.ADMIN, UserRole.FACILITY_MANAGER]

    # Moderation permissions
    MODERATION_ROLES = [UserRole.ADMIN, UserRole.MODERATOR]

    # Read-only roles (including auditors)
    READONLY_ROLES = [UserRole.AUDITOR]

    @staticmethod
    def can_manage_users(role: UserRole) -> bool:
        """Check if role can create/update/delete users."""
        return role in [UserRole.ADMIN]

    @staticmethod
    def can_manage_rooms(role: UserRole) -> bool:
        """Check if role can create/update/delete rooms."""
        return role in [UserRole.ADMIN, UserRole.FACILITY_MANAGER]

    @staticmethod
    def can_moderate_reviews(role: UserRole) -> bool:
        """Check if role can moderate reviews."""
        return role in [UserRole.ADMIN, UserRole.MODERATOR]

    @staticmethod
    def can_view_all_bookings(role: UserRole) -> bool:
        """Check if role can view all users' bookings."""
        return role in [UserRole.ADMIN, UserRole.FACILITY_MANAGER, UserRole.AUDITOR]

    @staticmethod
    def can_force_cancel_booking(role: UserRole) -> bool:
        """Check if role can cancel any user's booking."""
        return role in [UserRole.ADMIN]

    @staticmethod
    def is_read_only(role: UserRole) -> bool:
        """Check if role is read-only (no write operations)."""
        return role == UserRole.AUDITOR
