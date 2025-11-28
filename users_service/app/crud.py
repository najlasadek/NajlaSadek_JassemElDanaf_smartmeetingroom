"""
CRUD Operations Module

This module contains database operations (Create, Read, Update, Delete) for users.
All database interactions are centralized here for better code organization and reusability.
"""

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import Optional, List
from uuid import UUID
from app.models import User, UserRole
from app.schemas import UserRegisterRequest, UserUpdateRequest
from app.auth import hash_password


def create_user(db: Session, user_data: UserRegisterRequest) -> Optional[User]:
    """
    Create a new user in the database.

    Args:
        db (Session): Database session
        user_data (UserRegisterRequest): User registration data

    Returns:
        User: Created user object, or None if username/email already exists

    Raises:
        IntegrityError: If username or email already exists (handled internally)

    Example:
        ```python
        user_data = UserRegisterRequest(
            username="john_doe",
            email="john@example.com",
            password="SecurePass123",
            name="John Doe",
            role=UserRole.REGULAR_USER
        )
        user = create_user(db, user_data)
        ```

    Database Operations:
        1. Hash the password
        2. Create User object with hashed password
        3. Add to database session
        4. Commit transaction
        5. Refresh to get generated fields (id, created_at, etc.)
    """
    try:
        # Hash password before storing
        password_hash = hash_password(user_data.password)

        # Create user object
        db_user = User(
            username=user_data.username.lower(),
            email=user_data.email.lower(),
            name=user_data.name,
            password_hash=password_hash,
            role=user_data.role,
            is_active=True
        )

        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user

    except IntegrityError:
        db.rollback()
        return None


def get_user_by_id(db: Session, user_id: UUID) -> Optional[User]:
    """
    Retrieve a user by their unique ID.

    Args:
        db (Session): Database session
        user_id (UUID): User's unique identifier

    Returns:
        User: User object if found, None otherwise

    Example:
        ```python
        user = get_user_by_id(db, UUID("123e4567-e89b-12d3-a456-426614174000"))
        if user:
            print(f"Found user: {user.username}")
        ```
    """
    return db.query(User).filter(User.id == user_id, User.is_active == True).first()


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """
    Retrieve a user by their username.

    Args:
        db (Session): Database session
        username (str): Username to search for

    Returns:
        User: User object if found and active, None otherwise

    Example:
        ```python
        user = get_user_by_username(db, "john_doe")
        if user:
            print(f"User email: {user.email}")
        ```

    Note:
        Only returns active users (is_active=True).
        Soft-deleted users are not returned.
    """
    return db.query(User).filter(
        User.username == username.lower(),
        User.is_active == True
    ).first()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """
    Retrieve a user by their email address.

    Args:
        db (Session): Database session
        email (str): Email address to search for

    Returns:
        User: User object if found and active, None otherwise

    Example:
        ```python
        user = get_user_by_email(db, "john@example.com")
        if user:
            print(f"Username: {user.username}")
        ```

    Note:
        Only returns active users (is_active=True).
    """
    return db.query(User).filter(
        User.email == email.lower(),
        User.is_active == True
    ).first()


def get_all_users(db: Session, skip: int = 0, limit: int = 100) -> List[User]:
    """
    Retrieve all active users with pagination.

    Args:
        db (Session): Database session
        skip (int): Number of records to skip (for pagination)
        limit (int): Maximum number of records to return

    Returns:
        List[User]: List of active user objects

    Example:
        ```python
        # Get first page (users 0-99)
        users = get_all_users(db, skip=0, limit=100)

        # Get second page (users 100-199)
        users = get_all_users(db, skip=100, limit=100)
        ```

    Pagination:
        - Default limit: 100 users
        - Use skip and limit for pagination
        - Only returns active users
    """
    return db.query(User).filter(User.is_active == True).offset(skip).limit(limit).all()


def count_users(db: Session) -> int:
    """
    Count total number of active users.

    Args:
        db (Session): Database session

    Returns:
        int: Total number of active users

    Example:
        ```python
        total = count_users(db)
        print(f"Total active users: {total}")
        ```
    """
    return db.query(User).filter(User.is_active == True).count()


def update_user(db: Session, user: User, update_data: UserUpdateRequest) -> User:
    """
    Update user profile information.

    Args:
        db (Session): Database session
        user (User): User object to update
        update_data (UserUpdateRequest): Fields to update

    Returns:
        User: Updated user object

    Example:
        ```python
        update_data = UserUpdateRequest(
            email="newemail@example.com",
            name="John Updated Doe"
        )
        updated_user = update_user(db, user, update_data)
        ```

    Update Rules:
        - Only provided fields are updated
        - None values are ignored
        - Password is hashed before storing
        - updated_at timestamp is automatically updated
    """
    # Update email if provided
    if update_data.email is not None:
        user.email = update_data.email.lower()

    # Update name if provided
    if update_data.name is not None:
        user.name = update_data.name

    # Update password if provided
    if update_data.password is not None:
        user.password_hash = hash_password(update_data.password)

    db.commit()
    db.refresh(user)
    return user


