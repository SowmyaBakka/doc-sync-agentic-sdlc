"""
Unit tests for database initialization and schema management.

Tests cover:
- Schema creation on new database
- Idempotency (calling initialize_database multiple times)
- UNIQUE constraint enforcement
- Case-insensitive uniqueness
- WAL mode enablement
- Error handling for inaccessible paths
"""

import pytest
import sqlite3
import tempfile
import os
from pathlib import Path
from src.database import initialize_database, get_connection, table_exists


class TestDatabaseInitialization:
    """Tests for database initialization logic."""

    def test_initialize_creates_schema_on_new_database(self, tmp_path):
        """Test that initialize_database creates schema on a new database file."""
        db_path = tmp_path / "test.db"

        # Initialize database
        initialize_database(str(db_path))

        # Verify users table exists
        assert table_exists(str(db_path), "users")

        # Verify schema structure
        with get_connection(str(db_path)) as conn:
            cursor = conn.cursor()

            # Check columns
            cursor.execute("PRAGMA table_info(users)")
            columns = {row[1]: row[2] for row in cursor.fetchall()}

            assert "id" in columns
            assert "username" in columns
            assert "email" in columns
            assert "password_hash" in columns
            assert "created_at" in columns

            # Verify column types
            assert columns["id"] == "INTEGER"
            assert columns["username"] == "TEXT"
            assert columns["email"] == "TEXT"
            assert columns["password_hash"] == "TEXT"
            assert columns["created_at"] == "TIMESTAMP"

    def test_initialize_is_idempotent(self, tmp_path):
        """Test that calling initialize_database multiple times doesn't fail."""
        db_path = tmp_path / "test.db"

        # Initialize database twice
        initialize_database(str(db_path))
        initialize_database(str(db_path))  # Should not raise exception

        # Verify table still exists
        assert table_exists(str(db_path), "users")

    def test_unique_constraint_enforced_on_username(self, tmp_path):
        """Test that UNIQUE constraint is enforced on username column."""
        db_path = tmp_path / "test.db"
        initialize_database(str(db_path))

        with get_connection(str(db_path)) as conn:
            cursor = conn.cursor()

            # Insert first user
            cursor.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                ("johndoe", "john@example.com", "hash123")
            )
            conn.commit()

            # Attempt to insert duplicate username
            with pytest.raises(sqlite3.IntegrityError) as exc_info:
                cursor.execute(
                    "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                    ("johndoe", "john2@example.com", "hash456")
                )
                conn.commit()

            assert "UNIQUE constraint failed: users.username" in str(exc_info.value)

    def test_unique_constraint_enforced_on_email(self, tmp_path):
        """Test that UNIQUE constraint is enforced on email column."""
        db_path = tmp_path / "test.db"
        initialize_database(str(db_path))

        with get_connection(str(db_path)) as conn:
            cursor = conn.cursor()

            # Insert first user
            cursor.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                ("johndoe", "john@example.com", "hash123")
            )
            conn.commit()

            # Attempt to insert duplicate email
            with pytest.raises(sqlite3.IntegrityError) as exc_info:
                cursor.execute(
                    "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                    ("johndoe2", "john@example.com", "hash456")
                )
                conn.commit()

            assert "UNIQUE constraint failed: users.email" in str(exc_info.value)

    def test_case_insensitive_username_uniqueness(self, tmp_path):
        """Test that username uniqueness is case-insensitive (COLLATE NOCASE)."""
        db_path = tmp_path / "test.db"
        initialize_database(str(db_path))

        with get_connection(str(db_path)) as conn:
            cursor = conn.cursor()

            # Insert user with mixed case username
            cursor.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                ("JohnDoe", "john@example.com", "hash123")
            )
            conn.commit()

            # Attempt to insert same username with different case
            with pytest.raises(sqlite3.IntegrityError) as exc_info:
                cursor.execute(
                    "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                    ("johndoe", "john2@example.com", "hash456")
                )
                conn.commit()

            assert "UNIQUE constraint failed: users.username" in str(exc_info.value)

    def test_case_insensitive_email_uniqueness(self, tmp_path):
        """Test that email uniqueness is case-insensitive (COLLATE NOCASE)."""
        db_path = tmp_path / "test.db"
        initialize_database(str(db_path))

        with get_connection(str(db_path)) as conn:
            cursor = conn.cursor()

            # Insert user with mixed case email
            cursor.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                ("johndoe", "John@Example.com", "hash123")
            )
            conn.commit()

            # Attempt to insert same email with different case
            with pytest.raises(sqlite3.IntegrityError) as exc_info:
                cursor.execute(
                    "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                    ("johndoe2", "john@example.com", "hash456")
                )
                conn.commit()

            assert "UNIQUE constraint failed: users.email" in str(exc_info.value)

    def test_indexes_created(self, tmp_path):
        """Test that indexes are created on username and email columns."""
        db_path = tmp_path / "test.db"
        initialize_database(str(db_path))

        with get_connection(str(db_path)) as conn:
            cursor = conn.cursor()

            # Check for indexes
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='users'"
            )
            indexes = [row[0] for row in cursor.fetchall()]

            assert "idx_users_email" in indexes
            assert "idx_users_username" in indexes

    def test_wal_mode_enabled(self, tmp_path):
        """Test that WAL mode is enabled for concurrency."""
        db_path = tmp_path / "test.db"
        initialize_database(str(db_path))

        with get_connection(str(db_path)) as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA journal_mode")
            mode = cursor.fetchone()[0]

            assert mode.upper() == "WAL"

    def test_initialize_raises_error_for_nonexistent_directory(self):
        """Test that initialize_database raises error for non-existent directory."""
        db_path = "/nonexistent/directory/test.db"

        with pytest.raises(OSError) as exc_info:
            initialize_database(db_path)

        assert "does not exist" in str(exc_info.value)

    def test_created_at_defaults_to_current_timestamp(self, tmp_path):
        """Test that created_at column defaults to current timestamp."""
        db_path = tmp_path / "test.db"
        initialize_database(str(db_path))

        with get_connection(str(db_path)) as conn:
            cursor = conn.cursor()

            # Insert user without specifying created_at
            cursor.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                ("johndoe", "john@example.com", "hash123")
            )
            conn.commit()

            # Retrieve user and verify created_at is set
            cursor.execute("SELECT created_at FROM users WHERE username = ?", ("johndoe",))
            created_at = cursor.fetchone()[0]

            assert created_at is not None
            assert len(created_at) > 0  # Should be a timestamp string

    def test_autoincrement_id(self, tmp_path):
        """Test that id column auto-increments."""
        db_path = tmp_path / "test.db"
        initialize_database(str(db_path))

        with get_connection(str(db_path)) as conn:
            cursor = conn.cursor()

            # Insert two users
            cursor.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                ("user1", "user1@example.com", "hash1")
            )
            user1_id = cursor.lastrowid

            cursor.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                ("user2", "user2@example.com", "hash2")
            )
            user2_id = cursor.lastrowid

            conn.commit()

            assert user2_id == user1_id + 1

    def test_password_hash_not_null_constraint(self, tmp_path):
        """Test that password_hash column has NOT NULL constraint."""
        db_path = tmp_path / "test.db"
        initialize_database(str(db_path))

        with get_connection(str(db_path)) as conn:
            cursor = conn.cursor()

            # Attempt to insert user without password_hash
            with pytest.raises(sqlite3.IntegrityError) as exc_info:
                cursor.execute(
                    "INSERT INTO users (username, email) VALUES (?, ?)",
                    ("johndoe", "john@example.com")
                )
                conn.commit()

            assert "NOT NULL constraint failed: users.password_hash" in str(exc_info.value)

    def test_connection_context_manager_closes_connection(self, tmp_path):
        """Test that connection context manager properly closes connection."""
        db_path = tmp_path / "test.db"
        initialize_database(str(db_path))

        conn_ref = None
        with get_connection(str(db_path)) as conn:
            conn_ref = conn
            # Connection should be open inside context
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            assert cursor.fetchone() is not None

        # Connection should be closed after exiting context
        with pytest.raises(sqlite3.ProgrammingError):
            conn_ref.execute("SELECT 1")


class TestTableExists:
    """Tests for table_exists utility function."""

    def test_table_exists_returns_true_for_existing_table(self, tmp_path):
        """Test that table_exists returns True for existing table."""
        db_path = tmp_path / "test.db"
        initialize_database(str(db_path))

        assert table_exists(str(db_path), "users") is True

    def test_table_exists_returns_false_for_nonexistent_table(self, tmp_path):
        """Test that table_exists returns False for non-existent table."""
        db_path = tmp_path / "test.db"
        initialize_database(str(db_path))

        assert table_exists(str(db_path), "nonexistent_table") is False

    def test_table_exists_raises_error_for_invalid_database(self):
        """Test that table_exists raises error for invalid database path."""
        with pytest.raises(sqlite3.Error):
            table_exists("/nonexistent/path.db", "users")


# Pytest fixtures
@pytest.fixture
def tmp_path():
    """Create a temporary directory for test databases."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)
