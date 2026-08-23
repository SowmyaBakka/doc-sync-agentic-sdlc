"""
Unit tests for User model and API request/response data structures.

Tests cover:
- User instantiation and attribute access
- User factory methods (from_db_row)
- User serialization (to_dict) with password exclusion
- Request/response dataclass instantiation and serialization
- Datetime field handling

Architecture Reference: Section 4.3 (User Model)
Requirements: FR-1, FR-10
Coverage Target: 100% of model classes
"""

import pytest
from datetime import datetime
from src.models.user import (
    User,
    RegistrationRequest,
    RegistrationResponse,
    LoginRequest,
    LoginResponse
)


class TestUserModel:
    """Test suite for the User dataclass."""

    def test_user_instantiation(self):
        """Test User can be instantiated with all required fields."""
        created_at = datetime(2026, 8, 23, 14, 30, 0)
        user = User(
            id=1,
            username="johndoe",
            email="john@example.com",
            password_hash="$2b$12$abcdefghijklmnopqrstuvwxyz1234567890abcdef",
            created_at=created_at
        )

        assert user.id == 1
        assert user.username == "johndoe"
        assert user.email == "john@example.com"
        assert user.password_hash.startswith("$2b$12$")
        assert user.created_at == created_at

    def test_user_from_db_row_with_datetime_string(self):
        """Test User.from_db_row() with ISO timestamp string (SQLite default format)."""
        # Mock SQLite row (dict-like object)
        mock_row = {
            "id": 42,
            "username": "testuser",
            "email": "test@example.com",
            "password_hash": "$2b$12$hashedpassword",
            "created_at": "2026-08-23T14:30:00"  # SQLite returns as string
        }

        user = User.from_db_row(mock_row)

        assert user.id == 42
        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert user.password_hash == "$2b$12$hashedpassword"
        assert isinstance(user.created_at, datetime)
        assert user.created_at.year == 2026
        assert user.created_at.month == 8
        assert user.created_at.day == 23

    def test_user_from_db_row_with_datetime_object(self):
        """Test User.from_db_row() with datetime object."""
        created_at = datetime(2026, 8, 23, 14, 30, 0)
        mock_row = {
            "id": 99,
            "username": "anotheruser",
            "email": "another@example.com",
            "password_hash": "$2b$12$anotherhash",
            "created_at": created_at
        }

        user = User.from_db_row(mock_row)

        assert user.id == 99
        assert user.created_at == created_at
        assert isinstance(user.created_at, datetime)

    def test_user_from_db_row_with_unix_timestamp(self):
        """Test User.from_db_row() with UNIX timestamp (integer)."""
        unix_timestamp = 1692806400  # August 23, 2023, 14:00:00 UTC
        mock_row = {
            "id": 55,
            "username": "unixuser",
            "email": "unix@example.com",
            "password_hash": "$2b$12$unixhash",
            "created_at": unix_timestamp
        }

        user = User.from_db_row(mock_row)

        assert user.id == 55
        assert isinstance(user.created_at, datetime)
        assert user.created_at.timestamp() == unix_timestamp

    def test_user_to_dict_excludes_password_by_default(self):
        """Test User.to_dict() excludes password_hash by default (security)."""
        created_at = datetime(2026, 8, 23, 14, 30, 0)
        user = User(
            id=1,
            username="johndoe",
            email="john@example.com",
            password_hash="$2b$12$secrethash",
            created_at=created_at
        )

        result = user.to_dict()

        assert "password_hash" not in result
        assert result["id"] == 1
        assert result["username"] == "johndoe"
        assert result["email"] == "john@example.com"
        assert result["created_at"] == "2026-08-23T14:30:00Z"

    def test_user_to_dict_includes_password_when_requested(self):
        """Test User.to_dict(exclude_password=False) includes password_hash."""
        created_at = datetime(2026, 8, 23, 14, 30, 0)
        user = User(
            id=1,
            username="johndoe",
            email="john@example.com",
            password_hash="$2b$12$secrethash",
            created_at=created_at
        )

        result = user.to_dict(exclude_password=False)

        assert "password_hash" in result
        assert result["password_hash"] == "$2b$12$secrethash"

    def test_user_to_dict_formats_datetime_as_iso8601(self):
        """Test User.to_dict() formats datetime as ISO 8601 string with 'Z' suffix."""
        created_at = datetime(2026, 12, 31, 23, 59, 59)
        user = User(
            id=1,
            username="johndoe",
            email="john@example.com",
            password_hash="$2b$12$hash",
            created_at=created_at
        )

        result = user.to_dict()

        assert result["created_at"] == "2026-12-31T23:59:59Z"
        assert isinstance(result["created_at"], str)


