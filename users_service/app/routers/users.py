"""
User Management Routes Module

This module handles user profile management and admin operations.
Protected endpoints that require authentication and authorization.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.schemas import (
    UserResponse,
    UserUpdateRequest,
    RoleUpdateRequest,
    PasswordResetRequest,
    UserListResponse,
    MessageResponse,
    BookingHistoryResponse,
    ErrorResponse
)
from app.crud import (
    get_user_by_username,
    get_all_users,
    count_users,
    update_user,
    update_user_role,
    reset_user_password,
    delete_user,
    email_exists
)
from app.models import User
from app.dependencies import get_current_user, get_current_admin
import httpx

router = APIRouter(prefix="/api/v1/users", tags=["User Management"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
    description="""
    Retrieve the profile of the currently authenticated user.

    **Authentication Required** - Bearer token in Authorization header.

    **Returns:**
    - 200: Current user's profile information
    - 401: Invalid or missing token
    - 403: Inactive user account
    """
)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """
    Get current authenticated user's profile (REQ-1.3 - Read).

    Args:
        current_user (User): Current authenticated user from JWT token

    Returns:
        UserResponse: User profile information
    """
    return UserResponse.model_validate(current_user)


@router.put(
    "/me",
    response_model=UserResponse,
    summary="Update current user profile",
    description="""
    Update the profile of the currently authenticated user.

    **Authentication Required** - Bearer token in Authorization header.

    **Updatable Fields:**
    - email: New email address
    - name: New full name
    - password: New password (minimum 8 characters)

    **Rules:**
    - Only provided fields will be updated
    - Email must be unique (not already in use by another user)
    - Cannot change username
    - Cannot change role (admin-only operation)

    **Returns:**
    - 200: Profile updated successfully
    - 400: Email already in use
    - 401: Invalid or missing token
    """
)
def update_current_user_profile(
    update_data: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update current user's profile information (REQ-1.3 - Update).

    Users can update their own email, name, and password.
    Cannot change username or role through this endpoint.

    Args:
        update_data (UserUpdateRequest): Fields to update
        current_user (User): Current authenticated user
        db (Session): Database session

    Returns:
        UserResponse: Updated user profile

    Raises:
        HTTPException(400): If new email already exists
    """
    # Check if new email is already in use by another user
    if update_data.email is not None:
        existing_user = db.query(User).filter(
            User.email == update_data.email.lower(),
            User.id != current_user.id
        ).first()

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": {
                        "code": "EMAIL_EXISTS",
                        "message": f"Email '{update_data.email}' is already in use",
                        "details": {"email": update_data.email}
                    }
                }
            )

    # Update user
    updated_user = update_user(db, current_user, update_data)
    return UserResponse.model_validate(updated_user)


@router.delete(
    "/me",
    response_model=MessageResponse,
    summary="Delete current user account",
    description="""
    Delete the currently authenticated user's account (soft delete).

    **Authentication Required** - Bearer token in Authorization header.

    **Warning:** This action will:
    - Deactivate your account (soft delete)
    - Prevent future logins
    - Preserve account data for audit purposes

    **Returns:**
    - 200: Account deleted successfully
    - 401: Invalid or missing token
    """
)
def delete_current_user_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete current user's account (REQ-1.4 - soft delete).

    Performs a soft delete by setting is_active=False.
    User data is preserved for audit purposes.

    Args:
        current_user (User): Current authenticated user
        db (Session): Database session

    Returns:
        MessageResponse: Confirmation message
    """
    delete_user(db, current_user, soft_delete=True)
    return MessageResponse(message="User account deleted successfully")


@router.get(
    "/me/bookings",
    response_model=BookingHistoryResponse,
    summary="Get current user's booking history",
    description="""
    Retrieve booking history for the currently authenticated user.

    **Authentication Required** - Bearer token in Authorization header.

    **Note:** This endpoint calls the Bookings Service to fetch booking data.
    If the Bookings Service is not available, returns empty history.

    **Returns:**
    - 200: User's booking history
    - 401: Invalid or missing token
    """
)
async def get_current_user_bookings(
    current_user: User = Depends(get_current_user)
):
    """
    View current user's booking history (REQ-1.7).

    This endpoint makes an inter-service call to the Bookings Service
    to fetch the user's booking history.

    Args:
        current_user (User): Current authenticated user

    Returns:
        BookingHistoryResponse: User's booking history

    Note:
        Implementation deferred until Bookings Service (REQ-3) is complete.
        Currently returns empty booking list as placeholder.
    """
    # TODO: Implement inter-service call to Bookings Service
    # For now, return empty booking history (will be implemented after REQ-3)
    return BookingHistoryResponse(
        user_id=current_user.id,
        username=current_user.username,
        bookings=[],
        total=0
    )


@router.get(
    "",
    response_model=UserListResponse,
    summary="Get all users (Admin only)",
    description="""
    Retrieve a list of all users in the system.

    **Authentication Required** - Admin role only.

    **Pagination:**
    - Use `skip` and `limit` query parameters for pagination
    - Default limit: 100 users

    **Returns:**
    - 200: List of users
    - 401: Invalid or missing token
    - 403: Non-admin user (insufficient permissions)
    """
)
def get_all_users_list(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Retrieve all users with pagination (REQ-1.5 - Admin only).

    Only administrators can access this endpoint to view all users.

    Args:
        skip (int): Number of records to skip (for pagination)
        limit (int): Maximum number of records to return
        admin (User): Current authenticated admin user
        db (Session): Database session

    Returns:
        UserListResponse: List of users with total count
    """
    users = get_all_users(db, skip=skip, limit=limit)
    total = count_users(db)

    return UserListResponse(
        users=[UserResponse.model_validate(user) for user in users],
        total=total
    )


