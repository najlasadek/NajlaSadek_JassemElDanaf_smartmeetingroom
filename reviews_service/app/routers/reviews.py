"""Reviews Router - API endpoints for REQ-4"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.database import get_db
from app.schemas import *
from app.crud import *
from app.dependencies import get_current_user, require_moderator_or_admin

router = APIRouter(prefix="/api/v1/reviews", tags=["reviews"])

@router.post("", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED, summary="Submit review (REQ-4.1)")
async def create_review_endpoint(review_data: ReviewCreateRequest, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create new review (REQ-4.1). Users can review any room."""
    user_id = UUID(current_user["user_id"])
    review = create_review(db, review_data, user_id)
    return review

@router.get("/room/{room_id}", response_model=ReviewListResponse, summary="Get room reviews (REQ-4.4)")
async def get_room_reviews_endpoint(room_id: UUID, include_flagged: bool = False, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Retrieve all reviews for a room (REQ-4.4). Flagged reviews only shown to moderators."""
    if include_flagged and current_user["role"] not in ["admin", "moderator"]:
        include_flagged = False
    reviews = get_room_reviews(db, room_id, include_flagged=include_flagged)
    return ReviewListResponse(reviews=reviews, total=len(reviews))

@router.get("/my", response_model=ReviewListResponse, summary="Get my reviews")
async def get_my_reviews(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all reviews by current user"""
    user_id = UUID(current_user["user_id"])
    reviews = get_user_reviews(db, user_id)
    return ReviewListResponse(reviews=reviews, total=len(reviews))

@router.put("/{review_id}", response_model=ReviewResponse, summary="Update review (REQ-4.2)")
async def update_review_endpoint(review_id: UUID, review_data: ReviewUpdateRequest, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update review (REQ-4.2). Users can only update own reviews."""
    existing = get_review_by_id(db, review_id)
    if not existing:
        raise HTTPException(status_code=404, detail={"error": {"code": "REVIEW_NOT_FOUND", "message": "Review not found"}})
    if str(existing.user_id) != current_user["user_id"] and current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail={"error": {"code": "ACCESS_DENIED", "message": "Can only update own reviews"}})
    updated = update_review(db, review_id, review_data)
    return updated

@router.delete("/{review_id}", response_model=MessageResponse, summary="Delete review (REQ-4.3)")
async def delete_review_endpoint(review_id: UUID, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete review (REQ-4.3). Users can only delete own reviews."""
    existing = get_review_by_id(db, review_id)
    if not existing:
        raise HTTPException(status_code=404, detail={"error": {"code": "REVIEW_NOT_FOUND", "message": "Review not found"}})
    if str(existing.user_id) != current_user["user_id"] and current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail={"error": {"code": "ACCESS_DENIED", "message": "Can only delete own reviews"}})
    success = delete_review(db, review_id)
    return MessageResponse(message="Review deleted successfully")

@router.get("/flagged", response_model=ReviewListResponse, summary="Get flagged reviews (REQ-4.5)")
async def get_flagged_reviews_endpoint(current_user: dict = Depends(require_moderator_or_admin), db: Session = Depends(get_db)):
    """Get all flagged reviews for moderation (REQ-4.5). Moderator/Admin only."""
    reviews = get_flagged_reviews(db)
    return ReviewListResponse(reviews=reviews, total=len(reviews))

@router.post("/{review_id}/flag", response_model=ReviewResponse, summary="Flag review (REQ-4.5)")
async def flag_review_endpoint(review_id: UUID, flag_data: ReviewFlagRequest, current_user: dict = Depends(require_moderator_or_admin), db: Session = Depends(get_db)):
    """Flag review as inappropriate (REQ-4.5). Moderator/Admin only."""
    moderator_id = UUID(current_user["user_id"])
    review = flag_review(db, review_id, flag_data.reason, moderator_id)
    if not review:
        raise HTTPException(status_code=404, detail={"error": {"code": "REVIEW_NOT_FOUND", "message": "Review not found"}})
    return review

@router.post("/{review_id}/unflag", response_model=ReviewResponse, summary="Unflag review")
async def unflag_review_endpoint(review_id: UUID, current_user: dict = Depends(require_moderator_or_admin), db: Session = Depends(get_db)):
    """Remove flag from review. Moderator/Admin only."""
    review = unflag_review(db, review_id)
    if not review:
        raise HTTPException(status_code=404, detail={"error": {"code": "REVIEW_NOT_FOUND", "message": "Review not found"}})
    return review

@router.delete("/{review_id}/force", response_model=MessageResponse, summary="Force delete (Admin)")
async def force_delete_review(review_id: UUID, current_user: dict = Depends(require_moderator_or_admin), db: Session = Depends(get_db)):
    """Force delete review. Admin only."""
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail={"error": {"code": "ADMIN_ONLY", "message": "Only admins can force delete"}})
    success = delete_review(db, review_id)
    if not success:
        raise HTTPException(status_code=404, detail={"error": {"code": "REVIEW_NOT_FOUND", "message": "Review not found"}})
    return MessageResponse(message="Review permanently deleted")
