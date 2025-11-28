"""
Main FastAPI Application for Bookings Service

Port: 9003
Database: PostgreSQL (shared with other services)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlalchemy import text
import logging

from app.config import settings
from app.database import get_db, init_db
from app.routers import bookings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    logger.info(f"Starting {settings.service_name} on port {settings.service_port}")
    try:
        init_db()
        logger.info("Database tables initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}")
        raise
    yield
    logger.info(f"Shutting down {settings.service_name}")


app = FastAPI(
    title="Smart Meeting Room - Bookings Service",
    description="""
    **Bookings Service API** for managing room reservations.

    ## Features
    - ✅ Create, read, update, cancel bookings (REQ-3.1 to REQ-3.4)
    - ✅ Check room availability (REQ-3.5)
    - ✅ Booking history tracking (REQ-3.6)
    - ✅ Conflict detection
    - ✅ Inter-service communication with Rooms Service

    ## Authentication
    All endpoints require JWT token: `Authorization: Bearer <token>`
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    openapi_url="/openapi.json"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(bookings.router)


@app.get("/health", tags=["health"])
def health_check():
    """Health check endpoint."""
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
    """Root endpoint with service information."""
    return {
        "service": settings.service_name,
        "version": "1.0.0",
        "port": settings.service_port,
        "documentation": f"http://localhost:{settings.service_port}/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.service_port, reload=True)