class TestRegistrationRequest:
    """Test suite for RegistrationRequest dataclass."""

    def test_registration_request_instantiation(self):
        """Test RegistrationRequest can be instantiated with required fields."""
        req = RegistrationRequest(
            username="newuser",
            email="new@example.com",
            password="SecurePass123"
        )

        assert req.username == "newuser"
        assert req.email == "new@example.com"
        assert req.password == "SecurePass123"

    def test_registration_request_from_dict(self):
        """Test RegistrationRequest.from_dict() creates instance from dictionary."""
        data = {
            "username": "dictuser",
            "email": "dict@example.com",
            "password": "DictPass456"
        }

        req = RegistrationRequest.from_dict(data)

        assert req.username == "dictuser"
        assert req.email == "dict@example.com"
        assert req.password == "DictPass456"

    def test_registration_request_from_dict_missing_field(self):
        """Test RegistrationRequest.from_dict() raises KeyError if field missing."""
        data = {
            "username": "incompleteuser",
            "email": "incomplete@example.com"
            # password is missing
        }

        with pytest.raises(KeyError):
            RegistrationRequest.from_dict(data)


class TestRegistrationResponse:
    """Test suite for RegistrationResponse dataclass."""

    def test_registration_response_instantiation(self):
        """Test RegistrationResponse can be instantiated with required fields."""
        resp = RegistrationResponse(
            user_id=123,
            username="newuser",
            email="new@example.com",
            created_at="2026-08-23T14:30:00Z"
        )

        assert resp.user_id == 123
        assert resp.username == "newuser"
        assert resp.email == "new@example.com"
        assert resp.created_at == "2026-08-23T14:30:00Z"

    def test_registration_response_from_user(self):
        """Test RegistrationResponse.from_user() creates response from User object."""
        created_at = datetime(2026, 8, 23, 14, 30, 0)
        user = User(
            id=999,
            username="johndoe",
            email="john@example.com",
            password_hash="$2b$12$hash",
            created_at=created_at
        )

        resp = RegistrationResponse.from_user(user)

        assert resp.user_id == 999
        assert resp.username == "johndoe"
        assert resp.email == "john@example.com"
        assert resp.created_at == "2026-08-23T14:30:00Z"

    def test_registration_response_to_dict(self):
        """Test RegistrationResponse.to_dict() produces correct JSON structure."""
        resp = RegistrationResponse(
            user_id=555,
            username="testuser",
            email="test@example.com",
            created_at="2026-08-23T14:30:00Z"
        )

        result = resp.to_dict()

        assert result == {
            "user_id": 555,
            "username": "testuser",
            "email": "test@example.com",
            "created_at": "2026-08-23T14:30:00Z"
        }

    def test_registration_response_from_user_with_string_created_at(self):
        """Test RegistrationResponse.from_user() handles string created_at."""
        user = User(
            id=777,
            username="stringuser",
            email="string@example.com",
            password_hash="$2b$12$hash",
            created_at="2026-08-23T14:30:00Z"  # Already a string
        )

        resp = RegistrationResponse.from_user(user)

        # Should handle both datetime and string gracefully
        assert resp.user_id == 777
        assert "2026-08-23" in resp.created_at


class TestLoginRequest:
    """Test suite for LoginRequest dataclass."""

    def test_login_request_instantiation(self):
        """Test LoginRequest can be instantiated with required fields."""
        req = LoginRequest(
            email="user@example.com",
            password="MyPassword123"
        )

        assert req.email == "user@example.com"
        assert req.password == "MyPassword123"

    def test_login_request_from_dict(self):
        """Test LoginRequest.from_dict() creates instance from dictionary."""
        data = {
            "email": "login@example.com",
            "password": "LoginPass789"
        }

        req = LoginRequest.from_dict(data)

        assert req.email == "login@example.com"
        assert req.password == "LoginPass789"

    def test_login_request_from_dict_missing_field(self):
        """Test LoginRequest.from_dict() raises KeyError if field missing."""
        data = {
            "email": "incomplete@example.com"
            # password is missing
        }

        with pytest.raises(KeyError):
            LoginRequest.from_dict(data)


