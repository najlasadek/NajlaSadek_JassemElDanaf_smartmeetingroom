"""
Configuration Module for Bookings Service

Manages environment variables and application settings.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    Attributes:
        database_url (str): PostgreSQL connection string
        secret_key (str): JWT secret key (shared with Users Service)
        algorithm (str): JWT algorithm (default: HS256)
        service_name (str): Service identifier
        service_port (int): Service port number
        users_service_url (str): Users Service base URL
        rooms_service_url (str): Rooms Service base URL
    """

    # Database
    database_url: str

    # JWT Authentication
    secret_key: str
    algorithm: str = "HS256"

    # Service Configuration
    service_name: str = "bookings_service"
    service_port: int = 9003

    # Inter-service Communication
    users_service_url: str = "http://users_service:9001"
    rooms_service_url: str = "http://rooms_service:9002"

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
