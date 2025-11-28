"""
Database Models for Reviews Service

Part II Enhancement: Database Indexing
Added composite indexes for optimized review filtering and moderation queries.
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Boolean, Integer, Text, CheckConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base

class Review(Base):
    """Review model for room feedback (REQ-4)"""
    __tablename__ = "reviews"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    room_id = Column(UUID(as_uuid=True), nullable=False, index=True, doc="Room being reviewed")
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True, doc="User who wrote review")
    rating = Column(Integer, nullable=False, doc="Rating 1-5")
    comment = Column(Text, nullable=True, doc="Review comment (max 1000 chars)")
    is_flagged = Column(Boolean, default=False, nullable=False, index=True, doc="Moderation flag")
    flagged_reason = Column(String(500), nullable=True, doc="Reason for flagging")
    flagged_by = Column(UUID(as_uuid=True), nullable=True, doc="Moderator who flagged")
    flagged_at = Column(DateTime, nullable=True, doc="When flagged")
    is_active = Column(Boolean, default=True, nullable=False, doc="Soft delete")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Part II Enhancement: Database Indexing
    # Composite indexes for optimized review queries and moderation
    __table_args__ = (
        CheckConstraint('rating >= 1 AND rating <= 5', name='check_rating_range'),
        Index('idx_reviews_room_active_flagged', 'room_id', 'is_active', 'is_flagged'),
        # Optimizes: SELECT * FROM reviews WHERE room_id = ? AND is_active = true AND is_flagged = false
        Index('idx_reviews_user_active', 'user_id', 'is_active'),
        # Optimizes: SELECT * FROM reviews WHERE user_id = ? AND is_active = true
        Index('idx_reviews_flagged_active', 'is_flagged', 'is_active'),
        # Optimizes: SELECT * FROM reviews WHERE is_flagged = true AND is_active = true (moderator queries)
    )

    def __repr__(self):
        return f"<Review(id={self.id}, room_id={self.room_id}, rating={self.rating})>"
