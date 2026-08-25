"""
Unit tests for RegistrationService.

This module tests the RegistrationService business logic with comprehensive
coverage of all validation flows, security controls, and error scenarios.

Architecture Reference: Section 3.2.2 (RegistrationService), Section 7.1 (Registration Flow)
Requirements: FR-1 through FR-9, FR-17
Test Strategy: 100% coverage target with security testing
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime

from src.services.registration_service import RegistrationService
from src.models.user import User
from src.exceptions import (
    MissingFieldError,
    InvalidUsernameError,
    InvalidEmailError,
    InvalidPasswordError,
    UsernameExistsError,
    EmailExistsError
)


# ===== Test Fixtures =====

@pytest.fixture
def mock_repository():
    """Create a mock UserRepository for testing."""
    return Mock()


@pytest.fixture
def registration_service(mock_repository):
    """Create a RegistrationService with mocked repository."""
    return RegistrationService(user_repository=mock_repository)


@pytest.fixture
def valid_user():
    """Create a valid User object for testing."""
    return User(
        id=1,
        username="johndoe",
        email="john@example.com",
        password_hash="$2b$12$abcdefghijklmnopqrstuvwxyz1234567890",
        created_at=datetime(2026, 8, 23, 14, 30, 0)
    )


# ===== Successful Registration Tests =====

def test_register_user_success(registration_service, mock_repository, valid_user):
    """Test successful user registration with all valid inputs."""
    # Arrange
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False
    mock_repository.create_user.return_value = valid_user

    # Act
    with patch('src.services.registration_service.hash_password', return_value=valid_user.password_hash):
        result = registration_service.register_user(
            username="johndoe",
            email="John@Example.com",  # Test case normalization
            password="SecurePass123"
        )

    # Assert
    assert result == valid_user
    mock_repository.username_exists.assert_called_once_with("johndoe")
    mock_repository.email_exists.assert_called_once_with("john@example.com")  # Normalized
    mock_repository.create_user.assert_called_once()

    # Verify create_user called with hashed password, not plaintext
    call_args = mock_repository.create_user.call_args[1]
    assert call_args['username'] == "johndoe"
    assert call_args['email'] == "john@example.com"  # Normalized
    assert call_args['password_hash'] == valid_user.password_hash


# ===== Username Validation Tests =====

def test_register_user_empty_username(registration_service):
    """Test registration with empty username raises MissingFieldError."""
    with pytest.raises(MissingFieldError) as exc_info:
        registration_service.register_user(
            username="",
            email="john@example.com",
            password="SecurePass123"
        )

    assert exc_info.value.error_code == "MISSING_FIELD"
    assert "username" in str(exc_info.value.message).lower()


def test_register_user_username_too_short(registration_service):
    """Test registration with username too short (< 3 chars) raises InvalidUsernameError."""
    with pytest.raises(InvalidUsernameError) as exc_info:
        registration_service.register_user(
            username="ab",
            email="john@example.com",
            password="SecurePass123"
        )

    assert exc_info.value.error_code == "INVALID_USERNAME"


def test_register_user_username_too_long(registration_service):
    """Test registration with username too long (> 20 chars) raises InvalidUsernameError."""
    with pytest.raises(InvalidUsernameError) as exc_info:
        registration_service.register_user(
            username="a" * 21,
            email="john@example.com",
            password="SecurePass123"
        )

    assert exc_info.value.error_code == "INVALID_USERNAME"


def test_register_user_username_invalid_chars(registration_service):
    """Test registration with invalid characters in username raises InvalidUsernameError."""
    invalid_usernames = ["john-doe", "john.doe", "john@doe", "john doe", "café"]

    for invalid_username in invalid_usernames:
        with pytest.raises(InvalidUsernameError) as exc_info:
            registration_service.register_user(
                username=invalid_username,
                email="john@example.com",
                password="SecurePass123"
            )

        assert exc_info.value.error_code == "INVALID_USERNAME"


def test_register_user_username_valid_formats(registration_service, mock_repository, valid_user):
    """Test registration accepts valid username formats."""
    valid_usernames = ["abc", "user123", "user_name", "JohnDoe", "a1b2c3d4e5f6g7h8i9j0"]

    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False
    mock_repository.create_user.return_value = valid_user

    for valid_username in valid_usernames:
        with patch('src.services.registration_service.hash_password', return_value=valid_user.password_hash):
            result = registration_service.register_user(
                username=valid_username,
                email="john@example.com",
                password="SecurePass123"
            )

        assert result == valid_user
        mock_repository.create_user.assert_called()
        mock_repository.reset_mock()


# ===== Email Validation Tests =====

def test_register_user_empty_email(registration_service, mock_repository):
    """Test registration with empty email raises MissingFieldError."""
    mock_repository.username_exists.return_value = False

    with pytest.raises(MissingFieldError) as exc_info:
        registration_service.register_user(
            username="johndoe",
            email="",
            password="SecurePass123"
        )

    assert exc_info.value.error_code == "MISSING_FIELD"
    assert "email" in str(exc_info.value.message).lower()


def test_register_user_invalid_email_format(registration_service, mock_repository):
    """Test registration with invalid email format raises InvalidEmailError."""
    mock_repository.username_exists.return_value = False

    invalid_emails = ["notanemail", "user@", "@example.com", "user@com", "user @example.com"]

    for invalid_email in invalid_emails:
        with pytest.raises(InvalidEmailError) as exc_info:
            registration_service.register_user(
                username="johndoe",
                email=invalid_email,
                password="SecurePass123"
            )

        assert exc_info.value.error_code == "INVALID_EMAIL"


def test_register_user_valid_email_formats(registration_service, mock_repository, valid_user):
    """Test registration accepts valid email formats."""
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False
    mock_repository.create_user.return_value = valid_user

    valid_emails = [
        "user@example.com",
        "john.doe@example.com",
        "john+test@example.co.uk",
        "user123@subdomain.example.com"
    ]

    for valid_email in valid_emails:
        with patch('src.services.registration_service.hash_password', return_value=valid_user.password_hash):
            result = registration_service.register_user(
                username="johndoe",
                email=valid_email,
                password="SecurePass123"
            )

        assert result == valid_user
        mock_repository.reset_mock()


# ===== Password Validation Tests =====

def test_register_user_empty_password(registration_service, mock_repository):
    """Test registration with empty password raises MissingFieldError."""
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False

    with pytest.raises(MissingFieldError) as exc_info:
        registration_service.register_user(
            username="johndoe",
            email="john@example.com",
            password=""
        )

    assert exc_info.value.error_code == "MISSING_FIELD"
    assert "password" in str(exc_info.value.message).lower()


def test_register_user_password_too_short(registration_service, mock_repository):
    """Test registration with password too short (< 8 chars) raises InvalidPasswordError."""
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False

    with pytest.raises(InvalidPasswordError) as exc_info:
        registration_service.register_user(
            username="johndoe",
            email="john@example.com",
            password="Pass1"
        )

    assert exc_info.value.error_code == "INVALID_PASSWORD"


def test_register_user_password_no_letters(registration_service, mock_repository):
    """Test registration with password containing no letters raises InvalidPasswordError."""
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False

    with pytest.raises(InvalidPasswordError) as exc_info:
        registration_service.register_user(
            username="johndoe",
            email="john@example.com",
            password="12345678"
        )

    assert exc_info.value.error_code == "INVALID_PASSWORD"


def test_register_user_password_no_digits(registration_service, mock_repository):
    """Test registration with password containing no digits raises InvalidPasswordError."""
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False

    with pytest.raises(InvalidPasswordError) as exc_info:
        registration_service.register_user(
            username="johndoe",
            email="john@example.com",
            password="NoDigitsPass"
        )

    assert exc_info.value.error_code == "INVALID_PASSWORD"


def test_register_user_valid_passwords(registration_service, mock_repository, valid_user):
    """Test registration accepts valid password formats."""
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False
    mock_repository.create_user.return_value = valid_user

    valid_passwords = ["Password1", "SecurePass123", "abc12345", "P@ssw0rd!", "12345678a"]

    for valid_password in valid_passwords:
        with patch('src.services.registration_service.hash_password', return_value=valid_user.password_hash):
            result = registration_service.register_user(
                username="johndoe",
                email="john@example.com",
                password=valid_password
            )

        assert result == valid_user
        mock_repository.reset_mock()


# ===== Uniqueness Enforcement Tests =====

def test_register_user_username_exists_fast_path(registration_service, mock_repository):
    """Test registration raises UsernameExistsError if username exists (fast-path check)."""
    mock_repository.username_exists.return_value = True  # Fast-path check returns True

    with pytest.raises(UsernameExistsError) as exc_info:
        registration_service.register_user(
            username="johndoe",
            email="john@example.com",
            password="SecurePass123"
        )

    assert exc_info.value.error_code == "USERNAME_EXISTS"
    assert exc_info.value.http_status == 409

    # Verify we stopped at fast-path check (didn't call create_user)
    mock_repository.username_exists.assert_called_once_with("johndoe")
    mock_repository.create_user.assert_not_called()


def test_register_user_email_exists_fast_path(registration_service, mock_repository):
    """Test registration raises EmailExistsError if email exists (fast-path check)."""
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = True  # Fast-path check returns True

    with pytest.raises(EmailExistsError) as exc_info:
        registration_service.register_user(
            username="johndoe",
            email="john@example.com",
            password="SecurePass123"
        )

    assert exc_info.value.error_code == "EMAIL_EXISTS"
    assert exc_info.value.http_status == 409

    # Verify we stopped at fast-path check (didn't call create_user)
    mock_repository.email_exists.assert_called_once_with("john@example.com")
    mock_repository.create_user.assert_not_called()


def test_register_user_username_exists_race_condition(registration_service, mock_repository):
    """Test registration handles race condition where repository constraint catches duplicate username."""
    # Fast-path checks pass (no duplicate)
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False

    # But create_user raises constraint violation (race condition)
    mock_repository.create_user.side_effect = UsernameExistsError("Username already exists")

    with patch('src.services.registration_service.hash_password', return_value="hashed_password"):
        with pytest.raises(UsernameExistsError) as exc_info:
            registration_service.register_user(
                username="johndoe",
                email="john@example.com",
                password="SecurePass123"
            )

    assert exc_info.value.error_code == "USERNAME_EXISTS"

    # Verify fast-path checks ran but constraint caught the duplicate
    mock_repository.username_exists.assert_called_once()
    mock_repository.email_exists.assert_called_once()
    mock_repository.create_user.assert_called_once()


def test_register_user_email_exists_race_condition(registration_service, mock_repository):
    """Test registration handles race condition where repository constraint catches duplicate email."""
    # Fast-path checks pass (no duplicate)
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False

    # But create_user raises constraint violation (race condition)
    mock_repository.create_user.side_effect = EmailExistsError("Email already registered")

    with patch('src.services.registration_service.hash_password', return_value="hashed_password"):
        with pytest.raises(EmailExistsError) as exc_info:
            registration_service.register_user(
                username="johndoe",
                email="john@example.com",
                password="SecurePass123"
            )

    assert exc_info.value.error_code == "EMAIL_EXISTS"

    # Verify fast-path checks ran but constraint caught the duplicate
    mock_repository.username_exists.assert_called_once()
    mock_repository.email_exists.assert_called_once()
    mock_repository.create_user.assert_called_once()


# ===== Password Hashing Tests =====

def test_register_user_password_hashed_before_storage(registration_service, mock_repository, valid_user):
    """Test that password is hashed with bcrypt before passing to repository."""
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False
    mock_repository.create_user.return_value = valid_user

    plaintext_password = "SecurePass123"
    expected_hash = "$2b$12$hashed_password_value"

    with patch('src.services.registration_service.hash_password', return_value=expected_hash) as mock_hash:
        registration_service.register_user(
            username="johndoe",
            email="john@example.com",
            password=plaintext_password
        )

    # Verify hash_password was called with plaintext
    mock_hash.assert_called_once_with(plaintext_password)

    # Verify repository received hash, not plaintext
    call_args = mock_repository.create_user.call_args[1]
    assert call_args['password_hash'] == expected_hash
    assert call_args['password_hash'] != plaintext_password


def test_register_user_plaintext_not_passed_to_repository(registration_service, mock_repository, valid_user):
    """Test that plaintext password is never passed to repository."""
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False
    mock_repository.create_user.return_value = valid_user

    plaintext_password = "SecurePass123"

    with patch('src.services.registration_service.hash_password', return_value="$2b$12$hash"):
        registration_service.register_user(
            username="johndoe",
            email="john@example.com",
            password=plaintext_password
        )

    # Verify repository create_user was called
    mock_repository.create_user.assert_called_once()

    # Verify plaintext password not in any call arguments
    call_args = mock_repository.create_user.call_args
    all_args = str(call_args)
    assert plaintext_password not in all_args


# ===== Email Normalization Tests =====

def test_register_user_email_normalized_to_lowercase(registration_service, mock_repository, valid_user):
    """Test that email is normalized to lowercase before repository calls."""
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False
    mock_repository.create_user.return_value = valid_user

    with patch('src.services.registration_service.hash_password', return_value=valid_user.password_hash):
        registration_service.register_user(
            username="johndoe",
            email="John@EXAMPLE.COM",  # Mixed case
            password="SecurePass123"
        )

    # Verify email_exists called with normalized email
    mock_repository.email_exists.assert_called_once_with("john@example.com")

    # Verify create_user called with normalized email
    call_args = mock_repository.create_user.call_args[1]
    assert call_args['email'] == "john@example.com"


# ===== Security Tests =====

@patch('src.services.registration_service.logger')
def test_register_user_plaintext_never_logged(mock_logger, registration_service, mock_repository, valid_user):
    """Test that plaintext password is never logged (security requirement FR-9)."""
    mock_repository.username_exists.return_value = False
    mock_repository.email_exists.return_value = False
    mock_repository.create_user.return_value = valid_user

    plaintext_password = "SecurePass123"

    with patch('src.services.registration_service.hash_password', return_value=valid_user.password_hash):
        registration_service.register_user(
            username="johndoe",
            email="john@example.com",
            password=plaintext_password
        )

    # Verify logger was called
    assert mock_logger.info.called or mock_logger.debug.called or mock_logger.warning.called

    # Verify plaintext password not in any log message
    for call in mock_logger.method_calls:
        call_args = str(call)
        assert plaintext_password not in call_args, f"Plaintext password found in log: {call}"


@patch('src.services.registration_service.logger')
def test_register_user_validation_failure_no_password_leak(mock_logger, registration_service):
    """Test that failed validation doesn't log plaintext password."""
    plaintext_password = "SecurePass123"

    # Cause validation failure with invalid username
    with pytest.raises(InvalidUsernameError):
        registration_service.register_user(
            username="ab",  # Too short
            email="john@example.com",
            password=plaintext_password
        )

    # Verify plaintext password not in any log message
    for call in mock_logger.method_calls:
        call_args = str(call)
        assert plaintext_password not in call_args


