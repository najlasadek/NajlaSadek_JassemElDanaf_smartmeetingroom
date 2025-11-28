"""Authentication Module for Reviews Service"""
from jose import JWTError, jwt
from typing import Optional, Dict
from app.config import settings

def decode_access_token(token: str) -> Optional[Dict[str, any]]:
    """Decode JWT token from Users Service"""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        return payload
    except JWTError:
        return None
