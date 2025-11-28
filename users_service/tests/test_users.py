"""
User Management Tests

This module tests user profile management and admin operations.
Tests REQ-1.3 (update), REQ-1.4 (delete), REQ-1.5 (get all),
REQ-1.6 (get by username), REQ-1.7 (booking history).
"""

import pytest
from fastapi import status


class TestCurrentUserProfile:
    """Test current user profile endpoints"""

    def test_get_current_user_profile(self, client, test_user, auth_headers_user):
        """Test getting current user's profile (REQ-1.3 - Read)"""
        response = client.get("/api/v1/users/me", headers=auth_headers_user)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["username"] == "testuser"
        assert data["email"] == "testuser@example.com"
        assert data["name"] == "Test User"
        assert data["role"] == "regular_user"
        assert "password" not in data

    def test_get_current_user_profile_without_auth(self, client):
        """Test getting profile without authentication"""
        response = client.get("/api/v1/users/me")

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_update_current_user_profile(self, client, test_user, auth_headers_user):
        """Test updating current user's profile (REQ-1.3 - Update)"""
        response = client.put(
            "/api/v1/users/me",
            headers=auth_headers_user,
            json={
                "email": "newemail@example.com",
                "name": "Updated Name"
            }
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["email"] == "newemail@example.com"
        assert data["name"] == "Updated Name"
        assert data["username"] == "testuser"  # Unchanged

    def test_update_current_user_password(self, client, test_user, auth_headers_user):
        """Test updating current user's password"""
        response = client.put(
            "/api/v1/users/me",
            headers=auth_headers_user,
            json={
                "password": "NewSecurePass456"
            }
        )

        assert response.status_code == status.HTTP_200_OK

        # Verify can login with new password
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "NewSecurePass456"
            }
        )

        assert login_response.status_code == status.HTTP_200_OK

    def test_update_current_user_duplicate_email(self, client, test_user, test_admin, auth_headers_user):
        """Test updating to email already in use"""
        response = client.put(
            "/api/v1/users/me",
            headers=auth_headers_user,
            json={
                "email": "testadmin@example.com"  # Admin's email
            }
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        data = response.json()
        assert "EMAIL_EXISTS" in str(data)

    def test_delete_current_user_account(self, client, test_user, auth_headers_user):
        """Test deleting current user's account (REQ-1.4 - soft delete)"""
        response = client.delete("/api/v1/users/me", headers=auth_headers_user)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "deleted successfully" in data["message"].lower()

        # Verify cannot login after deletion
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "TestPass123"
            }
        )

        assert login_response.status_code == status.HTTP_401_UNAUTHORIZED


class TestCurrentUserBookings:
    """Test current user's booking history endpoint"""

    def test_get_current_user_bookings(self, client, test_user, auth_headers_user):
        """Test getting current user's booking history (REQ-1.7)"""
        response = client.get("/api/v1/users/me/bookings", headers=auth_headers_user)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "bookings" in data
        assert "total" in data
        assert data["username"] == "testuser"
        # Note: Returns empty list until Bookings Service (REQ-3) is implemented

    def test_get_current_user_bookings_without_auth(self, client):
        """Test getting bookings without authentication"""
        response = client.get("/api/v1/users/me/bookings")

        assert response.status_code == status.HTTP_403_FORBIDDEN


