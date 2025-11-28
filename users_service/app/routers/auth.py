"""
Authentication Routes Module

This module handles user registration and login endpoints.
Public endpoints that don't require authentication.

Part II Enhancement: Auditing and Logging
Integrated authentication event logging.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import (
    UserRegisterRequest,
    UserLoginRequest,
    TokenResponse,
    UserResponse,
    ErrorResponse
)
from app.crud import create_user, authenticate_user, username_exists, email_exists
from app.auth import create_access_token
from app.audit_logger import AuditLogger, get_client_ip

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="""
    Register a new user account.

    **Public endpoint** - No authentication required.

    **Requirements:**
    - Username: 3-30 alphanumeric characters or underscore
    - Email: Valid email format
    - Password: Minimum 8 characters
    - Name: 2-100 characters

    **Default Role:**
    - If not specified, role defaults to `regular_user`
    - Only admins can create users with privileged roles (set role after creation)

    **Returns:**
    - 201: User created successfully
    - 400: Validation error or username/email already exists
    """
)
def register_user(
    user_data: UserRegisterRequest,
    db: Session = Depends(get_db)
):
    """
    Register a new user account (REQ-1.1).

    This endpoint allows anyone to register a new user account.
    Passwords are securely hashed using bcrypt before storage.

    Args:
        user_data (UserRegisterRequest): User registration data
        db (Session): Database session

    Returns:
        UserResponse: Created user information (without password)

    Raises:
        HTTPException(400): If username or email already exists
        HTTPException(422): If validation fails
    """
    # Check if username already exists
    if username_exists(db, user_data.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": {
                    "code": "USERNAME_EXISTS",
                    "message": f"Username '{user_data.username}' is already taken",
                    "details": {"username": user_data.username}
                }
            }
        )

    # Check if email already exists
    if email_exists(db, user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": {
                    "code": "EMAIL_EXISTS",
                    "message": f"Email '{user_data.email}' is already registered",
                    "details": {"email": user_data.email}
                }
            }
        )

    # Create user
    user = create_user(db, user_data)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "USER_CREATION_FAILED",
                    "message": "Failed to create user account",
                    "details": {}
                }
            }
        )

    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login user",
    description="""
    Authenticate user and obtain JWT access token.

    **Public endpoint** - No authentication required.

    **Authentication Process:**
    1. Validates username and password
    2. Checks if user account is active
    3. Generates JWT access token (expires in 30 minutes)

    **Returns:**
    - 200: Login successful with JWT token
    - 401: Invalid credentials or inactive account

    **Token Usage:**
    Use the returned `access_token` in subsequent requests:
    ```
    Authorization: Bearer <access_token>
    ```
    """
)
def login_user(
    credentials: UserLoginRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Authenticate user and return JWT token (REQ-1.2).

    This endpoint validates user credentials and returns a JWT token
    that must be included in subsequent authenticated requests.

    Part II Enhancement: Logs all authentication attempts.

    Args:
        credentials (UserLoginRequest): Username and password
        request (Request): FastAPI request object for audit logging
        db (Session): Database session

    Returns:
        TokenResponse: JWT access token and user information

    Raises:
        HTTPException(401): If credentials are invalid or account is inactive

    Security:
        - Passwords are verified using bcrypt
        - Returns generic error for both invalid username and invalid password
          (prevents username enumeration attacks)
        - JWT tokens expire after configured time (default 30 minutes)
    """
    # Authenticate user
    user = authenticate_user(db, credentials.username, credentials.password)

    if not user:
        # Part II Enhancement: Log failed login attempt
        AuditLogger.log_authentication(
            event="LOGIN",
            username=credentials.username,
            success=False,
            ip_address=get_client_ip(request),
            reason="Invalid username or password"
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "INVALID_CREDENTIALS",
                    "message": "Invalid username or password",
                    "details": {}
                }
            },
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Create JWT token
    token_data = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role.value
    }
    access_token = create_access_token(token_data)

    # Part II Enhancement: Log successful login
    AuditLogger.log_authentication(
        event="LOGIN",
        username=user.username,
        success=True,
        ip_address=get_client_ip(request),
        user_id=str(user.id)
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user)
    )
