"""
Audit Logging Module

Part II Enhancement: Auditing and Logging
Provides comprehensive audit logging for security and compliance.

Features:
- Request/Response logging
- Authentication event logging
- CRUD operation logging with before/after states
- Authorization failure logging
- Integration with Auditor role
"""

import logging
import json
from datetime import datetime
from typing import Optional, Dict, Any
from fastapi import Request, Response
import time

# Configure audit logger with detailed formatting
audit_logger = logging.getLogger("audit")
audit_logger.setLevel(logging.INFO)

# Create handlers if not already configured
if not audit_logger.handlers:
    # Console handler for development
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)

    # Detailed format for audit logs
    audit_formatter = logging.Formatter(
        '%(asctime)s - AUDIT - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(audit_formatter)
    audit_logger.addHandler(console_handler)

    # Prevent propagation to root logger (avoid duplicate logs)
    audit_logger.propagate = False


class AuditLogger:
    """
    Comprehensive audit logger for tracking all system events.

    Part II Enhancement - Category 2: Advanced Security Measures
    Implements detailed logging for security auditing and compliance.
    """

    @staticmethod
    def log_request(
        request: Request,
        user_id: Optional[str] = None,
        username: Optional[str] = None,
        status_code: Optional[int] = None,
        response_time_ms: Optional[float] = None,
        error: Optional[str] = None
    ) -> None:
        """
        Log API request details.

        Args:
            request: FastAPI request object
            user_id: User ID if authenticated
            username: Username if authenticated
            status_code: HTTP status code
            response_time_ms: Response time in milliseconds
            error: Error message if any
        """
        log_data = {
            "event_type": "API_REQUEST",
            "timestamp": datetime.utcnow().isoformat(),
            "method": request.method,
            "path": str(request.url.path),
            "query_params": dict(request.query_params) if request.query_params else None,
            "client_ip": request.client.host if request.client else None,
            "user_agent": request.headers.get("user-agent"),
            "user_id": user_id,
            "username": username,
            "status_code": status_code,
            "response_time_ms": round(response_time_ms, 2) if response_time_ms else None,
            "error": error
        }

        # Determine log level based on status code
        if error or (status_code and status_code >= 500):
            audit_logger.error(json.dumps(log_data))
        elif status_code and status_code >= 400:
            audit_logger.warning(json.dumps(log_data))
        else:
            audit_logger.info(json.dumps(log_data))

    @staticmethod
    def log_authentication(
        event: str,
        username: str,
        success: bool,
        ip_address: Optional[str] = None,
        reason: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> None:
        """
        Log authentication events.

        Args:
            event: Event type (LOGIN, LOGOUT, TOKEN_REFRESH, etc.)
            username: Username attempting authentication
            success: Whether authentication was successful
            ip_address: Client IP address
            reason: Reason for failure if not successful
            user_id: User ID if authentication succeeded
        """
        log_data = {
            "event_type": f"AUTH_{event}",
            "timestamp": datetime.utcnow().isoformat(),
            "username": username,
            "user_id": user_id,
            "success": success,
            "ip_address": ip_address,
            "reason": reason
        }

        if success:
            audit_logger.info(json.dumps(log_data))
        else:
            audit_logger.warning(json.dumps(log_data))

    @staticmethod
    def log_authorization_failure(
        user_id: str,
        username: str,
        required_role: str,
        actual_role: str,
        endpoint: str,
        ip_address: Optional[str] = None
    ) -> None:
        """
        Log authorization failures (permission denied events).

        Args:
            user_id: User ID attempting access
            username: Username attempting access
            required_role: Role required for access
            actual_role: User's actual role
            endpoint: Endpoint being accessed
            ip_address: Client IP address
        """
        log_data = {
            "event_type": "AUTHORIZATION_FAILURE",
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": user_id,
            "username": username,
            "required_role": required_role,
            "actual_role": actual_role,
            "endpoint": endpoint,
            "ip_address": ip_address
        }

        audit_logger.warning(json.dumps(log_data))

    @staticmethod
    def log_crud_operation(
        operation: str,
        resource_type: str,
        resource_id: str,
        user_id: str,
        username: str,
        before_state: Optional[Dict[str, Any]] = None,
        after_state: Optional[Dict[str, Any]] = None,
        success: bool = True,
        error: Optional[str] = None
    ) -> None:
        """
        Log CRUD operations with before/after states.

        Args:
            operation: Operation type (CREATE, READ, UPDATE, DELETE)
            resource_type: Type of resource (USER, ROOM, BOOKING, REVIEW)
            resource_id: ID of the resource
            user_id: User performing the operation
            username: Username performing the operation
            before_state: Resource state before operation
            after_state: Resource state after operation
            success: Whether operation succeeded
            error: Error message if failed
        """
        log_data = {
            "event_type": f"CRUD_{operation}",
            "timestamp": datetime.utcnow().isoformat(),
            "resource_type": resource_type,
            "resource_id": resource_id,
            "user_id": user_id,
            "username": username,
            "success": success,
            "error": error
        }

        # Include before/after states for UPDATE and DELETE operations
        if operation == "UPDATE" and before_state and after_state:
            # Calculate what changed
            changes = {}
            for key in after_state:
                if key in before_state and before_state[key] != after_state[key]:
                    changes[key] = {
                        "before": before_state[key],
                        "after": after_state[key]
                    }
            log_data["changes"] = changes
        elif operation == "DELETE" and before_state:
            log_data["deleted_data"] = before_state
        elif operation == "CREATE" and after_state:
            log_data["created_data"] = after_state

        if success:
            audit_logger.info(json.dumps(log_data))
        else:
            audit_logger.error(json.dumps(log_data))

    @staticmethod
    def log_security_event(
        event_type: str,
        severity: str,
        description: str,
        user_id: Optional[str] = None,
        username: Optional[str] = None,
        ip_address: Optional[str] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log security-related events.

        Args:
            event_type: Type of security event
            severity: Event severity (INFO, WARNING, ERROR, CRITICAL)
            description: Event description
            user_id: Associated user ID
            username: Associated username
            ip_address: Client IP address
            additional_data: Additional event data
        """
        log_data = {
            "event_type": f"SECURITY_{event_type}",
            "timestamp": datetime.utcnow().isoformat(),
            "severity": severity,
            "description": description,
            "user_id": user_id,
            "username": username,
            "ip_address": ip_address
        }

        if additional_data:
            log_data["additional_data"] = additional_data

        # Log at appropriate level based on severity
        if severity == "CRITICAL":
            audit_logger.critical(json.dumps(log_data))
        elif severity == "ERROR":
            audit_logger.error(json.dumps(log_data))
        elif severity == "WARNING":
            audit_logger.warning(json.dumps(log_data))
        else:
            audit_logger.info(json.dumps(log_data))


def get_client_ip(request: Request) -> Optional[str]:
    """Extract client IP address from request."""
    if request.client:
        return request.client.host
    return None


def sanitize_for_logging(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Remove sensitive fields from data before logging.

    Args:
        data: Dictionary to sanitize

    Returns:
        Sanitized dictionary
    """
    sensitive_fields = {"password", "password_hash", "token", "secret", "api_key"}

    if not isinstance(data, dict):
        return data

    sanitized = {}
    for key, value in data.items():
        if key.lower() in sensitive_fields:
            sanitized[key] = "***REDACTED***"
        elif isinstance(value, dict):
            sanitized[key] = sanitize_for_logging(value)
        else:
            sanitized[key] = value

    return sanitized
