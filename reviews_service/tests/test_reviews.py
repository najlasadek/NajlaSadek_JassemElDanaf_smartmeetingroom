"""
Test suite for Reviews Service
Tests all REQ-4 requirements including moderation and RBAC
"""
import pytest
import uuid


class TestReviewCreation:
    """Test REQ-4.1: Submit Review"""

    def test_create_review_success(self, client, auth_headers, sample_review_data):
        """Test successful review creation"""
        response = client.post(
            "/api/v1/reviews",
            json=sample_review_data,
            headers=auth_headers
        )
        assert response.status_code == 201
        data = response.json()
        assert data["room_id"] == sample_review_data["room_id"]
        assert data["rating"] == sample_review_data["rating"]
        assert data["comment"] == sample_review_data["comment"]
        assert data["is_flagged"] is False
        assert "id" in data

    def test_create_review_unauthorized(self, client, sample_review_data):
        """Test review creation without authentication"""
        response = client.post(
            "/api/v1/reviews",
            json=sample_review_data
        )
        assert response.status_code == 403

    def test_create_review_rating_min_valid(self, client, auth_headers, sample_room_id):
        """Test minimum valid rating (1)"""
        review_data = {
            "room_id": sample_room_id,
            "rating": 1,
            "comment": "Minimum rating test"
        }
        response = client.post(
            "/api/v1/reviews",
            json=review_data,
            headers=auth_headers
        )
        assert response.status_code == 201
        assert response.json()["rating"] == 1

    def test_create_review_rating_max_valid(self, client, auth_headers, sample_room_id):
        """Test maximum valid rating (5)"""
        review_data = {
            "room_id": sample_room_id,
            "rating": 5,
            "comment": "Maximum rating test"
        }
        response = client.post(
            "/api/v1/reviews",
            json=review_data,
            headers=auth_headers
        )
        assert response.status_code == 201
        assert response.json()["rating"] == 5

    def test_create_review_rating_too_low(self, client, auth_headers, sample_room_id):
        """Test rating below minimum (0)"""
        review_data = {
            "room_id": sample_room_id,
            "rating": 0,
            "comment": "Invalid rating"
        }
        response = client.post(
            "/api/v1/reviews",
            json=review_data,
            headers=auth_headers
        )
        assert response.status_code == 400 or response.status_code == 422

    def test_create_review_rating_too_high(self, client, auth_headers, sample_room_id):
        """Test rating above maximum (6)"""
        review_data = {
            "room_id": sample_room_id,
            "rating": 6,
            "comment": "Invalid rating"
        }
        response = client.post(
            "/api/v1/reviews",
            json=review_data,
            headers=auth_headers
        )
        assert response.status_code == 400 or response.status_code == 422

    def test_create_review_without_comment(self, client, auth_headers, sample_room_id):
        """Test review creation without comment (optional field)"""
        review_data = {
            "room_id": sample_room_id,
            "rating": 4
        }
        response = client.post(
            "/api/v1/reviews",
            json=review_data,
            headers=auth_headers
        )
        assert response.status_code == 201

    def test_create_review_missing_rating(self, client, auth_headers, sample_room_id):
        """Test review creation without required rating field"""
        review_data = {
            "room_id": sample_room_id,
            "comment": "Missing rating"
        }
        response = client.post(
            "/api/v1/reviews",
            json=review_data,
            headers=auth_headers
        )
        assert response.status_code == 422  # Validation error


