"""
Authentication Module for Bookings Service

Validates JWT tokens from Users Service and creates service account tokens.
"""

from jose import JWTError, jwt
from typing import Optional, Dict
from datetime import datetime, timedelta
from app.config import settings


def decode_access_token(token: str) -> Optional[Dict[str, any]]:
    """
    Decode and validate JWT token from Users Service.

    Args:
        token (str): JWT token

    Returns:
        dict: Decoded token payload if valid, None otherwise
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


def create_service_token() -> str:
    """
    Create a service account JWT token for inter-service communication.

    Returns:
        str: JWT token for service account

    Use Case:
        When Bookings Service needs to call Rooms Service to check availability
    """
    token_data = {
        "sub": "bookings-service",
        "username": "bookings_service",
        "role": "service_account",
        "exp": datetime.utcnow() + timedelta(minutes=30)
    }
    return jwt.encode(token_data, settings.secret_key, algorithm=settings.algorithm)
