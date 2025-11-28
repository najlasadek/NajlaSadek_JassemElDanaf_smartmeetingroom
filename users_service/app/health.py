"""
Advanced Health Check Module

Part II Enhancement: Enhanced Health Checks
Provides detailed health status including:
- Database connectivity
- Service uptime
- Memory usage
- CPU usage
- Response time metrics
"""

import psutil
import time
from datetime import datetime, timedelta
from sqlalchemy import text
from app.database import get_db
import logging

logger = logging.getLogger(__name__)

# Track service start time
START_TIME = datetime.now()


class HealthChecker:
    """
    Advanced health checker with system metrics and dependency monitoring.

    Part II Enhancement - Category 4: Scalability and Reliability
    Implements comprehensive health checks for monitoring service availability.
    """

    @staticmethod
    def get_uptime() -> dict:
        """
        Get service uptime.

        Returns:
            dict: Uptime in seconds and human-readable format
        """
        uptime_seconds = (datetime.now() - START_TIME).total_seconds()
        uptime_str = str(timedelta(seconds=int(uptime_seconds)))

        return {
            "seconds": uptime_seconds,
            "formatted": uptime_str
        }

    @staticmethod
    def get_memory_usage() -> dict:
        """
        Get current memory usage of the service.

        Returns:
            dict: Memory usage statistics
        """
        try:
            process = psutil.Process()
            memory_info = process.memory_info()

            return {
                "rss_mb": round(memory_info.rss / 1024 / 1024, 2),  # Resident Set Size in MB
                "vms_mb": round(memory_info.vms / 1024 / 1024, 2),  # Virtual Memory Size in MB
                "percent": round(process.memory_percent(), 2)
            }
        except Exception as e:
            logger.error(f"Failed to get memory usage: {str(e)}")
            return {"error": str(e)}

    @staticmethod
    def get_cpu_usage() -> dict:
        """
        Get current CPU usage.

        Returns:
            dict: CPU usage statistics
        """
        try:
            process = psutil.Process()
            cpu_percent = process.cpu_percent(interval=0.1)

            return {
                "percent": round(cpu_percent, 2),
                "num_threads": process.num_threads()
            }
        except Exception as e:
            logger.error(f"Failed to get CPU usage: {str(e)}")
            return {"error": str(e)}

    @staticmethod
    def check_database(db) -> dict:
        """
        Check database connectivity and response time.

        Args:
            db: Database session

        Returns:
            dict: Database health status with response time
        """
        try:
            start_time = time.time()
            db.execute(text("SELECT 1"))
            response_time = round((time.time() - start_time) * 1000, 2)  # Convert to milliseconds

            return {
                "status": "connected",
                "response_time_ms": response_time
            }
        except Exception as e:
            logger.error(f"Database health check failed: {str(e)}")
            return {
                "status": "disconnected",
                "error": str(e)
            }

    @staticmethod
    def get_comprehensive_health(service_name: str, port: int) -> dict:
        """
        Get comprehensive health check report.

        Args:
            service_name: Name of the service
            port: Service port number

        Returns:
            dict: Complete health report
        """
        # Get database health
        try:
            db = next(get_db())
            db_health = HealthChecker.check_database(db)
            db.close()
        except Exception as e:
            logger.error(f"Failed to get database session: {str(e)}")
            db_health = {"status": "error", "error": str(e)}

        # Determine overall status
        is_healthy = db_health.get("status") == "connected"

        health_report = {
            "service": service_name,
            "version": "1.0.0",
            "status": "healthy" if is_healthy else "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "port": port,
            "uptime": HealthChecker.get_uptime(),
            "database": db_health,
            "resources": {
                "memory": HealthChecker.get_memory_usage(),
                "cpu": HealthChecker.get_cpu_usage()
            }
        }

        return health_report


def get_simple_health(service_name: str) -> dict:
    """
    Simple health check (backward compatible).

    Args:
        service_name: Name of the service

    Returns:
        dict: Basic health status
    """
    try:
        db = next(get_db())
        db.execute(text("SELECT 1"))
        db.close()
        status = "healthy"
    except Exception:
        status = "unhealthy"

    return {
        "service": service_name,
        "status": status,
        "version": "1.0.0"
    }
