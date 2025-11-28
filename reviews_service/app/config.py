"""Configuration Module for Reviews Service"""
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    secret_key: str
    algorithm: str = "HS256"
    service_name: str = "reviews_service"
    service_port: int = 9004
    users_service_url: str = "http://users_service:9001"
    rooms_service_url: str = "http://rooms_service:9002"

    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
