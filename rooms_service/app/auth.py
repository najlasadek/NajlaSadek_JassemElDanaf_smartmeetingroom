"""
Authentication Module for Rooms Service

Validates JWT tokens from Users Service.
"""

from jose import JWTError, jwt
from typing import Optional, Dict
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