class TestAdminGetUsers:
    """Test admin endpoints for retrieving users"""

    def test_admin_get_all_users(self, client, test_admin, test_user, auth_headers_admin):
        """Test admin getting all users (REQ-1.5)"""
        response = client.get("/api/v1/users", headers=auth_headers_admin)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "users" in data
        assert "total" in data
        assert data["total"] >= 2  # At least admin and test_user
        assert len(data["users"]) >= 2

    def test_admin_get_all_users_pagination(self, client, test_admin, auth_headers_admin):
        """Test admin getting users with pagination"""
        response = client.get(
            "/api/v1/users?skip=0&limit=1",
            headers=auth_headers_admin
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["users"]) <= 1

    def test_regular_user_cannot_get_all_users(self, client, test_user, auth_headers_user):
        """Test regular user cannot access admin endpoint"""
        response = client.get("/api/v1/users", headers=auth_headers_user)

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_get_user_by_username(self, client, test_admin, test_user, auth_headers_admin):
        """Test admin getting specific user by username (REQ-1.6)"""
        response = client.get(
            "/api/v1/users/testuser",
            headers=auth_headers_admin
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["username"] == "testuser"
        assert data["email"] == "testuser@example.com"

    def test_admin_get_nonexistent_user(self, client, test_admin, auth_headers_admin):
        """Test admin getting non-existent user"""
        response = client.get(
            "/api/v1/users/nonexistent",
            headers=auth_headers_admin
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND
        data = response.json()
        assert "USER_NOT_FOUND" in str(data)

    def test_regular_user_cannot_get_other_users(self, client, test_user, test_admin, auth_headers_user):
        """Test regular user cannot get other users' profiles"""
        response = client.get(
            "/api/v1/users/testadmin",
            headers=auth_headers_user
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN


class TestAdminUpdateUsers:
    """Test admin endpoints for updating users"""

    def test_admin_update_user(self, client, test_admin, test_user, auth_headers_admin):
        """Test admin updating user profile (REQ-1.3 - Admin operation)"""
        response = client.put(
            "/api/v1/users/testuser",
            headers=auth_headers_admin,
            json={
                "email": "updated@example.com",
                "name": "Admin Updated Name"
            }
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["email"] == "updated@example.com"
        assert data["name"] == "Admin Updated Name"

    def test_admin_update_nonexistent_user(self, client, test_admin, auth_headers_admin):
        """Test admin updating non-existent user"""
        response = client.put(
            "/api/v1/users/nonexistent",
            headers=auth_headers_admin,
            json={
                "name": "New Name"
            }
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_regular_user_cannot_update_other_users(self, client, test_user, test_admin, auth_headers_user):
        """Test regular user cannot update other users"""
        response = client.put(
            "/api/v1/users/testadmin",
            headers=auth_headers_user,
            json={
                "name": "Hacked Name"
            }
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN


class TestAdminDeleteUsers:
    """Test admin endpoints for deleting users"""

    def test_admin_delete_user(self, client, test_admin, test_user, auth_headers_admin):
        """Test admin deleting user (REQ-1.4 - Admin operation)"""
        response = client.delete(
            "/api/v1/users/testuser",
            headers=auth_headers_admin
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "deleted successfully" in data["message"].lower()

        # Verify user cannot login
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "TestPass123"
            }
        )

        assert login_response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_admin_delete_nonexistent_user(self, client, test_admin, auth_headers_admin):
        """Test admin deleting non-existent user"""
        response = client.delete(
            "/api/v1/users/nonexistent",
            headers=auth_headers_admin
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_regular_user_cannot_delete_other_users(self, client, test_user, test_admin, auth_headers_user):
        """Test regular user cannot delete other users"""
        response = client.delete(
            "/api/v1/users/testadmin",
            headers=auth_headers_user
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN


class TestAdminUserBookings:
    """Test admin viewing user booking history"""

    def test_admin_get_user_bookings(self, client, test_admin, test_user, auth_headers_admin):
        """Test admin getting user's booking history (REQ-1.7 - Admin)"""
        response = client.get(
            "/api/v1/users/testuser/bookings",
            headers=auth_headers_admin
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "bookings" in data
        assert "total" in data
        assert data["username"] == "testuser"

    def test_admin_get_nonexistent_user_bookings(self, client, test_admin, auth_headers_admin):
        """Test admin getting bookings for non-existent user"""
        response = client.get(
            "/api/v1/users/nonexistent/bookings",
            headers=auth_headers_admin
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_regular_user_cannot_get_other_users_bookings(self, client, test_user, test_admin, auth_headers_user):
        """Test regular user cannot view other users' bookings"""
        response = client.get(
            "/api/v1/users/testadmin/bookings",
            headers=auth_headers_user
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN


class TestAdminRoleManagement:
    """Test admin role assignment and password reset"""

    def test_admin_assign_role(self, client, test_admin, test_user, auth_headers_admin):
        """Test admin assigning/changing user role"""
        response = client.post(
            "/api/v1/users/testuser/role",
            headers=auth_headers_admin,
            json={
                "role": "facility_manager"
            }
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["role"] == "facility_manager"
        assert data["username"] == "testuser"

    def test_admin_assign_role_to_nonexistent_user(self, client, test_admin, auth_headers_admin):
        """Test admin assigning role to non-existent user"""
        response = client.post(
            "/api/v1/users/nonexistent/role",
            headers=auth_headers_admin,
            json={
                "role": "admin"
            }
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_regular_user_cannot_assign_roles(self, client, test_user, test_admin, auth_headers_user):
        """Test regular user cannot assign roles"""
        response = client.post(
            "/api/v1/users/testuser/role",
            headers=auth_headers_user,
            json={
                "role": "admin"
            }
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_reset_user_password(self, client, test_admin, test_user, auth_headers_admin):
        """Test admin resetting user password"""
        response = client.post(
            "/api/v1/users/testuser/reset-password",
            headers=auth_headers_admin,
            json={
                "new_password": "AdminResetPass123"
            }
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "reset successfully" in data["message"].lower()

        # Verify user can login with new password
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "AdminResetPass123"
            }
        )

        assert login_response.status_code == status.HTTP_200_OK

    def test_admin_reset_password_for_nonexistent_user(self, client, test_admin, auth_headers_admin):
        """Test admin resetting password for non-existent user"""
        response = client.post(
            "/api/v1/users/nonexistent/reset-password",
            headers=auth_headers_admin,
            json={
                "new_password": "NewPass123"
            }
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_regular_user_cannot_reset_passwords(self, client, test_user, test_admin, auth_headers_user):
        """Test regular user cannot reset passwords"""
        response = client.post(
            "/api/v1/users/testadmin/reset-password",
            headers=auth_headers_user,
            json={
                "new_password": "HackedPass123"
            }
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN


class TestHealthEndpoints:
    """Test health check endpoints"""

    def test_root_endpoint(self, client):
        """Test root health check endpoint"""
        response = client.get("/")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["service"] == "users_service"
        assert data["status"] == "healthy"

    def test_health_endpoint(self, client):
        """Test detailed health check endpoint"""
        response = client.get("/health")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "service" in data
        assert "version" in data
        assert "status" in data
        assert "database" in data
