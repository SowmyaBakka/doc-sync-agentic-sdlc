"""
Unit tests for custom exception classes.

This test suite verifies that all exception classes have the correct
attributes (http_status, error_code, message) and follow the proper
inheritance hierarchy.

Architecture Reference: Section 10.2 (Error Code Catalog)
Requirements: FR-16, FR-17
"""

import pytest

from src.exceptions import (
    AppException,
    ValidationError,
    MissingFieldError,
    InvalidUsernameError,
    InvalidEmailError,
    InvalidPasswordError,
    ConflictError,
    UsernameExistsError,
    EmailExistsError,
    DuplicateResourceError,
    AuthenticationError,
    InvalidCredentialsError,
    DatabaseError,
    DatabaseUnavailableError,
    InternalError,
)


class TestAppException:
    """Tests for the base AppException class."""

    def test_app_exception_default_values(self):
        """Test AppException with default values."""
        exc = AppException("Test error")
        assert exc.message == "Test error"
        assert exc.http_status == 500
        assert exc.error_code == "INTERNAL_ERROR"
        assert str(exc) == "Test error"

    def test_app_exception_custom_values(self):
        """Test AppException with custom http_status and error_code."""
        exc = AppException("Custom error", http_status=400, error_code="CUSTOM_CODE")
        assert exc.message == "Custom error"
        assert exc.http_status == 400
        assert exc.error_code == "CUSTOM_CODE"

    def test_app_exception_is_exception(self):
        """Test that AppException inherits from Exception."""
        exc = AppException("Test error")
        assert isinstance(exc, Exception)


class TestValidationErrors:
    """Tests for validation error classes (400 Bad Request)."""

    def test_validation_error_base(self):
        """Test base ValidationError class."""
        exc = ValidationError("Invalid input")
        assert exc.message == "Invalid input"
        assert exc.http_status == 400
        assert exc.error_code == "VALIDATION_ERROR"
        assert isinstance(exc, AppException)

    def test_missing_field_error_with_field_name(self):
        """Test MissingFieldError with field name specified."""
        exc = MissingFieldError("username")
        assert exc.message == "Missing required field: username"
        assert exc.http_status == 400
        assert exc.error_code == "MISSING_FIELD"
        assert isinstance(exc, ValidationError)

    def test_missing_field_error_without_field_name(self):
        """Test MissingFieldError without field name."""
        exc = MissingFieldError()
        assert exc.message == "Missing required field"
        assert exc.http_status == 400
        assert exc.error_code == "MISSING_FIELD"

    def test_invalid_username_error_default_message(self):
        """Test InvalidUsernameError with default message."""
        exc = InvalidUsernameError()
        assert exc.message == "Username must be 3-20 alphanumeric characters or underscores"
        assert exc.http_status == 400
        assert exc.error_code == "INVALID_USERNAME"
        assert isinstance(exc, ValidationError)

    def test_invalid_username_error_custom_message(self):
        """Test InvalidUsernameError with custom message."""
        exc = InvalidUsernameError("Username too short")
        assert exc.message == "Username too short"
        assert exc.http_status == 400
        assert exc.error_code == "INVALID_USERNAME"

    def test_invalid_email_error_default_message(self):
        """Test InvalidEmailError with default message."""
        exc = InvalidEmailError()
        assert exc.message == "Invalid email format"
        assert exc.http_status == 400
        assert exc.error_code == "INVALID_EMAIL"
        assert isinstance(exc, ValidationError)

    def test_invalid_email_error_custom_message(self):
        """Test InvalidEmailError with custom message."""
        exc = InvalidEmailError("Email domain not allowed")
        assert exc.message == "Email domain not allowed"
        assert exc.http_status == 400
        assert exc.error_code == "INVALID_EMAIL"

    def test_invalid_password_error_default_message(self):
        """Test InvalidPasswordError with default message."""
        exc = InvalidPasswordError()
        assert exc.message == "Password must be at least 8 characters with one letter and one number"
        assert exc.http_status == 400
        assert exc.error_code == "INVALID_PASSWORD"
        assert isinstance(exc, ValidationError)

    def test_invalid_password_error_custom_message(self):
        """Test InvalidPasswordError with custom message."""
        exc = InvalidPasswordError("Password too weak")
        assert exc.message == "Password too weak"
        assert exc.http_status == 400
        assert exc.error_code == "INVALID_PASSWORD"