class TestReviewUpdate:
    """Test REQ-4.2: Update Review"""

    def test_update_own_review(self, client, auth_headers, create_review, user_token):
        """Test updating own review"""
        import jwt
        from app.config import settings
        payload = jwt.decode(user_token, settings.secret_key, algorithms=[settings.algorithm])
        user_id = payload["user_id"]

        review = create_review(user_id=user_id, rating=3, comment="Original comment")

        update_data = {
            "rating": 5,
            "comment": "Updated comment - much better now!"
        }
        response = client.put(
            f"/api/v1/reviews/{review.id}",
            json=update_data,
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["rating"] == 5
        assert data["comment"] == "Updated comment - much better now!"

    def test_update_only_rating(self, client, auth_headers, create_review, user_token):
        """Test updating only rating"""
        import jwt
        from app.config import settings
        payload = jwt.decode(user_token, settings.secret_key, algorithms=[settings.algorithm])
        user_id = payload["user_id"]

        review = create_review(user_id=user_id, rating=3, comment="Original comment")

        update_data = {"rating": 4}
        response = client.put(
            f"/api/v1/reviews/{review.id}",
            json=update_data,
            headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["rating"] == 4

    def test_update_only_comment(self, client, auth_headers, create_review, user_token):
        """Test updating only comment"""
        import jwt
        from app.config import settings
        payload = jwt.decode(user_token, settings.secret_key, algorithms=[settings.algorithm])
        user_id = payload["user_id"]

        review = create_review(user_id=user_id, rating=5, comment="Original")

        update_data = {"comment": "Updated comment"}
        response = client.put(
            f"/api/v1/reviews/{review.id}",
            json=update_data,
            headers=auth_headers
        )
        assert response.status_code == 200
        assert response.json()["comment"] == "Updated comment"

    def test_cannot_update_others_review(self, client, auth_headers, create_review):
        """Test that users cannot update reviews they don't own"""
        other_user_id = str(uuid.uuid4())
        review = create_review(user_id=other_user_id)

        update_data = {"rating": 1, "comment": "Trying to update others review"}
        response = client.put(
            f"/api/v1/reviews/{review.id}",
            json=update_data,
            headers=auth_headers
        )
        assert response.status_code == 403

    def test_admin_can_update_any_review(self, client, admin_headers, create_review):
        """Test that admin can update any review"""
        review = create_review(user_id=str(uuid.uuid4()))

        update_data = {"rating": 3, "comment": "Admin updated"}
        response = client.put(
            f"/api/v1/reviews/{review.id}",
            json=update_data,
            headers=admin_headers
        )
        assert response.status_code == 200


class TestReviewDeletion:
    """Test REQ-4.3: Delete Review"""

    def test_delete_own_review(self, client, auth_headers, create_review, user_token):
        """Test deleting own review (soft delete)"""
        import jwt
        from app.config import settings
        payload = jwt.decode(user_token, settings.secret_key, algorithms=[settings.algorithm])
        user_id = payload["user_id"]

        review = create_review(user_id=user_id)

        response = client.delete(
            f"/api/v1/reviews/{review.id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert "deleted" in response.json()["message"].lower()

    def test_cannot_delete_others_review(self, client, auth_headers, create_review):
        """Test that users cannot delete reviews they don't own"""
        other_user_id = str(uuid.uuid4())
        review = create_review(user_id=other_user_id)

        response = client.delete(
            f"/api/v1/reviews/{review.id}",
            headers=auth_headers
        )
        assert response.status_code == 403

    def test_admin_can_delete_any_review(self, client, admin_headers, create_review):
        """Test that admin can delete any review"""
        review = create_review(user_id=str(uuid.uuid4()))

        response = client.delete(
            f"/api/v1/reviews/{review.id}",
            headers=admin_headers
        )
        assert response.status_code == 200

    def test_delete_nonexistent_review(self, client, auth_headers):
        """Test deleting a review that doesn't exist"""
        fake_review_id = str(uuid.uuid4())
        response = client.delete(
            f"/api/v1/reviews/{fake_review_id}",
            headers=auth_headers
        )
        assert response.status_code == 404


class TestReviewRetrieval:
    """Test REQ-4.4: Retrieve Reviews"""

    def test_get_room_reviews(self, client, auth_headers, create_review, sample_room_id):
        """Test REQ-4.4: Get all reviews for a room"""
        # Create multiple reviews for the same room
        create_review(room_id=sample_room_id, rating=5, comment="Great room!")
        create_review(room_id=sample_room_id, rating=4, comment="Good room")
        create_review(room_id=sample_room_id, rating=3, comment="Average room")

        response = client.get(
            f"/api/v1/reviews/room/{sample_room_id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["reviews"]) == 3
        assert data["total"] == 3

    def test_get_room_reviews_exclude_flagged(self, client, auth_headers, create_review, sample_room_id):
        """Test that flagged reviews are excluded by default"""
        # Create normal and flagged reviews
        create_review(room_id=sample_room_id, rating=5, is_flagged=False)
        create_review(room_id=sample_room_id, rating=1, is_flagged=True)

        response = client.get(
            f"/api/v1/reviews/room/{sample_room_id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["reviews"]) == 1  # Only non-flagged

    def test_moderator_can_see_flagged_reviews(self, client, moderator_headers, create_review, sample_room_id):
        """Test that moderator can see flagged reviews"""
        create_review(room_id=sample_room_id, rating=5, is_flagged=False)
        create_review(room_id=sample_room_id, rating=1, is_flagged=True)

        response = client.get(
            f"/api/v1/reviews/room/{sample_room_id}?include_flagged=true",
            headers=moderator_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["reviews"]) == 2  # Both flagged and non-flagged

    def test_get_my_reviews(self, client, auth_headers, create_review, user_token):
        """Test getting own reviews"""
        import jwt
        from app.config import settings
        payload = jwt.decode(user_token, settings.secret_key, algorithms=[settings.algorithm])
        user_id = payload["user_id"]

        # Create reviews by this user
        create_review(user_id=user_id, rating=5)
        create_review(user_id=user_id, rating=4)

        response = client.get(
            "/api/v1/reviews/my",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["reviews"]) == 2
        assert data["total"] == 2

    def test_get_reviews_for_nonexistent_room(self, client, auth_headers):
        """Test getting reviews for a room that doesn't exist"""
        fake_room_id = str(uuid.uuid4())
        response = client.get(
            f"/api/v1/reviews/room/{fake_room_id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["reviews"]) == 0


class TestReviewModeration:
    """Test REQ-4.5: Moderate Reviews"""

    def test_moderator_flag_review(self, client, moderator_headers, create_review, moderator_token):
        """Test REQ-4.5: Moderator flag inappropriate review"""
        import jwt
        from app.config import settings
        payload = jwt.decode(moderator_token, settings.secret_key, algorithms=[settings.algorithm])
        moderator_id = payload["user_id"]

        review = create_review(rating=1, comment="Inappropriate content")

        flag_data = {"reason": "Inappropriate language"}
        response = client.post(
            f"/api/v1/reviews/{review.id}/flag",
            json=flag_data,
            headers=moderator_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_flagged"] is True
        assert data["flagged_reason"] == "Inappropriate language"

    def test_admin_flag_review(self, client, admin_headers, create_review):
        """Test that admin can also flag reviews"""
        review = create_review()

        flag_data = {"reason": "Spam content"}
        response = client.post(
            f"/api/v1/reviews/{review.id}/flag",
            json=flag_data,
            headers=admin_headers
        )
        assert response.status_code == 200
        assert response.json()["is_flagged"] is True

    def test_regular_user_cannot_flag(self, client, auth_headers, create_review):
        """Test that regular users cannot flag reviews"""
        review = create_review()

        flag_data = {"reason": "I dont like it"}
        response = client.post(
            f"/api/v1/reviews/{review.id}/flag",
            json=flag_data,
            headers=auth_headers
        )
        assert response.status_code == 403

    def test_moderator_unflag_review(self, client, moderator_headers, create_review):
        """Test moderator removing flag from review"""
        review = create_review(is_flagged=True)

        response = client.post(
            f"/api/v1/reviews/{review.id}/unflag",
            headers=moderator_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_flagged"] is False
        assert data["flagged_reason"] is None

    def test_get_flagged_reviews(self, client, moderator_headers, create_review):
        """Test REQ-4.5: Get all flagged reviews"""
        # Create mix of flagged and non-flagged
        create_review(rating=5, is_flagged=False)
        create_review(rating=1, is_flagged=True, comment="Flagged 1")
        create_review(rating=2, is_flagged=True, comment="Flagged 2")

        response = client.get(
            "/api/v1/reviews/flagged",
            headers=moderator_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["reviews"]) == 2  # Only flagged reviews
        assert all(r["is_flagged"] for r in data["reviews"])

    def test_regular_user_cannot_get_flagged_reviews(self, client, auth_headers):
        """Test that regular users cannot access flagged reviews list"""
        response = client.get(
            "/api/v1/reviews/flagged",
            headers=auth_headers
        )
        assert response.status_code == 403

    def test_admin_force_delete(self, client, admin_headers, create_review):
        """Test admin permanently deleting a review"""
        review = create_review()

        response = client.delete(
            f"/api/v1/reviews/{review.id}/force",
            headers=admin_headers
        )
        assert response.status_code == 200
        assert "deleted" in response.json()["message"].lower()

    def test_moderator_cannot_force_delete(self, client, moderator_headers, create_review):
        """Test that moderator cannot force delete (admin only)"""
        review = create_review()

        response = client.delete(
            f"/api/v1/reviews/{review.id}/force",
            headers=moderator_headers
        )
        assert response.status_code == 403


class TestRatingValidation:
    """Test rating validation edge cases"""

    def test_all_valid_ratings(self, client, auth_headers, sample_room_id):
        """Test all valid rating values (1-5)"""
        for rating in [1, 2, 3, 4, 5]:
            review_data = {
                "room_id": sample_room_id,
                "rating": rating,
                "comment": f"Rating {rating}"
            }
            response = client.post(
                "/api/v1/reviews",
                json=review_data,
                headers=auth_headers
            )
            assert response.status_code == 201
            assert response.json()["rating"] == rating

    def test_invalid_rating_values(self, client, auth_headers, sample_room_id):
        """Test invalid rating values"""
        for rating in [-1, 0, 6, 7, 100]:
            review_data = {
                "room_id": sample_room_id,
                "rating": rating,
                "comment": f"Invalid rating {rating}"
            }
            response = client.post(
                "/api/v1/reviews",
                json=review_data,
                headers=auth_headers
            )
            assert response.status_code in [400, 422]


class TestHealthCheck:
    """Test service health endpoint"""

    def test_health_check(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "reviews_service"
        assert "status" in data