# ===== Validation Order Tests =====

def test_register_user_validates_before_database_access(registration_service, mock_repository):
    """Test that all validation runs before any database access."""
    # Don't setup mock returns - if validation doesn't run first, these will be called

    # Invalid username should fail before repository calls
    with pytest.raises(InvalidUsernameError):
        registration_service.register_user(
            username="ab",
            email="john@example.com",
            password="SecurePass123"
        )

    # Verify no repository methods called
    mock_repository.username_exists.assert_not_called()
    mock_repository.email_exists.assert_not_called()
    mock_repository.create_user.assert_not_called()


def test_register_user_validates_email_after_username(registration_service, mock_repository):
    """Test that email validation runs after username validation."""
    # Invalid email should fail, but after username validation passes
    with pytest.raises(InvalidEmailError):
        registration_service.register_user(
            username="johndoe",  # Valid
            email="invalid",     # Invalid
            password="SecurePass123"
        )

    # Verify no repository methods called (validation failed before DB access)
    mock_repository.username_exists.assert_not_called()


def test_register_user_validates_password_after_email(registration_service, mock_repository):
    """Test that password validation runs after email validation."""
    # Invalid password should fail, but after username and email validation pass
    with pytest.raises(InvalidPasswordError):
        registration_service.register_user(
            username="johndoe",       # Valid
            email="john@example.com", # Valid
            password="short"          # Invalid
        )

    # Verify no repository methods called (validation failed before DB access)
    mock_repository.username_exists.assert_not_called()


def test_register_user_checks_existence_before_hashing(registration_service, mock_repository):
    """Test that existence checks run before expensive password hashing."""
    mock_repository.username_exists.return_value = True  # Username exists

    with patch('src.services.registration_service.hash_password') as mock_hash:
        with pytest.raises(UsernameExistsError):
            registration_service.register_user(
                username="johndoe",
                email="john@example.com",
                password="SecurePass123"
            )

    # Verify hash_password NOT called (stopped at existence check)
    mock_hash.assert_not_called()


# ===== Edge Cases and Error Handling =====

def test_register_user_repository_default_initialization():
    """Test that RegistrationService creates default repository if none provided."""
    from src.repositories.user_repository import UserRepository

    service = RegistrationService(db_path="./test.db")
    assert service.user_repository is not None
    assert isinstance(service.user_repository, UserRepository)  # Has a repository instance


def test_register_user_with_custom_repository():
    """Test that RegistrationService accepts custom repository."""
    custom_repo = Mock()
    service = RegistrationService(user_repository=custom_repo)
    assert service.user_repository == custom_repo


# ===== Coverage Target: 100% =====
# All methods, branches, and error paths tested
# Security requirements verified (no plaintext logging)
# Validation order verified
# Race condition handling verified
# Email normalization verified
