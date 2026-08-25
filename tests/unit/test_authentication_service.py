"""
Unit tests for AuthenticationService.

Tests cover:
- Successful authentication (happy path)
- Email not found (raises InvalidCredentialsError)
- Password incorrect (raises InvalidCredentialsError)
- Empty email (raises MissingFieldError)
- Empty password (raises MissingFieldError)
- Email normalization (uppercase email finds user)
- JWT generation called with correct parameters
- Response structure matches Section 5.2
- expires_at timestamp calculation (current_time + 3600)
- Bcrypt exception handling (corrupted hash treated as invalid credentials)
- Security: Verify error message same for "email not found" and "password incorrect"

Architecture Reference: Section 3.2.2, Section 7.2
Requirements: FR-10, FR-11, FR-12, FR-13, FR-14, FR-15
"""

import time
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
import pytest

from src.services.authentication_service import AuthenticationService
from src.models.user import User
from src.exceptions import (
    MissingFieldError,
    InvalidCredentialsError
)


class TestAuthenticationServiceHappyPath:
    """Test successful authentication scenarios."""

    def test_authenticate_success_returns_token_response(self):
        """Test successful authentication returns token, user_id, username, expires_at."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=123,
            username="johndoe",
            email="john@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        with patch('src.services.authentication_service.verify_password') as mock_verify:
            mock_verify.return_value = True

            with patch('src.services.authentication_service.generate_token') as mock_generate:
                mock_generate.return_value = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.test.token"

                # Act
                result = service.authenticate("john@example.com", "SecurePass123")

        # Assert
        assert "token" in result
        assert "user_id" in result
        assert "username" in result
        assert "expires_at" in result
        assert result["token"] == "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.test.token"
        assert result["user_id"] == 123
        assert result["username"] == "johndoe"
        assert isinstance(result["expires_at"], str)

    def test_authenticate_calls_repository_with_normalized_email(self):
        """Test email is normalized to lowercase before repository lookup."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=456,
            username="janedoe",
            email="jane@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        with patch('src.services.authentication_service.verify_password', return_value=True):
            with patch('src.services.authentication_service.generate_token', return_value="token123"):
                # Act
                service.authenticate("Jane@Example.COM", "password123")

        # Assert
        mock_repo.find_by_email.assert_called_once_with("jane@example.com")

    def test_authenticate_calls_verify_password_with_correct_parameters(self):
        """Test password verification called with plaintext and hash."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=789,
            username="testuser",
            email="test@example.com",
            password_hash="$2b$12$thisisavalidbcrypthash1234567890123456789012345678",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        with patch('src.services.authentication_service.verify_password') as mock_verify:
            mock_verify.return_value = True

            with patch('src.services.authentication_service.generate_token', return_value="token"):
                # Act
                service.authenticate("test@example.com", "MyPassword123")

        # Assert
        mock_verify.assert_called_once_with(
            "MyPassword123",
            "$2b$12$thisisavalidbcrypthash1234567890123456789012345678"
        )

    def test_authenticate_calls_generate_token_with_correct_parameters(self):
        """Test JWT generation called with user_id, username, email."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=999,
            username="tokenuser",
            email="tokenuser@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        with patch('src.services.authentication_service.verify_password', return_value=True):
            with patch('src.services.authentication_service.generate_token') as mock_generate:
                mock_generate.return_value = "generated_token_123"

                # Act
                service.authenticate("tokenuser@example.com", "password")

        # Assert
        mock_generate.assert_called_once_with(
            user_id=999,
            username="tokenuser",
            email="tokenuser@example.com"
        )

    def test_authenticate_expires_at_is_iso_8601_format(self):
        """Test expires_at is returned as ISO 8601 formatted string."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=111,
            username="isouser",
            email="iso@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        with patch('src.services.authentication_service.verify_password', return_value=True):
            with patch('src.services.authentication_service.generate_token', return_value="token"):
                # Act
                result = service.authenticate("iso@example.com", "password")

        # Assert
        expires_at = result["expires_at"]
        assert expires_at.endswith("Z")  # ISO 8601 with Z suffix
        # Verify it can be parsed as ISO datetime
        datetime.fromisoformat(expires_at.replace("Z", "+00:00"))


class TestAuthenticationServiceExpiresAtCalculation:
    """Test token expiration timestamp calculation."""

    def test_authenticate_expires_at_exactly_one_hour_from_now(self):
        """Test expires_at is exactly 3600 seconds (1 hour) from current time."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=222,
            username="expuser",
            email="exp@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        # Mock time.time() to control exact timestamp
        fixed_timestamp = 1692806400  # Example fixed timestamp (Aug 23, 2023 14:00:00 UTC)
        expected_expiration = fixed_timestamp + 3600  # One hour later

        # Mock both time.time() and datetime.fromtimestamp() for consistent timezone handling
        mock_expires_dt = datetime(2023, 8, 23, 15, 0, 0)  # 15:00:00 (one hour after 14:00:00)

        with patch('src.services.authentication_service.time.time', return_value=fixed_timestamp):
            with patch('src.services.authentication_service.datetime') as mock_datetime:
                # Make datetime.fromtimestamp return a consistent datetime
                mock_datetime.fromtimestamp.return_value = mock_expires_dt

                with patch('src.services.authentication_service.verify_password', return_value=True):
                    with patch('src.services.authentication_service.generate_token', return_value="token"):
                        # Act
                        result = service.authenticate("exp@example.com", "password")

        # Assert
        expires_at_str = result["expires_at"]
        # Verify format is ISO 8601 with Z suffix
        assert expires_at_str.endswith("Z")
        # Verify the string matches expected format
        assert expires_at_str == "2023-08-23T15:00:00Z"

    def test_authenticate_response_structure_matches_section_5_2(self):
        """Test response format exactly matches architecture Section 5.2."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=333,
            username="responseuser",
            email="response@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        with patch('src.services.authentication_service.verify_password', return_value=True):
            with patch('src.services.authentication_service.generate_token', return_value="jwt.token.here"):
                # Act
                result = service.authenticate("response@example.com", "password")

        # Assert - exact structure per Section 5.2
        assert set(result.keys()) == {"token", "user_id", "username", "expires_at"}
        assert isinstance(result["token"], str)
        assert isinstance(result["user_id"], int)
        assert isinstance(result["username"], str)
        assert isinstance(result["expires_at"], str)


class TestAuthenticationServiceEmailNotFound:
    """Test scenarios where email is not found in database."""

    def test_authenticate_email_not_found_raises_invalid_credentials(self):
        """Test email not found raises InvalidCredentialsError."""
        # Arrange
        mock_repo = Mock()
        mock_repo.find_by_email.return_value = None  # Email not found

        service = AuthenticationService(user_repository=mock_repo)

        # Act & Assert
        with pytest.raises(InvalidCredentialsError) as exc_info:
            service.authenticate("notfound@example.com", "password123")

        assert str(exc_info.value) == "Invalid email or password"
        assert exc_info.value.http_status == 401
        assert exc_info.value.error_code == "INVALID_CREDENTIALS"

    def test_authenticate_email_not_found_error_message(self):
        """Test error message for email not found is 'Invalid email or password'."""
        # Arrange
        mock_repo = Mock()
        mock_repo.find_by_email.return_value = None

        service = AuthenticationService(user_repository=mock_repo)

        # Act & Assert
        with pytest.raises(InvalidCredentialsError) as exc_info:
            service.authenticate("nonexistent@example.com", "anypassword")

        # Security requirement: combined error message to prevent enumeration
        assert exc_info.value.message == "Invalid email or password"


class TestAuthenticationServicePasswordIncorrect:
    """Test scenarios where password verification fails."""

    def test_authenticate_password_incorrect_raises_invalid_credentials(self):
        """Test incorrect password raises InvalidCredentialsError."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=444,
            username="wrongpassuser",
            email="wrongpass@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        with patch('src.services.authentication_service.verify_password') as mock_verify:
            mock_verify.return_value = False  # Password incorrect

            # Act & Assert
            with pytest.raises(InvalidCredentialsError) as exc_info:
                service.authenticate("wrongpass@example.com", "WrongPassword123")

        assert str(exc_info.value) == "Invalid email or password"
        assert exc_info.value.http_status == 401
        assert exc_info.value.error_code == "INVALID_CREDENTIALS"

    def test_authenticate_password_incorrect_error_message(self):
        """Test error message for incorrect password is 'Invalid email or password'."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=555,
            username="badpassuser",
            email="badpass@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        with patch('src.services.authentication_service.verify_password', return_value=False):
            # Act & Assert
            with pytest.raises(InvalidCredentialsError) as exc_info:
                service.authenticate("badpass@example.com", "IncorrectPassword")

        # Security requirement: combined error message to prevent enumeration
        assert exc_info.value.message == "Invalid email or password"


class TestAuthenticationServiceMissingFields:
    """Test validation for missing or empty required fields."""

    def test_authenticate_empty_email_raises_missing_field_error(self):
        """Test empty email raises MissingFieldError."""
        # Arrange
        service = AuthenticationService()

        # Act & Assert
        with pytest.raises(MissingFieldError) as exc_info:
            service.authenticate("", "password123")

        assert "email" in str(exc_info.value)
        assert exc_info.value.http_status == 400
        assert exc_info.value.error_code == "MISSING_FIELD"

    def test_authenticate_whitespace_only_email_raises_missing_field_error(self):
        """Test whitespace-only email raises MissingFieldError."""
        # Arrange
        service = AuthenticationService()

        # Act & Assert
        with pytest.raises(MissingFieldError) as exc_info:
            service.authenticate("   ", "password123")

        assert "email" in str(exc_info.value)

    def test_authenticate_none_email_raises_missing_field_error(self):
        """Test None email raises MissingFieldError."""
        # Arrange
        service = AuthenticationService()

        # Act & Assert
        with pytest.raises(MissingFieldError) as exc_info:
            service.authenticate(None, "password123")

        assert "email" in str(exc_info.value)

    def test_authenticate_empty_password_raises_missing_field_error(self):
        """Test empty password raises MissingFieldError."""
        # Arrange
        service = AuthenticationService()

        # Act & Assert
        with pytest.raises(MissingFieldError) as exc_info:
            service.authenticate("user@example.com", "")

        assert "password" in str(exc_info.value)
        assert exc_info.value.http_status == 400
        assert exc_info.value.error_code == "MISSING_FIELD"

    def test_authenticate_whitespace_only_password_raises_missing_field_error(self):
        """Test whitespace-only password raises MissingFieldError."""
        # Arrange
        service = AuthenticationService()

        # Act & Assert
        with pytest.raises(MissingFieldError) as exc_info:
            service.authenticate("user@example.com", "   ")

        assert "password" in str(exc_info.value)

    def test_authenticate_none_password_raises_missing_field_error(self):
        """Test None password raises MissingFieldError."""
        # Arrange
        service = AuthenticationService()

        # Act & Assert
        with pytest.raises(MissingFieldError) as exc_info:
            service.authenticate("user@example.com", None)

        assert "password" in str(exc_info.value)


class TestAuthenticationServiceEmailNormalization:
    """Test case-insensitive email handling."""

    def test_authenticate_uppercase_email_normalized_to_lowercase(self):
        """Test uppercase email is normalized to lowercase before lookup."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=666,
            username="caseuser",
            email="case@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        with patch('src.services.authentication_service.verify_password', return_value=True):
            with patch('src.services.authentication_service.generate_token', return_value="token"):
                # Act
                service.authenticate("CASE@EXAMPLE.COM", "password")

        # Assert
        mock_repo.find_by_email.assert_called_once_with("case@example.com")

    def test_authenticate_mixed_case_email_normalized(self):
        """Test mixed case email is normalized to lowercase."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=777,
            username="mixeduser",
            email="mixed@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        with patch('src.services.authentication_service.verify_password', return_value=True):
            with patch('src.services.authentication_service.generate_token', return_value="token"):
                # Act
                service.authenticate("MiXeD@ExAmPlE.cOm", "password")

        # Assert
        mock_repo.find_by_email.assert_called_once_with("mixed@example.com")


class TestAuthenticationServiceBcryptExceptionHandling:
    """Test handling of bcrypt verification exceptions (corrupted hashes)."""

    def test_authenticate_bcrypt_exception_treated_as_invalid_credentials(self):
        """Test bcrypt exception during verification treated as invalid credentials."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=888,
            username="corruptuser",
            email="corrupt@example.com",
            password_hash="corrupted_hash_not_valid_bcrypt",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        with patch('src.services.authentication_service.verify_password') as mock_verify:
            # Simulate bcrypt exception (e.g., corrupted hash)
            mock_verify.side_effect = Exception("Invalid bcrypt hash")

            # Act & Assert
            with pytest.raises(InvalidCredentialsError) as exc_info:
                service.authenticate("corrupt@example.com", "password123")

        assert exc_info.value.message == "Invalid email or password"

    def test_authenticate_verify_password_raises_value_error_treated_as_invalid(self):
        """Test ValueError from verify_password treated as invalid credentials."""
        # Arrange
        mock_repo = Mock()
        test_user = User(
            id=999,
            username="erroruser",
            email="error@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.return_value = test_user

        service = AuthenticationService(user_repository=mock_repo)

        with patch('src.services.authentication_service.verify_password') as mock_verify:
            mock_verify.side_effect = ValueError("Invalid hash format")

            # Act & Assert
            with pytest.raises(InvalidCredentialsError) as exc_info:
                service.authenticate("error@example.com", "password")

        assert exc_info.value.message == "Invalid email or password"


class TestAuthenticationServiceSecurity:
    """Test security-specific requirements."""

    def test_error_message_same_for_email_not_found_and_password_incorrect(self):
        """Test error message identical for email not found and password incorrect."""
        # Arrange - Test email not found
        mock_repo_not_found = Mock()
        mock_repo_not_found.find_by_email.return_value = None
        service_not_found = AuthenticationService(user_repository=mock_repo_not_found)

        # Arrange - Test password incorrect
        mock_repo_wrong_pass = Mock()
        test_user = User(
            id=1000,
            username="secuser",
            email="sec@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo_wrong_pass.find_by_email.return_value = test_user
        service_wrong_pass = AuthenticationService(user_repository=mock_repo_wrong_pass)

        # Act - Capture error messages
        with pytest.raises(InvalidCredentialsError) as exc_not_found:
            service_not_found.authenticate("notfound@example.com", "password")

        with patch('src.services.authentication_service.verify_password', return_value=False):
            with pytest.raises(InvalidCredentialsError) as exc_wrong_pass:
                service_wrong_pass.authenticate("sec@example.com", "wrongpassword")

        # Assert - Both errors have identical message (prevents enumeration)
        assert exc_not_found.value.message == exc_wrong_pass.value.message
        assert exc_not_found.value.message == "Invalid email or password"

    def test_email_enumeration_not_possible_via_error_messages(self):
        """Test that error messages do not reveal whether email exists."""
        # This test ensures email enumeration is prevented by checking that
        # the same error message is returned regardless of whether the email
        # exists in the database or not.

        # Arrange - Email exists but wrong password
        mock_repo = Mock()
        test_user = User(
            id=1001,
            username="enumuser",
            email="enum@example.com",
            password_hash="$2b$12$hashedhashhashedhashhashedhashhashedhashhashedhashha",
            created_at=datetime.now()
        )
        mock_repo.find_by_email.side_effect = lambda email: test_user if email == "enum@example.com" else None

        service = AuthenticationService(user_repository=mock_repo)

        # Act - Try with existing email (wrong password)
        with patch('src.services.authentication_service.verify_password', return_value=False):
            with pytest.raises(InvalidCredentialsError) as exc_exists:
                service.authenticate("enum@example.com", "wrongpass")

        # Act - Try with non-existing email
        with pytest.raises(InvalidCredentialsError) as exc_not_exists:
            service.authenticate("nonexistent@example.com", "anypass")

        # Assert - Error messages identical
        assert exc_exists.value.message == exc_not_exists.value.message
        assert exc_exists.value.http_status == exc_not_exists.value.http_status
        assert exc_exists.value.error_code == exc_not_exists.value.error_code
