"""
Custom exception classes for application-specific errors.

This module defines the exception hierarchy for the User Registration and Login API,
mapping application errors to HTTP status codes and machine-readable error codes.

Architecture Reference: Section 10.2 (Error Code Catalog)
Requirements: FR-16, FR-17
"""


class AppException(Exception):
    """
    Base exception for all application-specific errors.

    All custom exceptions inherit from this base class and include:
    - http_status: HTTP status code for the error response
    - error_code: Machine-readable error code
    - message: Human-readable error message
    """

    def __init__(self, message: str, http_status: int = 500, error_code: str = "INTERNAL_ERROR"):
        """
        Initialize the application exception.

        Args:
            message: Human-readable error message
            http_status: HTTP status code (default: 500)
            error_code: Machine-readable error code (default: INTERNAL_ERROR)
        """
        super().__init__(message)
        self.message = message
        self.http_status = http_status
        self.error_code = error_code


# ===== Validation Errors (400 Bad Request) =====

class ValidationError(AppException):
    """Base class for all input validation errors."""

    def __init__(self, message: str, error_code: str = "VALIDATION_ERROR"):
        """
        Initialize a validation error.

        Args:
            message: Human-readable error message
            error_code: Machine-readable error code (default: VALIDATION_ERROR)
        """
        super().__init__(message=message, http_status=400, error_code=error_code)


class MissingFieldError(ValidationError):
    """Raised when a required field is missing or empty in the request."""

    def __init__(self, field_name: str = None):
        """
        Initialize a missing field error.

        Args:
            field_name: Name of the missing field (optional)
        """
        if field_name:
            message = f"Missing required field: {field_name}"
        else:
            message = "Missing required field"
        super().__init__(message=message, error_code="MISSING_FIELD")


class InvalidUsernameError(ValidationError):
    """Raised when username validation fails (FR-2)."""

    def __init__(self, message: str = "Username must be 3-20 alphanumeric characters or underscores"):
        """
        Initialize an invalid username error.

        Args:
            message: Custom error message (default: standard validation message)
        """
        super().__init__(message=message, error_code="INVALID_USERNAME")


class InvalidEmailError(ValidationError):
    """Raised when email validation fails (FR-3)."""

    def __init__(self, message: str = "Invalid email format"):
        """
        Initialize an invalid email error.

        Args:
            message: Custom error message (default: standard validation message)
        """
        super().__init__(message=message, error_code="INVALID_EMAIL")


class InvalidPasswordError(ValidationError):
    """Raised when password validation fails (FR-4)."""

    def __init__(self, message: str = "Password must be at least 8 characters with one letter and one number"):
        """
        Initialize an invalid password error.

        Args:
            message: Custom error message (default: standard validation message)
        """
        super().__init__(message=message, error_code="INVALID_PASSWORD")


# ===== Conflict Errors (409 Conflict) =====

class ConflictError(AppException):
    """Base class for resource conflict errors (uniqueness violations)."""

    def __init__(self, message: str, error_code: str = "CONFLICT"):
        """
        Initialize a conflict error.

        Args:
            message: Human-readable error message
            error_code: Machine-readable error code (default: CONFLICT)
        """
        super().__init__(message=message, http_status=409, error_code=error_code)


class UsernameExistsError(ConflictError):
    """Raised when attempting to create a user with an existing username (FR-6)."""

    def __init__(self, username: str = None):
        """
        Initialize a username exists error.

        Args:
            username: The duplicate username (optional, not exposed in message for security)
        """
        message = "Username already exists"
        super().__init__(message=message, error_code="USERNAME_EXISTS")


class EmailExistsError(ConflictError):
    """Raised when attempting to create a user with an existing email (FR-7)."""

    def __init__(self, email: str = None):
        """
        Initialize an email exists error.

        Args:
            email: The duplicate email (optional, not exposed in message for security)
        """
        message = "Email already registered"
        super().__init__(message=message, error_code="EMAIL_EXISTS")


class DuplicateResourceError(ConflictError):
    """Raised when attempting to create a resource that already exists."""

    def __init__(self, resource_type: str, message: str = None):
        """
        Initialize a duplicate resource error.

        Args:
            resource_type: Type of the resource (e.g., "user", "token")
            message: Custom error message (optional)
        """
        if message is None:
            message = f"{resource_type.capitalize()} already exists"
        super().__init__(message=message, error_code="DUPLICATE_RESOURCE")


# ===== Authentication Errors (401 Unauthorized) =====

class AuthenticationError(AppException):
    """Base class for authentication failures."""

    def __init__(self, message: str, error_code: str = "AUTHENTICATION_ERROR"):
        """
        Initialize an authentication error.

        Args:
            message: Human-readable error message
            error_code: Machine-readable error code (default: AUTHENTICATION_ERROR)
        """
        super().__init__(message=message, http_status=401, error_code=error_code)


class InvalidCredentialsError(AuthenticationError):
    """Raised when login credentials are invalid (FR-15)."""

    def __init__(self, message: str = "Invalid email or password"):
        """
        Initialize an invalid credentials error.

        Args:
            message: Custom error message (default: combined message to prevent enumeration)

        Architecture Reference: Section 6.3 (Username enumeration prevention)
        """
        super().__init__(message=message, error_code="INVALID_CREDENTIALS")


# ===== Database Errors (503 Service Unavailable) =====

class DatabaseError(AppException):
    """Base class for database-related errors."""

    def __init__(self, message: str, error_code: str = "DATABASE_ERROR"):
        """
        Initialize a database error.

        Args:
            message: Human-readable error message
            error_code: Machine-readable error code (default: DATABASE_ERROR)
        """
        super().__init__(message=message, http_status=503, error_code=error_code)


class DatabaseUnavailableError(DatabaseError):
    """Raised when the database is temporarily unavailable (SQLITE_BUSY)."""

    def __init__(self, message: str = "Database is temporarily unavailable. Please try again."):
        """
        Initialize a database unavailable error.

        Args:
            message: Custom error message (default: standard message)

        Architecture Reference: Section 8.2 (SQLITE_BUSY handling)
        """
        super().__init__(message=message, error_code="DATABASE_ERROR")


# ===== Internal Errors (500 Internal Server Error) =====

class InternalError(AppException):
    """Raised for unexpected internal server errors."""

    def __init__(self, message: str = "An internal error occurred"):
        """
        Initialize an internal error.

        Args:
            message: Custom error message (default: generic message)

        Note: Stack traces should be logged but not exposed in responses (security).
        """
        super().__init__(message=message, http_status=500, error_code="INTERNAL_ERROR")