@router.get(
    "/{username}",
    response_model=UserResponse,
    summary="Get user by username (Admin only)",
    description="""
    Retrieve a specific user's profile by username.

    **Authentication Required** - Admin role only.

    **Returns:**
    - 200: User profile information
    - 401: Invalid or missing token
    - 403: Non-admin user (insufficient permissions)
    - 404: User not found
    """
)
def get_user_by_username_endpoint(
    username: str,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Get specific user by username (REQ-1.6 - Admin only).

    Administrators can view any user's profile by username.

    Args:
        username (str): Username to search for
        admin (User): Current authenticated admin user
        db (Session): Database session

    Returns:
        UserResponse: User profile information

    Raises:
        HTTPException(404): If user not found
    """
    user = get_user_by_username(db, username)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User with username '{username}' not found",
                    "details": {"username": username}
                }
            }
        )

    return UserResponse.model_validate(user)


@router.put(
    "/{username}",
    response_model=UserResponse,
    summary="Update user by username (Admin only)",
    description="""
    Update a specific user's profile by username.

    **Authentication Required** - Admin role only.

    **Updatable Fields:**
    - email: New email address
    - name: New full name
    - password: New password

    **Note:** Use the dedicated role and password reset endpoints for those operations.

    **Returns:**
    - 200: User updated successfully
    - 400: Email already in use
    - 401: Invalid or missing token
    - 403: Non-admin user (insufficient permissions)
    - 404: User not found
    """
)
def update_user_by_username(
    username: str,
    update_data: UserUpdateRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Update specific user's profile (REQ-1.3 - Admin operation).

    Administrators can update any user's profile.

    Args:
        username (str): Username of user to update
        update_data (UserUpdateRequest): Fields to update
        admin (User): Current authenticated admin user
        db (Session): Database session

    Returns:
        UserResponse: Updated user profile

    Raises:
        HTTPException(404): If user not found
        HTTPException(400): If new email already exists
    """
    user = get_user_by_username(db, username)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User with username '{username}' not found",
                    "details": {"username": username}
                }
            }
        )

    # Check if new email is already in use by another user
    if update_data.email is not None:
        existing_user = db.query(User).filter(
            User.email == update_data.email.lower(),
            User.id != user.id
        ).first()

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": {
                        "code": "EMAIL_EXISTS",
                        "message": f"Email '{update_data.email}' is already in use",
                        "details": {"email": update_data.email}
                    }
                }
            )

    updated_user = update_user(db, user, update_data)
    return UserResponse.model_validate(updated_user)


@router.delete(
    "/{username}",
    response_model=MessageResponse,
    summary="Delete user by username (Admin only)",
    description="""
    Delete a specific user's account by username (soft delete).

    **Authentication Required** - Admin role only.

    **Warning:** This action will:
    - Deactivate the user's account
    - Prevent user from logging in
    - Preserve account data for audit purposes

    **Returns:**
    - 200: User deleted successfully
    - 401: Invalid or missing token
    - 403: Non-admin user (insufficient permissions)
    - 404: User not found
    """
)
def delete_user_by_username(
    username: str,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Delete specific user's account (REQ-1.4 - Admin operation).

    Administrators can delete any user account (soft delete).

    Args:
        username (str): Username of user to delete
        admin (User): Current authenticated admin user
        db (Session): Database session

    Returns:
        MessageResponse: Confirmation message

    Raises:
        HTTPException(404): If user not found
    """
    user = get_user_by_username(db, username)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User with username '{username}' not found",
                    "details": {"username": username}
                }
            }
        )

    delete_user(db, user, soft_delete=True)
    return MessageResponse(message=f"User '{username}' deleted successfully")


@router.get(
    "/{username}/bookings",
    response_model=BookingHistoryResponse,
    summary="Get user's booking history (Admin only)",
    description="""
    Retrieve booking history for a specific user.

    **Authentication Required** - Admin role only.

    **Note:** This endpoint calls the Bookings Service to fetch booking data.

    **Returns:**
    - 200: User's booking history
    - 401: Invalid or missing token
    - 403: Non-admin user (insufficient permissions)
    - 404: User not found
    """
)
async def get_user_bookings_by_username(
    username: str,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    View any user's booking history (REQ-1.7 - Admin only).

    Administrators can view booking history for any user.

    Args:
        username (str): Username to fetch bookings for
        admin (User): Current authenticated admin user
        db (Session): Database session

    Returns:
        BookingHistoryResponse: User's booking history

    Raises:
        HTTPException(404): If user not found

    Note:
        Implementation deferred until Bookings Service (REQ-3) is complete.
    """
    user = get_user_by_username(db, username)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User with username '{username}' not found",
                    "details": {"username": username}
                }
            }
        )

    # TODO: Implement inter-service call to Bookings Service
    # For now, return empty booking history (will be implemented after REQ-3)
    return BookingHistoryResponse(
        user_id=user.id,
        username=user.username,
        bookings=[],
        total=0
    )


