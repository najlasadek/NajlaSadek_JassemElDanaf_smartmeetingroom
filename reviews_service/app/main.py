"""Main FastAPI Application for Reviews Service - Port 9004"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlalchemy import text
import logging

from app.config import settings
from app.database import get_db, init_db
from app.routers import reviews

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.service_name} on port {settings.service_port}")
    try:
        init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"DB init failed: {e}")
        raise
    yield
    logger.info(f"Shutting down {settings.service_name}")

app = FastAPI(
    title="Smart Meeting Room - Reviews Service",
    description="Reviews Service API for room feedback and moderation (REQ-4)",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs"
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(reviews.router)

@app.get("/health", tags=["health"])
def health_check():
    try:
        db = next(get_db())
        db.execute(text("SELECT 1"))
        db.close()
        db_status = "connected"
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        db_status = "disconnected"
    return {"service": settings.service_name, "version": "1.0.0", "status": "healthy" if db_status == "connected" else "unhealthy", "database": db_status, "port": settings.service_port}

@app.get("/", tags=["root"])
def root():
    return {"service": settings.service_name, "version": "1.0.0", "port": settings.service_port, "documentation": f"http://localhost:{settings.service_port}/docs"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.service_port, reload=True)