class TestConflictErrors:
    """Tests for conflict error classes (409 Conflict)."""

    def test_conflict_error_base(self):
        """Test base ConflictError class."""
        exc = ConflictError("Resource conflict")
        assert exc.message == "Resource conflict"
        assert exc.http_status == 409
        assert exc.error_code == "CONFLICT"
        assert isinstance(exc, AppException)

    def test_username_exists_error_without_username(self):
        """Test UsernameExistsError without username parameter."""
        exc = UsernameExistsError()
        assert exc.message == "Username already exists"
        assert exc.http_status == 409
        assert exc.error_code == "USERNAME_EXISTS"
        assert isinstance(exc, ConflictError)

    def test_username_exists_error_with_username(self):
        """Test UsernameExistsError with username parameter (not exposed in message)."""
        exc = UsernameExistsError("johndoe")
        assert exc.message == "Username already exists"
        assert exc.http_status == 409
        assert exc.error_code == "USERNAME_EXISTS"

    def test_email_exists_error_without_email(self):
        """Test EmailExistsError without email parameter."""
        exc = EmailExistsError()
        assert exc.message == "Email already registered"
        assert exc.http_status == 409
        assert exc.error_code == "EMAIL_EXISTS"
        assert isinstance(exc, ConflictError)

    def test_email_exists_error_with_email(self):
        """Test EmailExistsError with email parameter (not exposed in message)."""
        exc = EmailExistsError("john@example.com")
        assert exc.message == "Email already registered"
        assert exc.http_status == 409
        assert exc.error_code == "EMAIL_EXISTS"

    def test_duplicate_resource_error_default_message(self):
        """Test DuplicateResourceError with default message."""
        exc = DuplicateResourceError("user")
        assert exc.message == "User already exists"
        assert exc.http_status == 409
        assert exc.error_code == "DUPLICATE_RESOURCE"
        assert isinstance(exc, ConflictError)

    def test_duplicate_resource_error_custom_message(self):
        """Test DuplicateResourceError with custom message."""
        exc = DuplicateResourceError("token", "Token has already been used")
        assert exc.message == "Token has already been used"
        assert exc.http_status == 409
        assert exc.error_code == "DUPLICATE_RESOURCE"


class TestAuthenticationErrors:
    """Tests for authentication error classes (401 Unauthorized)."""

    def test_authentication_error_base(self):
        """Test base AuthenticationError class."""
        exc = AuthenticationError("Auth failed")
        assert exc.message == "Auth failed"
        assert exc.http_status == 401
        assert exc.error_code == "AUTHENTICATION_ERROR"
        assert isinstance(exc, AppException)

    def test_invalid_credentials_error_default_message(self):
        """Test InvalidCredentialsError with default message."""
        exc = InvalidCredentialsError()
        assert exc.message == "Invalid email or password"
        assert exc.http_status == 401
        assert exc.error_code == "INVALID_CREDENTIALS"
        assert isinstance(exc, AuthenticationError)

    def test_invalid_credentials_error_custom_message(self):
        """Test InvalidCredentialsError with custom message."""
        exc = InvalidCredentialsError("Account locked")
        assert exc.message == "Account locked"
        assert exc.http_status == 401
        assert exc.error_code == "INVALID_CREDENTIALS"

    def test_invalid_credentials_error_prevents_enumeration(self):
        """Test that default message doesn't reveal whether email or password was wrong."""
        exc = InvalidCredentialsError()
        # Message should be generic to prevent username enumeration
        assert "email" in exc.message.lower() and "password" in exc.message.lower()
        assert "not found" not in exc.message.lower()
        assert "incorrect" not in exc.message.lower()


