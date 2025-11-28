"""
Configuration Module for Rooms Service

Handles environment variables and application configuration.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    Attributes:
        database_url (str): PostgreSQL database connection URL
        secret_key (str): Secret key for JWT token validation
        algorithm (str): JWT algorithm
        service_name (str): Name of the service
        service_port (int): Port number for the service
        users_service_url (str): URL of Users Service for auth validation
    """

    # Database
    database_url: str = "postgresql://postgres:postgres@localhost:9432/smartmeetingroom"

    # JWT Configuration (for validating tokens from Users Service)
    secret_key: str
    algorithm: str = "HS256"

    # Service Configuration
    service_name: str = "rooms_service"
    service_port: int = 9002

    # Inter-service URLs
    users_service_url: str = "http://localhost:9001"

    class Config:
        """Pydantic configuration"""
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
