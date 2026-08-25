"""
Error handling middleware for Flask application.

This module implements Flask error handlers that map exceptions to JSON error
responses per architecture Section 10.1 (Error Response Format) and Section 10.3
(Exception Handling Flow).

All error responses follow the format: {"error": "message", "code": "ERROR_CODE"}

Requirements:
    FR-16: Error responses in JSON format with error and code fields
    FR-17: Appropriate error codes for validation failures

Architecture Reference:
    - Section 10.1: Error Response Format
    - Section 10.2: Error Code Catalog
    - Section 10.3: Exception Handling Flow
"""

import logging
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
from src.exceptions import AppException, InternalError

# Configure logging
logger = logging.getLogger(__name__)


def register_error_handlers(app: Flask) -> None:
    """
    Register error handlers for Flask application.

    This function registers error handlers using @app.errorhandler() decorators
    to catch and format exceptions into standardized JSON responses.

    Error Handler Priority:
    1. AppException and subclasses (custom application errors)
    2. HTTPException (Flask/Werkzeug HTTP errors like 404, 405)
    3. Generic Exception (unexpected errors)

    Args:
        app: Flask application instance

    Example:
        >>> app = Flask(__name__)
        >>> register_error_handlers(app)
    """

    @app.errorhandler(AppException)
    def handle_app_exception(error: AppException):
        """
        Handle custom application exceptions.

        Maps AppException instances (and subclasses) to JSON error responses
        with appropriate HTTP status codes and error codes.

        Args:
            error: AppException instance with http_status, error_code, message

        Returns:
            tuple: (JSON response, HTTP status code)

        Example Response:
            {"error": "Username already exists", "code": "USERNAME_EXISTS"}
            Status: 409
        """
        # Extract error details from exception
        response = {
            "error": error.message,
            "code": error.error_code
        }

        # Log errors for monitoring (but don't log stack traces for expected errors)
        if error.http_status >= 500:
            # 500-level errors are unexpected, log with ERROR level
            logger.error(
                f"AppException: {error.error_code} - {error.message}",
                exc_info=True  # Include stack trace in logs
            )
        else:
            # 400-level errors are expected client errors, log at INFO level
            logger.info(f"AppException: {error.error_code} - {error.message}")

        return jsonify(response), error.http_status

    @app.errorhandler(HTTPException)
    def handle_http_exception(error: HTTPException):
        """
        Handle Flask/Werkzeug HTTP exceptions (404, 405, etc.).

        Converts standard HTTP exceptions to consistent JSON error format.

        Args:
            error: HTTPException instance (e.g., NotFound, MethodNotAllowed)

        Returns:
            tuple: (JSON response, HTTP status code)

        Example Response:
            {"error": "The requested URL was not found", "code": "NOT_FOUND"}
            Status: 404
        """
        # Map HTTP status codes to error codes
        error_code_map = {
            400: "BAD_REQUEST",
            404: "NOT_FOUND",
            405: "METHOD_NOT_ALLOWED",
            500: "INTERNAL_ERROR",
            503: "SERVICE_UNAVAILABLE"
        }

        error_code = error_code_map.get(error.code, "HTTP_ERROR")

        response = {
            "error": error.description or str(error),
            "code": error_code
        }

        # Log 500-level HTTP errors with stack trace
        if error.code >= 500:
            logger.error(
                f"HTTPException: {error.code} - {error.description}",
                exc_info=True
            )
        else:
            logger.info(f"HTTPException: {error.code} - {error.description}")

        return jsonify(response), error.code

    @app.errorhandler(Exception)
    def handle_generic_exception(error: Exception):
        """
        Handle unexpected generic exceptions.

        This is the catch-all handler for any exception not caught by more
        specific handlers. Always returns 500 Internal Server Error.

        Security Note: Stack traces are logged but NEVER exposed in responses
        to prevent information disclosure.

        Args:
            error: Any uncaught exception

        Returns:
            tuple: (JSON response, HTTP status code)

        Example Response:
            {"error": "An internal error occurred", "code": "INTERNAL_ERROR"}
            Status: 500
        """
        # Log unexpected errors with full stack trace
        logger.error(
            f"Unexpected exception: {type(error).__name__} - {str(error)}",
            exc_info=True  # Include full stack trace in logs
        )

        # Convert to InternalError for consistent handling
        internal_error = InternalError("An internal error occurred")

        response = {
            "error": internal_error.message,
            "code": internal_error.error_code
        }

        # Never expose stack traces or exception details in responses (security)
        return jsonify(response), internal_error.http_status

    logger.info("Error handlers registered successfully")