class TestDatabaseErrors:
    """Tests for database error classes (503 Service Unavailable)."""

    def test_database_error_base(self):
        """Test base DatabaseError class."""
        exc = DatabaseError("Database connection failed")
        assert exc.message == "Database connection failed"
        assert exc.http_status == 503
        assert exc.error_code == "DATABASE_ERROR"
        assert isinstance(exc, AppException)

    def test_database_unavailable_error_default_message(self):
        """Test DatabaseUnavailableError with default message."""
        exc = DatabaseUnavailableError()
        assert exc.message == "Database is temporarily unavailable. Please try again."
        assert exc.http_status == 503
        assert exc.error_code == "DATABASE_ERROR"
        assert isinstance(exc, DatabaseError)

    def test_database_unavailable_error_custom_message(self):
        """Test DatabaseUnavailableError with custom message."""
        exc = DatabaseUnavailableError("Database locked")
        assert exc.message == "Database locked"
        assert exc.http_status == 503
        assert exc.error_code == "DATABASE_ERROR"


class TestInternalError:
    """Tests for internal error class (500 Internal Server Error)."""

    def test_internal_error_default_message(self):
        """Test InternalError with default message."""
        exc = InternalError()
        assert exc.message == "An internal error occurred"
        assert exc.http_status == 500
        assert exc.error_code == "INTERNAL_ERROR"
        assert isinstance(exc, AppException)

    def test_internal_error_custom_message(self):
        """Test InternalError with custom message."""
        exc = InternalError("Unexpected error in processing")
        assert exc.message == "Unexpected error in processing"
        assert exc.http_status == 500
        assert exc.error_code == "INTERNAL_ERROR"


class TestExceptionHierarchy:
    """Tests for exception inheritance hierarchy."""

    def test_validation_errors_inherit_from_validation_error(self):
        """Test that all validation errors inherit from ValidationError."""
        validation_errors = [
            MissingFieldError(),
            InvalidUsernameError(),
            InvalidEmailError(),
            InvalidPasswordError(),
        ]
        for exc in validation_errors:
            assert isinstance(exc, ValidationError)
            assert isinstance(exc, AppException)

    def test_conflict_errors_inherit_from_conflict_error(self):
        """Test that all conflict errors inherit from ConflictError."""
        conflict_errors = [
            UsernameExistsError(),
            EmailExistsError(),
            DuplicateResourceError("user"),
        ]
        for exc in conflict_errors:
            assert isinstance(exc, ConflictError)
            assert isinstance(exc, AppException)

    def test_auth_errors_inherit_from_authentication_error(self):
        """Test that all auth errors inherit from AuthenticationError."""
        auth_errors = [
            InvalidCredentialsError(),
        ]
        for exc in auth_errors:
            assert isinstance(exc, AuthenticationError)
            assert isinstance(exc, AppException)

    def test_database_errors_inherit_from_database_error(self):
        """Test that all database errors inherit from DatabaseError."""
        db_errors = [
            DatabaseUnavailableError(),
        ]
        for exc in db_errors:
            assert isinstance(exc, DatabaseError)
            assert isinstance(exc, AppException)

    def test_all_custom_exceptions_inherit_from_app_exception(self):
        """Test that all custom exceptions inherit from AppException."""
        all_exceptions = [
            ValidationError("test"),
            MissingFieldError(),
            InvalidUsernameError(),
            InvalidEmailError(),
            InvalidPasswordError(),
            ConflictError("test"),
            UsernameExistsError(),
            EmailExistsError(),
            DuplicateResourceError("user"),
            AuthenticationError("test"),
            InvalidCredentialsError(),
            DatabaseError("test"),
            DatabaseUnavailableError(),
            InternalError(),
        ]
        for exc in all_exceptions:
            assert isinstance(exc, AppException)
            assert isinstance(exc, Exception)