class TestLoginResponse:
    """Test suite for LoginResponse dataclass."""

    def test_login_response_instantiation(self):
        """Test LoginResponse can be instantiated with required fields."""
        resp = LoginResponse(
            token="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoxfQ.signature",
            user_id=123,
            username="johndoe",
            expires_at="2026-08-23T15:30:00Z"
        )

        assert resp.token.startswith("eyJ")
        assert resp.user_id == 123
        assert resp.username == "johndoe"
        assert resp.expires_at == "2026-08-23T15:30:00Z"

    def test_login_response_to_dict(self):
        """Test LoginResponse.to_dict() produces correct JSON structure."""
        resp = LoginResponse(
            token="jwt.token.here",
            user_id=456,
            username="testuser",
            expires_at="2026-08-23T15:30:00Z"
        )

        result = resp.to_dict()

        assert result == {
            "token": "jwt.token.here",
            "user_id": 456,
            "username": "testuser",
            "expires_at": "2026-08-23T15:30:00Z"
        }

    def test_login_response_all_fields_present(self):
        """Test LoginResponse contains all required fields per FR-13."""
        resp = LoginResponse(
            token="complete.jwt.token",
            user_id=789,
            username="completeuser",
            expires_at="2026-08-23T15:30:00Z"
        )

        result = resp.to_dict()

        # Verify all required fields are present (per architecture Section 5.2)
        required_fields = ["token", "user_id", "username", "expires_at"]
        for field in required_fields:
            assert field in result, f"Missing required field: {field}"


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_user_with_special_characters_in_fields(self):
        """Test User handles special characters in username/email."""
        created_at = datetime(2026, 8, 23, 14, 30, 0)
        user = User(
            id=1,
            username="user_123",  # Underscore is allowed per FR-2
            email="user+tag@example.co.uk",  # Plus addressing
            password_hash="$2b$12$hash",
            created_at=created_at
        )

        result = user.to_dict()

        assert result["username"] == "user_123"
        assert result["email"] == "user+tag@example.co.uk"

    def test_user_to_dict_with_empty_strings(self):
        """Test User.to_dict() handles empty strings (edge case)."""
        created_at = datetime(2026, 8, 23, 14, 30, 0)
        user = User(
            id=1,
            username="",  # Empty username (invalid, but model should handle)
            email="",
            password_hash="",
            created_at=created_at
        )

        result = user.to_dict()

        # Should not crash, just return empty strings
        assert result["username"] == ""
        assert result["email"] == ""
        assert "password_hash" not in result  # Still excluded

    def test_registration_request_with_empty_password(self):
        """Test RegistrationRequest accepts empty password (validation happens elsewhere)."""
        req = RegistrationRequest(
            username="user",
            email="user@example.com",
            password=""  # Empty password - validation is in separate layer
        )

        # Model layer doesn't validate - that's the service layer's job
        assert req.password == ""

    def test_login_request_with_whitespace(self):
        """Test LoginRequest accepts whitespace (trimming happens in service layer)."""
        req = LoginRequest(
            email="  user@example.com  ",
            password="  password  "
        )

        # Model layer doesn't trim - that's the service layer's job
        assert req.email == "  user@example.com  "
        assert req.password == "  password  "

    def test_user_from_db_row_with_iso_format_with_z_suffix(self):
        """Test User.from_db_row() handles ISO format with 'Z' timezone suffix."""
        mock_row = {
            "id": 1,
            "username": "user",
            "email": "user@example.com",
            "password_hash": "$2b$12$hash",
            "created_at": "2026-08-23T14:30:00Z"  # With Z suffix
        }

        user = User.from_db_row(mock_row)

        assert isinstance(user.created_at, datetime)
        assert user.created_at.year == 2026


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
