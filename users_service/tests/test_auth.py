"""
Authentication Tests

This module tests user registration and login endpoints.
Tests REQ-1.1 (registration) and REQ-1.2 (login).
"""

import pytest
from fastapi import status


class TestUserRegistration:
    """Test user registration endpoint (REQ-1.1)"""

    def test_register_new_user_success(self, client):
        """Test successful user registration"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "newuser",
                "email": "newuser@example.com",
                "password": "SecurePass123",
                "name": "New User",
                "role": "regular_user"
            }
        )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["username"] == "newuser"
        assert data["email"] == "newuser@example.com"
        assert data["name"] == "New User"
        assert data["role"] == "regular_user"
        assert data["is_active"] is True
        assert "password" not in data
        assert "password_hash" not in data

    def test_register_user_duplicate_username(self, client, test_user):
        """Test registration with duplicate username"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "testuser",  # Duplicate
                "email": "different@example.com",
                "password": "SecurePass123",
                "name": "Different User"
            }
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        data = response.json()
        assert "USERNAME_EXISTS" in str(data)

    def test_register_user_duplicate_email(self, client, test_user):
        """Test registration with duplicate email"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "differentuser",
                "email": "testuser@example.com",  # Duplicate
                "password": "SecurePass123",
                "name": "Different User"
            }
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        data = response.json()
        assert "EMAIL_EXISTS" in str(data)

    def test_register_user_invalid_username(self, client):
        """Test registration with invalid username (special characters)"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "user@name!",  # Invalid characters
                "email": "user@example.com",
                "password": "SecurePass123",
                "name": "User"
            }
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_register_user_short_username(self, client):
        """Test registration with username too short"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "ab",  # Too short (min 3)
                "email": "user@example.com",
                "password": "SecurePass123",
                "name": "User"
            }
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_register_user_short_password(self, client):
        """Test registration with password too short"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "newuser",
                "email": "user@example.com",
                "password": "short",  # Too short (min 8)
                "name": "User"
            }
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_register_user_invalid_email(self, client):
        """Test registration with invalid email format"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "newuser",
                "email": "not-an-email",  # Invalid format
                "password": "SecurePass123",
                "name": "User"
            }
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_register_user_missing_fields(self, client):
        """Test registration with missing required fields"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "newuser"
                # Missing email, password, name
            }
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_register_user_defaults_to_regular_user(self, client):
        """Test registration defaults to regular_user role"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "defaultuser",
                "email": "default@example.com",
                "password": "SecurePass123",
                "name": "Default User"
                # Role not specified
            }
        )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["role"] == "regular_user"


class TestUserLogin:
    """Test user login endpoint (REQ-1.2)"""

    def test_login_success(self, client, test_user):
        """Test successful login"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "TestPass123"
            }
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "user" in data
        assert data["user"]["username"] == "testuser"

    def test_login_invalid_username(self, client):
        """Test login with non-existent username"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "nonexistent",
                "password": "AnyPassword123"
            }
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        data = response.json()
        assert "INVALID_CREDENTIALS" in str(data)

    def test_login_invalid_password(self, client, test_user):
        """Test login with wrong password"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "WrongPassword123"
            }
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        data = response.json()
        assert "INVALID_CREDENTIALS" in str(data)

    def test_login_missing_fields(self, client):
        """Test login with missing fields"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser"
                # Missing password
            }
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_login_inactive_user(self, client, test_user, db_session):
        """Test login with inactive user account"""
        # Deactivate user
        test_user.is_active = False
        db_session.commit()

        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "TestPass123"
            }
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_login_case_insensitive_username(self, client, test_user):
        """Test login with different case username"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "TESTUSER",  # Different case
                "password": "TestPass123"
            }
        )

        assert response.status_code == status.HTTP_200_OK

    def test_token_contains_user_info(self, client, test_user):
        """Test that JWT token contains user information"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "TestPass123"
            }
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Decode token to check payload
        from app.auth import decode_access_token
        token = data["access_token"]
        payload = decode_access_token(token)

        assert payload is not None
        assert "sub" in payload  # User ID
        assert "username" in payload
        assert payload["username"] == "testuser"
        assert "role" in payload
        assert payload["role"] == "regular_user"
        assert "exp" in payload  # Expiration time


class TestAuthenticationIntegration:
    """Integration tests for authentication flow"""

    def test_register_and_login_flow(self, client):
        """Test complete register -> login flow"""
        # Register
        register_response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "flowuser",
                "email": "flow@example.com",
                "password": "FlowPass123",
                "name": "Flow User"
            }
        )

        assert register_response.status_code == status.HTTP_201_CREATED

        # Login with registered credentials
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "flowuser",
                "password": "FlowPass123"
            }
        )

        assert login_response.status_code == status.HTTP_200_OK
        assert "access_token" in login_response.json()

    def test_use_token_to_access_protected_endpoint(self, client, test_user):
        """Test using JWT token to access protected endpoint"""
        # Login
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "TestPass123"
            }
        )

        token = login_response.json()["access_token"]

        # Access protected endpoint with token
        protected_response = client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert protected_response.status_code == status.HTTP_200_OK
        data = protected_response.json()
        assert data["username"] == "testuser"

    def test_access_protected_endpoint_without_token(self, client):
        """Test accessing protected endpoint without token"""
        response = client.get("/api/v1/users/me")

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_access_protected_endpoint_with_invalid_token(self, client):
        """Test accessing protected endpoint with invalid token"""
        response = client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer invalid_token_here"}
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
