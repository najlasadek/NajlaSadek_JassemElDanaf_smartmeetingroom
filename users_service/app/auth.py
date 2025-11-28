"""
Authentication Module

This module handles JWT token generation/validation and password hashing/verification
using industry-standard cryptographic libraries.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict
from jose import JWTError, jwt
import bcrypt
from app.config import settings


def hash_password(password: str) -> str:
    """
    Hash a plain text password using bcrypt.

    Args:
        password (str): Plain text password to hash

    Returns:
        str: Bcrypt hashed password

    Example:
        ```python
        hashed = hash_password("MySecurePassword123")
        # Returns: "$2b$12$..."
        ```

    Security:
        - Uses bcrypt algorithm with automatic salt generation
        - Resistant to rainbow table attacks
        - Computationally expensive to slow down brute force attacks
        - Truncates to 72 bytes (bcrypt limitation)
    """
    # Bcrypt has a 72 byte limit, truncate the password bytes directly
    password_bytes = password.encode('utf-8')[:72]

    # Generate salt and hash the password
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)

    # Return as string
    return hashed.decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain text password against a hashed password.

    Args:
        plain_password (str): Plain text password to verify
        hashed_password (str): Bcrypt hashed password from database

    Returns:
        bool: True if password matches, False otherwise

    Example:
        ```python
        is_valid = verify_password("MySecurePassword123", stored_hash)
        if is_valid:
            print("Password is correct!")
        ```

    Security:
        - Constant-time comparison to prevent timing attacks
        - Uses bcrypt's built-in verification
        - Truncates to 72 bytes (bcrypt limitation)
    """
    # Bcrypt has a 72 byte limit, truncate the password bytes directly
    password_bytes = plain_password.encode('utf-8')[:72]
    hashed_bytes = hashed_password.encode('utf-8')

    # Verify the password
    return bcrypt.checkpw(password_bytes, hashed_bytes)


def create_access_token(data: Dict[str, any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.

    Args:
        data (dict): Payload data to encode in the token (typically user info)
        expires_delta (timedelta, optional): Custom expiration time.
            If None, uses default from settings.

    Returns:
        str: Encoded JWT token

    Example:
        ```python
        token_data = {
            "sub": "user123",
            "username": "john_doe",
            "role": "regular_user"
        }
        token = create_access_token(token_data)
        # Returns: "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
        ```

    Token Structure:
        - Header: Algorithm (HS256) and token type (JWT)
        - Payload: User data + expiration time
        - Signature: HMAC-SHA256 signature for verification

    Security:
        - Tokens are signed with SECRET_KEY from environment
        - Tokens have expiration time to limit exposure
        - Tokens should be transmitted over HTTPS only
    """
    to_encode = data.copy()

    # Set expiration time
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)

    to_encode.update({"exp": expire})

    # Encode JWT token
    encoded_jwt = jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=settings.algorithm
    )

    return encoded_jwt


def decode_access_token(token: str) -> Optional[Dict[str, any]]:
    """
    Decode and validate a JWT access token.

    Args:
        token (str): JWT token to decode

    Returns:
        dict: Decoded token payload if valid, None if invalid/expired

    Example:
        ```python
        payload = decode_access_token(token)
        if payload:
            username = payload.get("username")
            role = payload.get("role")
        else:
            print("Invalid or expired token")
        ```

    Validation:
        - Verifies signature using SECRET_KEY
        - Checks token expiration time
        - Validates token structure

    Returns None if:
        - Token signature is invalid
        - Token has expired
        - Token structure is malformed
    """
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
        return payload
    except JWTError:
        return None


def get_token_payload(token: str) -> Optional[Dict[str, any]]:
    """
    Extract payload from token without full validation.

    Args:
        token (str): JWT token

    Returns:
        dict: Token payload (no validation), None if malformed

    Note:
        This function does NOT validate the token signature or expiration.
        Use decode_access_token() for secure validation.
        This is useful for debugging or extracting claims from tokens
        that may have expired but still need to be inspected.

    Example:
        ```python
        payload = get_token_payload(expired_token)
        # Can still read payload even if expired
        ```
    """
    try:
        # Decode without verification (for inspection only)
        payload = jwt.decode(
            token,
            options={"verify_signature": False, "verify_exp": False}
        )
        return payload
    except JWTError:
        return None


def validate_token_user(token: str, username: str) -> bool:
    """
    Validate that a token belongs to a specific user.

    Args:
        token (str): JWT token to validate
        username (str): Expected username

    Returns:
        bool: True if token is valid and belongs to the username

    Example:
        ```python
        if validate_token_user(token, "john_doe"):
            print("Token is valid for john_doe")
        ```

    Use Case:
        Prevents users from using tokens that belong to other users,
        adding an extra layer of security beyond just token validation.
    """
    payload = decode_access_token(token)
    if not payload:
        return False

    token_username = payload.get("username")
    return token_username == username
