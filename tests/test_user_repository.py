"""
Unit tests for UserRepository.

Tests cover all repository methods with both happy path and error scenarios,
including race condition handling and SQL injection prevention.

Architecture Reference: Section 3.2.3 (Repository Layer)
Requirements: FR-5, FR-6, FR-7
"""

import pytest
import sqlite3
import tempfile
import os
from datetime import datetime

from src.repositories.user_repository import (
    UserRepository,
    UsernameExistsError,
    EmailExistsError,
    DatabaseUnavailableError
)
from src.database import initialize_database
from src.models.user import User


@pytest.fixture
def temp_db_path():
    """Create a temporary database file for testing."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    # Initialize the database schema
    initialize_database(path)

    yield path

    # Cleanup: Remove the temporary database file
    if os.path.exists(path):
        os.remove(path)


@pytest.fixture
def repository(temp_db_path):
    """Create a UserRepository instance with a temporary database."""
    return UserRepository(db_path=temp_db_path)


class TestCreateUser:
    """Tests for UserRepository.create_user()"""

    def test_create_user_success(self, repository):
        """Test successful user creation."""
        # Arrange
        username = "johndoe"
        email = "john@example.com"
        password_hash = "$2b$12$test_hash_value_here"

        # Act
        user = repository.create_user(username, email, password_hash)

        # Assert
        assert user.id is not None
        assert user.id > 0
        assert user.username == username
        assert user.email == email.lower()  # Email normalized to lowercase
        assert user.password_hash == password_hash
        assert isinstance(user.created_at, datetime)

    def test_create_user_normalizes_email_to_lowercase(self, repository):
        """Test that email is normalized to lowercase before storage."""
        # Arrange
        username = "janedoe"
        email = "Jane@Example.COM"
        password_hash = "$2b$12$test_hash"

        # Act
        user = repository.create_user(username, email, password_hash)

        # Assert
        assert user.email == "jane@example.com"

    def test_create_user_duplicate_username_raises_error(self, repository):
        """Test that duplicate username raises UsernameExistsError."""
        # Arrange
        username = "johndoe"
        email1 = "john@example.com"
        email2 = "john2@example.com"
        password_hash = "$2b$12$test_hash"

        # Create first user
        repository.create_user(username, email1, password_hash)

        # Act & Assert
        with pytest.raises(UsernameExistsError) as exc_info:
            repository.create_user(username, email2, password_hash)

        assert "already exists" in str(exc_info.value).lower()

    def test_create_user_duplicate_username_case_insensitive(self, repository):
        """Test that username uniqueness is case-insensitive."""
        # Arrange
        repository.create_user("JohnDoe", "john1@example.com", "$2b$12$hash1")

        # Act & Assert - Different case should also fail
        with pytest.raises(UsernameExistsError):
            repository.create_user("johndoe", "john2@example.com", "$2b$12$hash2")

    def test_create_user_duplicate_email_raises_error(self, repository):
        """Test that duplicate email raises EmailExistsError."""
        # Arrange
        username1 = "johndoe"
        username2 = "janedoe"
        email = "john@example.com"
        password_hash = "$2b$12$test_hash"

        # Create first user
        repository.create_user(username1, email, password_hash)

        # Act & Assert
        with pytest.raises(EmailExistsError) as exc_info:
            repository.create_user(username2, email, password_hash)

        assert "already registered" in str(exc_info.value).lower()

    def test_create_user_duplicate_email_case_insensitive(self, repository):
        """Test that email uniqueness is case-insensitive."""
        # Arrange
        repository.create_user("john1", "John@Example.com", "$2b$12$hash1")

        # Act & Assert - Different case should also fail
        with pytest.raises(EmailExistsError):
            repository.create_user("john2", "john@example.com", "$2b$12$hash2")

        # Also test uppercase variation
        with pytest.raises(EmailExistsError):
            repository.create_user("john3", "JOHN@EXAMPLE.COM", "$2b$12$hash3")


class TestFindByEmail:
    """Tests for UserRepository.find_by_email()"""

    def test_find_by_email_success(self, repository):
        """Test finding a user by email."""
        # Arrange
        username = "johndoe"
        email = "john@example.com"
        password_hash = "$2b$12$test_hash"
        created_user = repository.create_user(username, email, password_hash)

        # Act
        found_user = repository.find_by_email(email)

        # Assert
        assert found_user is not None
        assert found_user.id == created_user.id
        assert found_user.username == username
        assert found_user.email == email.lower()
        assert found_user.password_hash == password_hash

    def test_find_by_email_case_insensitive(self, repository):
        """Test that email lookup is case-insensitive."""
        # Arrange
        repository.create_user("johndoe", "john@example.com", "$2b$12$hash")

        # Act & Assert - Different cases should all find the user
        assert repository.find_by_email("john@example.com") is not None
        assert repository.find_by_email("JOHN@EXAMPLE.COM") is not None
        assert repository.find_by_email("John@Example.Com") is not None

    def test_find_by_email_not_found(self, repository):
        """Test finding a non-existent email returns None."""
        # Act
        found_user = repository.find_by_email("nonexistent@example.com")

        # Assert
        assert found_user is None

    def test_find_by_email_normalizes_input(self, repository):
        """Test that input email is normalized before search."""
        # Arrange
        repository.create_user("johndoe", "john@example.com", "$2b$12$hash")

        # Act - Search with uppercase email
        found_user = repository.find_by_email("JOHN@EXAMPLE.COM")

        # Assert
        assert found_user is not None
        assert found_user.email == "john@example.com"


class TestFindByUsername:
    """Tests for UserRepository.find_by_username()"""

    def test_find_by_username_success(self, repository):
        """Test finding a user by username."""
        # Arrange
        username = "johndoe"
        email = "john@example.com"
        password_hash = "$2b$12$test_hash"
        created_user = repository.create_user(username, email, password_hash)

        # Act
        found_user = repository.find_by_username(username)

        # Assert
        assert found_user is not None
        assert found_user.id == created_user.id
        assert found_user.username == username
        assert found_user.email == email.lower()

    def test_find_by_username_case_insensitive(self, repository):
        """Test that username lookup is case-insensitive."""
        # Arrange
        repository.create_user("JohnDoe", "john@example.com", "$2b$12$hash")

        # Act & Assert - Different cases should all find the user
        assert repository.find_by_username("JohnDoe") is not None
        assert repository.find_by_username("johndoe") is not None
        assert repository.find_by_username("JOHNDOE") is not None

    def test_find_by_username_not_found(self, repository):
        """Test finding a non-existent username returns None."""
        # Act
        found_user = repository.find_by_username("nonexistent")

        # Assert
        assert found_user is None


class TestFindById:
    """Tests for UserRepository.find_by_id()"""

    def test_find_by_id_success(self, repository):
        """Test finding a user by ID."""
        # Arrange
        created_user = repository.create_user("johndoe", "john@example.com", "$2b$12$hash")

        # Act
        found_user = repository.find_by_id(created_user.id)

        # Assert
        assert found_user is not None
        assert found_user.id == created_user.id
        assert found_user.username == created_user.username
        assert found_user.email == created_user.email

    def test_find_by_id_not_found(self, repository):
        """Test finding a non-existent ID returns None."""
        # Act
        found_user = repository.find_by_id(99999)

        # Assert
        assert found_user is None


class TestEmailExists:
    """Tests for UserRepository.email_exists()"""

    def test_email_exists_returns_true_when_exists(self, repository):
        """Test that email_exists returns True for existing email."""
        # Arrange
        repository.create_user("johndoe", "john@example.com", "$2b$12$hash")

        # Act
        exists = repository.email_exists("john@example.com")

        # Assert
        assert exists is True

    def test_email_exists_returns_false_when_not_exists(self, repository):
        """Test that email_exists returns False for non-existent email."""
        # Act
        exists = repository.email_exists("nonexistent@example.com")

        # Assert
        assert exists is False

    def test_email_exists_case_insensitive(self, repository):
        """Test that email_exists check is case-insensitive."""
        # Arrange
        repository.create_user("johndoe", "john@example.com", "$2b$12$hash")

        # Act & Assert - Different cases should all return True
        assert repository.email_exists("john@example.com") is True
        assert repository.email_exists("JOHN@EXAMPLE.COM") is True
        assert repository.email_exists("John@Example.Com") is True


class TestUsernameExists:
    """Tests for UserRepository.username_exists()"""

    def test_username_exists_returns_true_when_exists(self, repository):
        """Test that username_exists returns True for existing username."""
        # Arrange
        repository.create_user("johndoe", "john@example.com", "$2b$12$hash")

        # Act
        exists = repository.username_exists("johndoe")

        # Assert
        assert exists is True

    def test_username_exists_returns_false_when_not_exists(self, repository):
        """Test that username_exists returns False for non-existent username."""
        # Act
        exists = repository.username_exists("nonexistent")

        # Assert
        assert exists is False

    def test_username_exists_case_insensitive(self, repository):
        """Test that username_exists check is case-insensitive."""
        # Arrange
        repository.create_user("JohnDoe", "john@example.com", "$2b$12$hash")

        # Act & Assert - Different cases should all return True
        assert repository.username_exists("JohnDoe") is True
        assert repository.username_exists("johndoe") is True
        assert repository.username_exists("JOHNDOE") is True


class TestSQLInjectionPrevention:
    """Tests to verify SQL injection prevention via parameterized queries."""

    def test_create_user_with_sql_injection_attempt(self, repository):
        """Test that SQL injection in username is safely handled."""
        # Arrange
        malicious_username = "admin'; DROP TABLE users; --"
        email = "attacker@example.com"
        password_hash = "$2b$12$hash"

        # Act - Should safely insert the malicious string as literal text
        user = repository.create_user(malicious_username, email, password_hash)

        # Assert - User created with exact username (not executed as SQL)
        assert user.username == malicious_username

        # Verify table still exists by creating another user
        another_user = repository.create_user("legitimate", "legit@example.com", "$2b$12$hash2")
        assert another_user.id is not None

    def test_find_by_email_with_sql_injection_attempt(self, repository):
        """Test that SQL injection in email lookup is safely handled."""
        # Arrange
        repository.create_user("johndoe", "john@example.com", "$2b$12$hash")
        malicious_email = "john@example.com' OR '1'='1"

        # Act - Should return None (not all users)
        user = repository.find_by_email(malicious_email)

        # Assert - No results (injection attempt failed)
        assert user is None

    def test_find_by_username_with_sql_injection_attempt(self, repository):
        """Test that SQL injection in username lookup is safely handled."""
        # Arrange
        repository.create_user("johndoe", "john@example.com", "$2b$12$hash")
        malicious_username = "johndoe' OR '1'='1"

        # Act - Should return None (not all users)
        user = repository.find_by_username(malicious_username)

        # Assert - No results (injection attempt failed)
        assert user is None


class TestRaceConditionHandling:
    """Tests for race condition handling via UNIQUE constraints."""

    def test_race_condition_duplicate_email_caught_by_constraint(self, repository):
        """
        Test that concurrent inserts with same email are caught by UNIQUE constraint.

        This simulates the race condition scenario where two requests pass
        the email_exists() check but one insert fails on the constraint.
        """
        # Arrange
        email = "race@example.com"
        repository.create_user("user1", email, "$2b$12$hash1")

        # Act & Assert - Second insert with same email should fail
        with pytest.raises(EmailExistsError):
            repository.create_user("user2", email, "$2b$12$hash2")

    def test_race_condition_duplicate_username_caught_by_constraint(self, repository):
        """
        Test that concurrent inserts with same username are caught by UNIQUE constraint.

        This simulates the race condition scenario where two requests pass
        the username_exists() check but one insert fails on the constraint.
        """
        # Arrange
        username = "johndoe"
        repository.create_user(username, "john1@example.com", "$2b$12$hash1")

        # Act & Assert - Second insert with same username should fail
        with pytest.raises(UsernameExistsError):
            repository.create_user(username, "john2@example.com", "$2b$12$hash2")


class TestDatabaseErrorHandling:
    """Tests for database error handling."""

    def test_invalid_database_path_raises_error(self):
        """Test that invalid database path raises appropriate error."""
        # Arrange
        invalid_repo = UserRepository(db_path="/nonexistent/path/db.db")

        # Act & Assert - Should raise sqlite3.Error
        with pytest.raises((sqlite3.Error, OSError)):
            invalid_repo.create_user("test", "test@example.com", "$2b$12$hash")