@router.post(
    "/{username}/role",
    response_model=UserResponse,
    summary="Assign/change user role (Admin only)",
    description="""
    Assign or change a user's role.

    **Authentication Required** - Admin role only.

    **Available Roles:**
    - `admin`: System administrator with full access
    - `regular_user`: Standard user
    - `facility_manager`: Room management permissions
    - `moderator`: Review moderation permissions
    - `auditor`: Read-only access
    - `service_account`: Non-human account for inter-service calls

    **Returns:**
    - 200: Role assigned successfully
    - 401: Invalid or missing token
    - 403: Non-admin user (insufficient permissions)
    - 404: User not found
    """
)
def assign_user_role(
    username: str,
    role_data: RoleUpdateRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Assign or change user's role (Admin operation per PDF page 2).

    Only administrators can change user roles.

    Args:
        username (str): Username of user to update
        role_data (RoleUpdateRequest): New role to assign
        admin (User): Current authenticated admin user
        db (Session): Database session

    Returns:
        UserResponse: Updated user with new role

    Raises:
        HTTPException(404): If user not found
    """
    user = get_user_by_username(db, username)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User with username '{username}' not found",
                    "details": {"username": username}
                }
            }
        )

    updated_user = update_user_role(db, user, role_data.role)
    return UserResponse.model_validate(updated_user)


@router.post(
    "/{username}/reset-password",
    response_model=MessageResponse,
    summary="Reset user password (Admin only)",
    description="""
    Reset a user's password to a new value.

    **Authentication Required** - Admin role only.

    **Security Note:**
    - User should be notified to change password after admin reset
    - New password must meet minimum requirements (8 characters)

    **Returns:**
    - 200: Password reset successfully
    - 401: Invalid or missing token
    - 403: Non-admin user (insufficient permissions)
    - 404: User not found
    """
)
def reset_user_password_endpoint(
    username: str,
    password_data: PasswordResetRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Reset user's password (Admin operation per PDF page 2).

    Only administrators can reset user passwords.

    Args:
        username (str): Username of user to reset password
        password_data (PasswordResetRequest): New password
        admin (User): Current authenticated admin user
        db (Session): Database session

    Returns:
        MessageResponse: Confirmation message

    Raises:
        HTTPException(404): If user not found

    Security:
        - Password is hashed before storage
        - User should be notified to change password after reset
    """
    user = get_user_by_username(db, username)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User with username '{username}' not found",
                    "details": {"username": username}
                }
            }
        )

    reset_user_password(db, user, password_data.new_password)
    return MessageResponse(message=f"Password reset successfully for user '{username}'")


@router.post(
    "/{username}/assign-role",
    response_model=MessageResponse,
    summary="Assign role to user (Admin only)",
    description="""
    Assign a role to a user.

    **Authentication Required** - Admin role only.

    **Available Roles:**
    - admin: Full system access
    - user: Regular user permissions
    - facility_manager: Can manage rooms
    - moderator: Can moderate reviews
    - auditor: Read-only access to all data
    - service_account: For inter-service communication

    **Returns:**
    - 200: Role assigned successfully
    - 401: Invalid or missing token
    - 403: Non-admin user (insufficient permissions)
    - 404: User not found
    - 400: Invalid role
    """
)
def assign_role_endpoint(
    username: str,
    role_data: RoleUpdateRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Assign a role to a user (Admin operation).

    Only administrators can assign roles to users.

    Args:
        username (str): Username of user to assign role to
        role_data (RoleUpdateRequest): New role for the user
        admin (User): Current authenticated admin user
        db (Session): Database session

    Returns:
        MessageResponse: Confirmation message

    Raises:
        HTTPException(404): If user not found
        HTTPException(400): If invalid role provided

    Security:
        - Only admins can assign roles
        - Role must be a valid UserRole enum value
    """
    user = get_user_by_username(db, username)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": f"User with username '{username}' not found",
                    "details": {"username": username}
                }
            }
        )

    try:
        update_user_role(db, user, role_data.role)
        return MessageResponse(message=f"Role '{role_data.role}' assigned successfully to user '{username}'")
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": {
                    "code": "INVALID_ROLE",
                    "message": str(e),
                    "details": {"role": role_data.role}
                }
            }
        )
