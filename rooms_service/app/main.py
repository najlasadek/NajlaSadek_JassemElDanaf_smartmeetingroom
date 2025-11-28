"""
Main FastAPI Application for Rooms Service

Port: 9002
Database: PostgreSQL (shared with other services)
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlalchemy import text
import logging

from app.config import settings
from app.database import engine, get_db, init_db
from app.routers import rooms

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan events.

    Startup:
        - Initialize database tables
        - Log service startup

    Shutdown:
        - Clean up resources
        - Log service shutdown
    """
    # Startup
    logger.info(f"Starting {settings.service_name} on port {settings.service_port}")
    logger.info(f"Database URL: {settings.database_url.split('@')[1] if '@' in settings.database_url else 'N/A'}")

    try:
        init_db()
        logger.info("Database tables initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}")
        raise

    yield

    # Shutdown
    logger.info(f"Shutting down {settings.service_name}")


# Create FastAPI application
app = FastAPI(
    title="Smart Meeting Room - Rooms Service",
    description="""
    **Rooms Service API** for managing meeting rooms.

    ## Features
    - ✅ Create, read, update, delete rooms (REQ-2.1, REQ-2.2, REQ-2.3)
    - ✅ Search available rooms by capacity, equipment, location (REQ-2.4)
    - ✅ Toggle room availability status (REQ-2.5)
    - ✅ Role-based access control (RBAC)
    - ✅ JWT authentication

    ## Roles & Permissions
    - **Admin**: Full CRUD on rooms
    - **Facility Manager**: Full CRUD on rooms
    - **Regular User**: Read-only (list, search, view)
    - **Moderator**: Read-only
    - **Auditor**: Read-only
    - **Service Account**: Read-only (for inter-service communication)

    ## Authentication
    All endpoints require JWT token in `Authorization: Bearer <token>` header.
    Get token from Users Service at `http://localhost:9001/api/v1/auth/login`.

    ## Database
    - PostgreSQL on port 9432
    - Shared database: `smartmeetingroom`
    - Table: `rooms`
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(rooms.router)


# ==================== HEALTH CHECK ====================

@app.get("/health", tags=["health"])
def health_check():
    """
    Health check endpoint for Docker and monitoring.

    Returns:
        dict: Service health status including database connectivity

    Example Response:
        ```json
        {
            "service": "rooms_service",
            "version": "1.0.0",
            "status": "healthy",
            "database": "connected",
            "port": 9002
        }
        ```
    """
    try:
        db = next(get_db())
        db.execute(text("SELECT 1"))
        db.close()
        db_status = "connected"
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        db_status = "disconnected"

    return {
        "service": settings.service_name,
        "version": "1.0.0",
        "status": "healthy" if db_status == "connected" else "unhealthy",
        "database": db_status,
        "port": settings.service_port
    }


@app.get("/", tags=["root"])
def root():
    """
    Root endpoint with service information.

    Returns:
        dict: Service metadata and links
    """
    return {
        "service": settings.service_name,
        "version": "1.0.0",
        "description": "Smart Meeting Room - Rooms Service API",
        "port": settings.service_port,
        "documentation": f"http://localhost:{settings.service_port}/docs",
        "health_check": f"http://localhost:{settings.service_port}/health",
        "endpoints": {
            "list_rooms": "GET /api/v1/rooms",
            "get_room": "GET /api/v1/rooms/{room_id}",
            "search_rooms": "POST /api/v1/rooms/search",
            "create_room": "POST /api/v1/rooms",
            "update_room": "PUT /api/v1/rooms/{room_id}",
            "delete_room": "DELETE /api/v1/rooms/{room_id}",
            "toggle_availability": "PATCH /api/v1/rooms/{room_id}/availability"
        }
    }


# ==================== EXCEPTION HANDLERS ====================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for unhandled errors.

    Args:
        request (Request): FastAPI request object
        exc (Exception): Raised exception

    Returns:
        JSONResponse: Standardized error response
    """
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)

    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred",
                "details": str(exc) if settings.service_name == "rooms_service" else "Please contact support"
            }
        }
    )


# ==================== STARTUP MESSAGE ====================

@app.on_event("startup")
async def startup_message():
    """Log startup message with service details."""
    logger.info("=" * 60)
    logger.info(f"  {settings.service_name.upper()} - STARTED")
    logger.info("=" * 60)
    logger.info(f"  Port: {settings.service_port}")
    logger.info(f"  Docs: http://localhost:{settings.service_port}/docs")
    logger.info(f"  Health: http://localhost:{settings.service_port}/health")
    logger.info("=" * 60)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.service_port,
        reload=True,
        log_level="info"
    )
