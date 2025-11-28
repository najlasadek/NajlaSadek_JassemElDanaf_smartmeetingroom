"""Dependencies for Reviews Service - RBAC"""
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.auth import decode_access_token

security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    """Get authenticated user from JWT"""
    token = credentials.credentials
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail={"error": {"code": "INVALID_TOKEN", "message": "Invalid or expired token"}})
    return {
        "user_id": payload.get("sub"),
        "username": payload.get("username"),
        "role": payload.get("role")
    }

def require_roles(allowed_roles: List[str]):
    """RBAC enforcement - Reviews: moderator/admin can flag, users can CRUD own reviews"""
    def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        if current_user.get("role") not in allowed_roles:
            raise HTTPException(status_code=403, detail={"error": {"code": "INSUFFICIENT_PERMISSIONS", "message": f"Required roles: {allowed_roles}"}})
        return current_user
    return role_checker

require_moderator_or_admin = require_roles(["admin", "moderator"])