def update_user_role(db: Session, user: User, new_role: UserRole) -> User:
    """
    Update a user's role (admin operation).

    Args:
        db (Session): Database session
        user (User): User object to update
        new_role (UserRole): New role to assign

    Returns:
        User: Updated user object

    Example:
        ```python
        updated_user = update_user_role(db, user, UserRole.FACILITY_MANAGER)
        print(f"New role: {updated_user.role}")
        ```

    Security:
        - This operation should only be called by admin endpoints
        - Role changes are permanent
        - Existing tokens with old role remain valid until expiration
    """
    user.role = new_role
    db.commit()
    db.refresh(user)
    return user


def reset_user_password(db: Session, user: User, new_password: str) -> User:
    """
    Reset a user's password (admin operation).

    Args:
        db (Session): Database session
        user (User): User object to update
        new_password (str): New plain text password (will be hashed)

    Returns:
        User: Updated user object

    Example:
        ```python
        user = reset_user_password(db, user, "NewSecurePass456")
        # User can now login with new password
        ```

    Security:
        - Password is hashed before storing
        - This operation should only be called by admin endpoints
        - User should be notified to change password after admin reset
        - All existing tokens remain valid (consider adding token revocation)
    """
    user.password_hash = hash_password(new_password)
    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user: User, soft_delete: bool = True) -> bool:
    """
    Delete a user (soft or hard delete).

    Args:
        db (Session): Database session
        user (User): User object to delete
        soft_delete (bool): If True, sets is_active=False. If False, permanently deletes.

    Returns:
        bool: True if successful

    Example:
        ```python
        # Soft delete (recommended)
        delete_user(db, user, soft_delete=True)

        # Hard delete (permanent)
        delete_user(db, user, soft_delete=False)
        ```

    Soft Delete (default):
        - Sets is_active=False
        - User data remains in database
        - User cannot login
        - Can be restored by setting is_active=True
        - Recommended for data retention and audit trails

    Hard Delete:
        - Permanently removes user from database
        - Cannot be undone
        - May cause foreign key issues if user has related data
        - Only use if absolutely necessary for compliance (GDPR, etc.)
    """
    if soft_delete:
        user.is_active = False
        db.commit()
    else:
        db.delete(user)
        db.commit()

    return True


def username_exists(db: Session, username: str) -> bool:
    """
    Check if a username already exists (including inactive users).

    Args:
        db (Session): Database session
        username (str): Username to check

    Returns:
        bool: True if username exists, False otherwise

    Example:
        ```python
        if username_exists(db, "john_doe"):
            print("Username is taken")
        else:
            print("Username is available")
        ```

    Note:
        Checks both active and inactive users to prevent username reuse.
    """
    return db.query(User).filter(User.username == username.lower()).first() is not None


def email_exists(db: Session, email: str) -> bool:
    """
    Check if an email already exists (including inactive users).

    Args:
        db (Session): Database session
        email (str): Email to check

    Returns:
        bool: True if email exists, False otherwise

    Example:
        ```python
        if email_exists(db, "john@example.com"):
            print("Email is already registered")
        else:
            print("Email is available")
        ```

    Note:
        Checks both active and inactive users to prevent email reuse.
    """
    return db.query(User).filter(User.email == email.lower()).first() is not None


def get_users_by_role(db: Session, role: UserRole) -> List[User]:
    """
    Retrieve all active users with a specific role.

    Args:
        db (Session): Database session
        role (UserRole): Role to filter by

    Returns:
        List[User]: List of users with the specified role

    Example:
        ```python
        admins = get_users_by_role(db, UserRole.ADMIN)
        print(f"Total admins: {len(admins)}")
        ```

    Use Cases:
        - List all admins
        - List all facility managers
        - Audit role assignments
    """
    return db.query(User).filter(User.role == role, User.is_active == True).all()


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    """
    Authenticate a user with username and password.

    Args:
        db (Session): Database session
        username (str): Username
        password (str): Plain text password

    Returns:
        User: Authenticated user object if credentials are valid, None otherwise

    Example:
        ```python
        user = authenticate_user(db, "john_doe", "SecurePass123")
        if user:
            print("Login successful!")
        else:
            print("Invalid credentials")
        ```

    Authentication Flow:
        1. Fetch user by username
        2. Check if user exists and is active
        3. Verify password hash
        4. Return user if valid, None otherwise

    Security:
        - Uses constant-time password comparison
        - Only active users can authenticate
        - Returns None for both invalid username and invalid password
          (prevents username enumeration attacks)
    """
    from app.auth import verify_password

    user = get_user_by_username(db, username)
    if not user:
        return None

    if not verify_password(password, user.password_hash):
        return None

    return user
