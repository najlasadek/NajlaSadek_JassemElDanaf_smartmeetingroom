"""
Initialize Default Users Script
Creates default users for all 6 roles in the system

This script creates test users with different roles for development and testing.
Run this script after starting the Users Service to populate the database.

Usage:
    python init_default_users.py
"""

import requests
import json
from typing import Dict, List

# Configuration
BASE_URL = "http://localhost:9001"
REGISTER_URL = f"{BASE_URL}/api/v1/auth/register"
LOGIN_URL = f"{BASE_URL}/api/v1/auth/login"
ASSIGN_ROLE_URL = f"{BASE_URL}/api/v1/users/{{username}}/assign-role"

# Default users configuration
DEFAULT_USERS = [
    {
        "username": "admin",
        "email": "admin@smartmeetingroom.com",
        "password": "Admin@123",
        "name": "System Administrator",
        "role": "admin",
        "description": "Full system access - can manage users, rooms, bookings, and reviews"
    },
    {
        "username": "john_user",
        "email": "john@example.com",
        "password": "User@123",
        "name": "John Doe",
        "role": "user",
        "description": "Regular user - can book rooms and submit reviews"
    },
    {
        "username": "sarah_fm",
        "email": "sarah@smartmeetingroom.com",
        "password": "FacilityMgr@123",
        "name": "Sarah Johnson",
        "role": "facility_manager",
        "description": "Facility Manager - can manage rooms and view all bookings"
    },
    {
        "username": "mike_mod",
        "email": "mike@smartmeetingroom.com",
        "password": "Moderator@123",
        "name": "Mike Wilson",
        "role": "moderator",
        "description": "Moderator - can moderate reviews and flag inappropriate content"
    },
    {
        "username": "emma_audit",
        "email": "emma@smartmeetingroom.com",
        "password": "Auditor@123",
        "name": "Emma Davis",
        "role": "auditor",
        "description": "Auditor - read-only access to all data for compliance"
    },
    {
        "username": "service_account",
        "email": "service@smartmeetingroom.com",
        "password": "Service@123Secure!",
        "name": "Service Account",
        "role": "service_account",
        "description": "Service Account - for inter-service communication"
    }
]


def create_user(user_data: Dict) -> bool:
    """
    Create a new user via registration endpoint.

    Args:
        user_data: Dictionary containing user information

    Returns:
        bool: True if user created successfully, False if already exists or error
    """
    try:
        payload = {
            "username": user_data["username"],
            "email": user_data["email"],
            "password": user_data["password"],
            "name": user_data["name"]
        }

        response = requests.post(REGISTER_URL, json=payload)

        if response.status_code == 201:
            print(f"[+] Created user: {user_data['username']} ({user_data['role']})")
            return True
        elif response.status_code == 400:
            error_detail = response.json().get("detail", {})
            if "already exists" in str(error_detail).lower():
                print(f"[>] User already exists: {user_data['username']}")
                return True  # Already exists is OK
            else:
                print(f"[X] Failed to create {user_data['username']}: {error_detail}")
                return False
        else:
            print(f"[X] Failed to create {user_data['username']}: HTTP {response.status_code}")
            print(f"  Response: {response.text}")
            return False

    except requests.exceptions.ConnectionError:
        print(f"[X] Cannot connect to Users Service at {BASE_URL}")
        print("  Make sure the service is running: docker-compose up users_service")
        return False
    except Exception as e:
        print(f"[X] Error creating {user_data['username']}: {str(e)}")
        return False


def get_admin_token() -> str:
    """
    Login as admin and get JWT token for role assignment.

    Returns:
        str: JWT token or empty string if login fails
    """
    try:
        response = requests.post(LOGIN_URL, json={
            "username": "admin",
            "password": "Admin@123"
        })

        if response.status_code == 200:
            token = response.json().get("access_token")
            print(f"[+] Admin login successful")
            return token
        else:
            print(f"[X] Admin login failed: HTTP {response.status_code}")
            return ""

    except Exception as e:
        print(f"[X] Error logging in as admin: {str(e)}")
        return ""


def assign_role(username: str, role: str, admin_token: str) -> bool:
    """
    Assign a role to a user using admin token.

    Args:
        username: Username to assign role to
        role: Role name (admin, user, facility_manager, moderator, auditor, service_account)
        admin_token: Admin JWT token

    Returns:
        bool: True if role assigned successfully
    """
    try:
        headers = {"Authorization": f"Bearer {admin_token}"}
        payload = {"role": role}

        response = requests.post(
            ASSIGN_ROLE_URL.format(username=username),
            json=payload,
            headers=headers
        )

        if response.status_code == 200:
            print(f"[+] Assigned role '{role}' to {username}")
            return True
        else:
            print(f"[X] Failed to assign role to {username}: HTTP {response.status_code}")
            print(f"  Response: {response.text}")
            return False

    except Exception as e:
        print(f"[X] Error assigning role to {username}: {str(e)}")
        return False


def initialize_all_users():
    """
    Initialize all default users with their respective roles.
    """
    print("=" * 80)
    print("Smart Meeting Room - Initialize Default Users")
    print("=" * 80)
    print()

    # Step 1: Create all users
    print("Step 1: Creating users...")
    print("-" * 80)
    created_users = []

    for user_data in DEFAULT_USERS:
        if create_user(user_data):
            created_users.append(user_data)
        print()

    # Step 2: Login as admin
    print("Step 2: Logging in as admin...")
    print("-" * 80)
    admin_token = get_admin_token()

    if not admin_token:
        print("\n[X] Cannot proceed without admin token")
        print("  Make sure the admin user exists and credentials are correct")
        return
    print()

    # Step 3: Assign roles
    print("Step 3: Assigning roles...")
    print("-" * 80)

    for user_data in created_users:
        # Skip admin (already has admin role)
        if user_data["username"] == "admin":
            print(f"[>] Skipping {user_data['username']} (already admin)")
            continue

        assign_role(user_data["username"], user_data["role"], admin_token)

    print()
    print("=" * 80)
    print("Initialization Complete!")
    print("=" * 80)
    print()

    # Print summary
    print("Default Users Summary:")
    print()
    for user_data in DEFAULT_USERS:
        print(f"Username: {user_data['username']:<20} Password: {user_data['password']}")
        print(f"Role:     {user_data['role']:<20} Email: {user_data['email']}")
        print(f"Description: {user_data['description']}")
        print()

    print("You can now use these credentials to test different role permissions!")
    print()
    print("Example:")
    print("  - Login as 'john_user' / 'User@123' to test regular user permissions")
    print("  - Login as 'sarah_fm' / 'FacilityMgr@123' to test facility manager permissions")
    print("  - Login as 'mike_mod' / 'Moderator@123' to test moderation permissions")
    print()
    print("Access Swagger UI at: http://localhost:9001/docs")
    print()


if __name__ == "__main__":
    initialize_all_users()
