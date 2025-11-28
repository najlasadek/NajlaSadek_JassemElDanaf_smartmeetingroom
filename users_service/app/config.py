"""
Configuration Module for Users Service

This module handles environment variables and application configuration
using pydantic-settings for type safety and validation.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    Attributes:
        database_url (str): PostgreSQL database connection URL
        secret_key (str): Secret key for JWT token signing
        algorithm (str): JWT algorithm (default: HS256)
        access_token_expire_minutes (int): JWT token expiration time in minutes
        service_name (str): Name of the service
        service_port (int): Port number for the service
        default_admin_username (str): Default admin username
        default_admin_password (str): Default admin password
        default_admin_email (str): Default admin email
        default_admin_name (str): Default admin full name
    """

    # Database
    database_url: str = "postgresql://postgres:postgres@localhost:5432/smartmeetingroom"

    # JWT Configuration
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Service Configuration
    service_name: str = "users_service"
    service_port: int = 8001

    # Default Admin
    default_admin_username: str = "admin"
    default_admin_password: str = "Admin@123"
    default_admin_email: str = "admin@smartmeetingroom.com"
    default_admin_name: str = "System Administrator"

    class Config:
        """Pydantic configuration"""
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
