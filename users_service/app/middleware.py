"""
Middleware Module

Part II Enhancement: Auditing and Logging
Provides middleware for automatic request/response logging.
"""

import time
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from app.audit_logger import AuditLogger, get_client_ip
import logging

logger = logging.getLogger(__name__)


class AuditMiddleware(BaseHTTPMiddleware):
    """
    Middleware for automatic audit logging of all API requests.

    Part II Enhancement - Category 2: Advanced Security Measures
    Logs all incoming requests and outgoing responses for audit purposes.
    """

    async def dispatch(self, request: Request, call_next):
        """
        Process request and log audit information.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware/route handler

        Returns:
            HTTP response
        """
        # Start timer
        start_time = time.time()

        # Extract user information if available (from JWT token)
        user_id = None
        username = None

        # Check if user is authenticated (will be set by dependencies)
        if hasattr(request.state, "user"):
            user = request.state.user
            user_id = str(user.get("id")) if user.get("id") else None
            username = user.get("username")

        # Process request
        response = None
        error = None

        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as e:
            logger.error(f"Request processing error: {str(e)}")
            status_code = 500
            error = str(e)
            # Re-raise to let FastAPI handle it
            raise
        finally:
            # Calculate response time
            response_time_ms = (time.time() - start_time) * 1000

            # Log the request (skip health check endpoints to reduce noise)
            if not request.url.path.endswith("/health"):
                AuditLogger.log_request(
                    request=request,
                    user_id=user_id,
                    username=username,
                    status_code=status_code,
                    response_time_ms=response_time_ms,
                    error=error
                )

        return response
