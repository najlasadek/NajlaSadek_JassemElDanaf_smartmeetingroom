"""Pydantic Schemas for Reviews Service"""
from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional, List
from datetime import datetime
from uuid import UUID

class ReviewCreateRequest(BaseModel):
    """Schema for creating review (REQ-4.1)"""
    room_id: UUID
    rating: int = Field(..., ge=1, le=5, description="Rating 1-5")
    comment: Optional[str] = Field(None, max_length=1000)

    @field_validator("comment")
    @classmethod
    def validate_comment(cls, v: Optional[str]) -> Optional[str]:
        if v and not v.strip():
            raise ValueError("Comment cannot be only whitespace")
        return v.strip() if v else v

class ReviewUpdateRequest(BaseModel):
    """Schema for updating review (REQ-4.2)"""
    rating: Optional[int] = Field(None, ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=1000)

class ReviewFlagRequest(BaseModel):
    """Schema for flagging review (REQ-4.5)"""
    reason: str = Field(..., min_length=5, max_length=500, description="Reason for flagging")

class ReviewResponse(BaseModel):
    """Schema for review response"""
    id: UUID
    room_id: UUID
    user_id: UUID
    rating: int
    comment: Optional[str]
    is_flagged: bool
    flagged_reason: Optional[str]
    flagged_by: Optional[UUID]
    flagged_at: Optional[datetime]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ReviewListResponse(BaseModel):
    """Schema for list of reviews"""
    reviews: List[ReviewResponse]
    total: int

class MessageResponse(BaseModel):
    """Simple message response"""
    message: str

class ErrorResponse(BaseModel):
    """Error response"""
    error: dict
