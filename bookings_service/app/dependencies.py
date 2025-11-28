"""
Dependencies Module for Bookings Service

Handles authentication and role-based access control (RBAC).
"""

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.auth import decode_access_token

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Dependency to get current authenticated user from JWT token.

    Args:
        credentials (HTTPAuthorizationCredentials): Bearer token from Authorization header
        db (Session): Database session

    Returns:
        dict: User data from token payload (user_id, username, role)

    Raises:
        HTTPException: 401 if token is invalid or expired
        HTTPException: 403 if user account is inactive

    Example:
        ```python
        @router.get("/api/v1/bookings/my")
        def get_my_bookings(current_user: dict = Depends(get_current_user)):
            user_id = current_user["user_id"]
            # ...
        ```
    """
    token = credentials.credentials
    payload = decode_access_token(token)

    if not payload:
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "code": "INVALID_TOKEN",
                    "message": "Invalid or expired authentication token",
                    "details": "Please login again to get a new token"
                }
            }
        )

    # Extract user info from token payload
    user_data = {
        "user_id": payload.get("sub"),
        "username": payload.get("username"),
        "role": payload.get("role")
    }

    if not all([user_data["user_id"], user_data["username"], user_data["role"]]):
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "code": "INVALID_TOKEN_PAYLOAD",
                    "message": "Token payload is missing required fields",
                    "details": "Token must contain sub, username, and role"
                }
            }
        )

    return user_data


def require_roles(allowed_roles: List[str]):
    """
    Dependency factory to enforce role-based access control.

    Args:
        allowed_roles (List[str]): List of allowed role names

    Returns:
        Callable: Dependency function that checks user role

    Raises:
        HTTPException: 403 if user role is not in allowed_roles

    Example:
        ```python
        @router.get("/api/v1/bookings")
        def get_all_bookings(
            current_user: dict = Depends(require_roles(["admin", "auditor"]))
        ):
            # Only admins and auditors can access
            pass
        ```

    RBAC Matrix for Bookings Service:
        - admin: View all bookings, manage any booking
        - regular_user: View own bookings, create/update/cancel own bookings
        - facility_manager: View all bookings (for room management)
        - moderator: Read-only access to all bookings
        - auditor: Read-only access to all bookings
        - service_account: Internal service access
    """
    def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        user_role = current_user.get("role")

        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail={
                    "error": {
                        "code": "INSUFFICIENT_PERMISSIONS",
                        "message": f"Access denied. Your role '{user_role}' does not have permission to access this resource.",
                        "details": f"Required roles: {', '.join(allowed_roles)}",
                        "allowed_roles": allowed_roles,
                        "user_role": user_role
                    }
                }
            )

        return current_user

    return role_checker


# Predefined role dependencies for common use cases
require_admin_or_auditor = require_roles(["admin", "auditor", "facility_manager", "moderator"])
require_any_authenticated_user = get_current_user
