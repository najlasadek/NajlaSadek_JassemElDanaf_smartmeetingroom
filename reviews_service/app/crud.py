"""CRUD Operations for Reviews Service"""
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional
from uuid import UUID
from datetime import datetime
from app.models import Review
from app.schemas import ReviewCreateRequest, ReviewUpdateRequest

def create_review(db: Session, review_data: ReviewCreateRequest, user_id: UUID) -> Review:
    """Create new review (REQ-4.1)"""
    db_review = Review(
        room_id=review_data.room_id,
        user_id=user_id,
        rating=review_data.rating,
        comment=review_data.comment,
        is_active=True
    )
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    return db_review

def get_review_by_id(db: Session, review_id: UUID) -> Optional[Review]:
    """Get review by ID"""
    return db.query(Review).filter(and_(Review.id == review_id, Review.is_active == True)).first()

def get_room_reviews(db: Session, room_id: UUID, include_flagged: bool = False) -> List[Review]:
    """Get all reviews for a room (REQ-4.4)"""
    query = db.query(Review).filter(and_(Review.room_id == room_id, Review.is_active == True))
    if not include_flagged:
        query = query.filter(Review.is_flagged == False)
    return query.order_by(Review.created_at.desc()).all()

def get_user_reviews(db: Session, user_id: UUID) -> List[Review]:
    """Get all reviews by a user"""
    return db.query(Review).filter(and_(Review.user_id == user_id, Review.is_active == True)).order_by(Review.created_at.desc()).all()

def get_flagged_reviews(db: Session) -> List[Review]:
    """Get all flagged reviews for moderation"""
    return db.query(Review).filter(and_(Review.is_flagged == True, Review.is_active == True)).order_by(Review.flagged_at.desc()).all()

def update_review(db: Session, review_id: UUID, review_data: ReviewUpdateRequest) -> Optional[Review]:
    """Update review (REQ-4.2)"""
    db_review = get_review_by_id(db, review_id)
    if not db_review:
        return None
    update_data = review_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_review, field, value)
    db.commit()
    db.refresh(db_review)
    return db_review

def delete_review(db: Session, review_id: UUID) -> bool:
    """Soft delete review (REQ-4.3)"""
    db_review = get_review_by_id(db, review_id)
    if not db_review:
        return False
    db_review.is_active = False
    db.commit()
    return True

def flag_review(db: Session, review_id: UUID, reason: str, moderator_id: UUID) -> Optional[Review]:
    """Flag review as inappropriate (REQ-4.5)"""
    db_review = get_review_by_id(db, review_id)
    if not db_review:
        return None
    db_review.is_flagged = True
    db_review.flagged_reason = reason
    db_review.flagged_by = moderator_id
    db_review.flagged_at = datetime.utcnow()
    db.commit()
    db.refresh(db_review)
    return db_review

def unflag_review(db: Session, review_id: UUID) -> Optional[Review]:
    """Remove flag from review"""
    db_review = get_review_by_id(db, review_id)
    if not db_review:
        return None
    db_review.is_flagged = False
    db_review.flagged_reason = None
    db_review.flagged_by = None
    db_review.flagged_at = None
    db.commit()
    db.refresh(db_review)
    return db_review
