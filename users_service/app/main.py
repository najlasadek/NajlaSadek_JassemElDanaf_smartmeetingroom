"""
Main FastAPI Application for Users Service

This is the entry point for the Users Service microservice.
It initializes the FastAPI app, database, routers, and creates default admin user.

Part II Enhancement: Auditing and Logging
Integrated comprehensive audit logging middleware.
"""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
import logging
from app.database import init_db, get_db
from app.routers import auth, users
from app.config import settings
from app.models import UserRole
from app.schemas import UserRegisterRequest
from app.crud import create_user, get_user_by_username
from app.middleware import AuditMiddleware

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_default_admin():
    """
    Create default admin user if it doesn't exist.

    This function runs on application startup to ensure there's always
    at least one admin account available.

    Admin credentials are configured in environment variables:
    - DEFAULT_ADMIN_USERNAME
    - DEFAULT_ADMIN_PASSWORD
    - DEFAULT_ADMIN_EMAIL
    - DEFAULT_ADMIN_NAME
    """
    try:
        db = next(get_db())

        # Check if admin already exists
        existing_admin = get_user_by_username(db, settings.default_admin_username)

        if not existing_admin:
            # Create default admin
            admin_data = UserRegisterRequest(
                username=settings.default_admin_username,
                email=settings.default_admin_email,
                password=settings.default_admin_password,
                name=settings.default_admin_name,
                role=UserRole.ADMIN
            )

            admin_user = create_user(db, admin_data)

            if admin_user:
                logger.info(f"✓ Default admin user created: {admin_user.username}")
            else:
                logger.error("✗ Failed to create default admin user")
        else:
            logger.info(f"✓ Admin user already exists: {existing_admin.username}")

        db.close()

    except Exception as e:
        logger.error(f"✗ Error creating default admin: {str(e)}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler for startup and shutdown events.

    Startup:
        - Initialize database tables
        - Create default admin user

    Shutdown:
        - Cleanup resources (if needed)
    """
    # Startup
    logger.info("=" * 60)
    logger.info("Starting Users Service...")
    logger.info("=" * 60)

    try:
        # Initialize database
        logger.info("Initializing database...")
        init_db()
        logger.info("✓ Database initialized successfully")

        # Create default admin
        logger.info("Creating default admin user...")
        create_default_admin()

        logger.info("=" * 60)
        logger.info(f"✓ Users Service started successfully on port {settings.service_port}")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"✗ Startup error: {str(e)}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down Users Service...")


# Create FastAPI application
app = FastAPI(
    title="Smart Meeting Room - Users Service",
    description="""
    Users Service for Smart Meeting Room Management System.

    This microservice handles:
    - User registration and authentication
    - User profile management
    - Role-based access control (RBAC)
    - JWT token generation and validation

    ## Authentication
    Most endpoints require JWT authentication. Include the token in the Authorization header:
    ```
    Authorization: Bearer <your_jwt_token>
    ```

    ## User Roles
    - **admin**: Full system access
    - **regular_user**: Standard user permissions
    - **facility_manager**: Room management permissions
    - **moderator**: Review moderation permissions
    - **auditor**: Read-only access
    - **service_account**: Inter-service communication

    ## Default Admin Account
    - Username: `admin`
    - Password: `Admin@123`
    - **Important**: Change this password after first login!
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)


# Part II Enhancement: Auditing and Logging
# Add audit middleware to log all API requests
app.add_middleware(AuditMiddleware)

# Include routers
app.include_router(auth.router)
app.include_router(users.router)


# Global exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Handle validation errors with consistent error response format.

    Returns structured error information for invalid request data.
    """
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join([str(loc) for loc in error["loc"]]),
            "message": error["msg"],
            "type": error["type"]
        })

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Request validation failed",
                "details": {"errors": errors}
            }
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """
    Handle unexpected exceptions with generic error response.

    Logs the error and returns a generic message to avoid exposing internals.
    """
    logger.error(f"Unexpected error: {str(exc)}", exc_info=True)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred",
                "details": {}
            }
        }
    )


# Root endpoint
@app.get(
    "/",
    tags=["Health"],
    summary="Service health check",
    description="Check if the Users Service is running and healthy"
)
def root():
    """
    Root endpoint for health check.

    Returns basic service information and status.
    """
    return {
        "service": settings.service_name,
        "version": "1.0.0",
        "status": "healthy",
        "message": "Users Service is running"
    }


@app.get(
    "/health",
    tags=["Health"],
    summary="Advanced health check with system metrics",
    description="""
    **Part II Enhancement: Advanced Health Checks**

    Comprehensive health check endpoint with:
    - Database connectivity and response time
    - Service uptime tracking
    - Memory usage (RSS, VMS, percentage)
    - CPU usage and thread count
    - Timestamp and version info

    Used by Docker health checks, load balancers, and monitoring systems.
    """
)
def health_check():
    """
    Advanced health check endpoint with comprehensive system metrics.

    **Part II Enhancement - Category 4: Scalability and Reliability**

    Returns:
        dict: Comprehensive health report including:
            - Service status (healthy/unhealthy)
            - Database connectivity with response time
            - Uptime in seconds and formatted string
            - Memory usage (RSS, VMS, percentage)
            - CPU usage and thread count
            - Timestamp and version

    This endpoint can be used by:
    - Docker health checks (docker-compose.yml)
    - Load balancers (HAProxy, Nginx)
    - Monitoring systems (Prometheus, Grafana)
    - Orchestration platforms (Kubernetes)
    """
    from app.health import HealthChecker

    return HealthChecker.get_comprehensive_health(
        service_name=settings.service_name,
        port=settings.service_port
    )


# CORS middleware (if needed for frontend in future)
# Uncomment if you need to allow cross-origin requests
"""
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
"""


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.service_port,
        reload=True,  # Auto-reload on code changes (development only)
        log_level="info"
    )