class TestErrorCodesToHttpStatusMapping:
    """Tests to verify error codes map to correct HTTP status codes."""

    def test_validation_errors_return_400(self):
        """Test that all validation errors return 400 Bad Request."""
        validation_errors = [
            ValidationError("test"),
            MissingFieldError(),
            InvalidUsernameError(),
            InvalidEmailError(),
            InvalidPasswordError(),
        ]
        for exc in validation_errors:
            assert exc.http_status == 400

    def test_conflict_errors_return_409(self):
        """Test that all conflict errors return 409 Conflict."""
        conflict_errors = [
            ConflictError("test"),
            UsernameExistsError(),
            EmailExistsError(),
            DuplicateResourceError("user"),
        ]
        for exc in conflict_errors:
            assert exc.http_status == 409

    def test_auth_errors_return_401(self):
        """Test that all auth errors return 401 Unauthorized."""
        auth_errors = [
            AuthenticationError("test"),
            InvalidCredentialsError(),
        ]
        for exc in auth_errors:
            assert exc.http_status == 401

    def test_database_errors_return_503(self):
        """Test that all database errors return 503 Service Unavailable."""
        db_errors = [
            DatabaseError("test"),
            DatabaseUnavailableError(),
        ]
        for exc in db_errors:
            assert exc.http_status == 503

    def test_internal_error_returns_500(self):
        """Test that internal error returns 500 Internal Server Error."""
        exc = InternalError()
        assert exc.http_status == 500


class TestErrorCodesMatchArchitecture:
    """Tests to verify error codes match the architecture specification (Section 10.2)."""

    def test_error_codes_match_architecture_catalog(self):
        """Test that error codes match the architecture error catalog exactly."""
        # Architecture Section 10.2 Error Code Catalog
        expected_mappings = {
            "MISSING_FIELD": (MissingFieldError(), 400),
            "INVALID_USERNAME": (InvalidUsernameError(), 400),
            "INVALID_EMAIL": (InvalidEmailError(), 400),
            "INVALID_PASSWORD": (InvalidPasswordError(), 400),
            "USERNAME_EXISTS": (UsernameExistsError(), 409),
            "EMAIL_EXISTS": (EmailExistsError(), 409),
            "INVALID_CREDENTIALS": (InvalidCredentialsError(), 401),
            "DATABASE_ERROR": (DatabaseUnavailableError(), 503),
            "INTERNAL_ERROR": (InternalError(), 500),
        }

        for expected_code, (exc, expected_status) in expected_mappings.items():
            assert exc.error_code == expected_code, f"Expected {expected_code}, got {exc.error_code}"
            assert exc.http_status == expected_status, f"Expected {expected_status}, got {exc.http_status}"


class TestExceptionRaising:
    """Tests for exception raising and catching."""

    def test_can_raise_and_catch_app_exception(self):
        """Test that exceptions can be raised and caught."""
        with pytest.raises(AppException) as exc_info:
            raise AppException("Test error")
        assert exc_info.value.message == "Test error"

    def test_can_catch_specific_exception_type(self):
        """Test that specific exception types can be caught."""
        with pytest.raises(InvalidUsernameError) as exc_info:
            raise InvalidUsernameError()
        assert exc_info.value.error_code == "INVALID_USERNAME"

    def test_can_catch_base_exception_for_derived_types(self):
        """Test that base exception catches derived exception types."""
        with pytest.raises(ValidationError):
            raise InvalidUsernameError()

        with pytest.raises(AppException):
            raise InvalidCredentialsError()

    def test_exception_attributes_accessible_after_catch(self):
        """Test that exception attributes are accessible after catching."""
        try:
            raise UsernameExistsError("johndoe")
        except AppException as e:
            assert e.http_status == 409
            assert e.error_code == "USERNAME_EXISTS"
            assert e.message == "Username already exists"
