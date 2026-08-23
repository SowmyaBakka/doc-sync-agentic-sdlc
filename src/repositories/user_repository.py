"""
User Repository - Data access layer for user operations.

This module implements the UserRepository with all database access methods
including race condition handling via database UNIQUE constraints.

Architecture Reference: Section 3.2.3 (Repository Layer)
Requirements: FR-5, FR-6, FR-7
Design Review: BLOCKER-2 (race condition handling with authoritative database constraints)
"""

import sqlite3
import logging
from typing import Optional

from src.database import get_connection
from src.models.user import User

logger = logging.getLogger(__name__)


class UsernameExistsError(Exception):
    """Raised when attempting to create a user with an existing username."""
    pass


class EmailExistsError(Exception):
    """Raised when attempting to create a user with an existing email."""
    pass


class DatabaseUnavailableError(Exception):
    """Raised when the database is temporarily unavailable (SQLITE_BUSY)."""
    pass


class UserRepository:
    """
    Repository for user data access operations.

    Provides CRUD operations for users with proper error handling for
    UNIQUE constraint violations and database concurrency issues.

    Architecture Reference: Section 3.2.3 (Repository Layer)
    """

    def __init__(self, db_path: str = "./app.db"):
        """
        Initialize the UserRepository.

        Args:
            db_path: Path to the SQLite database file
        """
        self.db_path = db_path

    def create_user(self, username: str, email: str, password_hash: str) -> User:
        """
        Create a new user in the database.

        This method provides authoritative uniqueness enforcement via database
        UNIQUE constraints. It catches SQLite constraint violations and maps
        them to appropriate error types for race condition handling.

        Args:
            username: User's username (case-insensitive unique)
            email: User's email (normalized to lowercase, case-insensitive unique)
            password_hash: Bcrypt hash of the user's password

        Returns:
            User object with generated ID and created_at timestamp

        Raises:
            UsernameExistsError: If username already exists (case-insensitive)
            EmailExistsError: If email already exists (case-insensitive)
            DatabaseUnavailableError: If database is busy (SQLITE_BUSY)
            sqlite3.Error: For other database errors

        Architecture Reference: Section 7.1 (Race Condition Handling)
        Design Review: BLOCKER-2 resolution
        """
        # Normalize email to lowercase before storage (per Section 6.3)
        normalized_email = email.lower()

        try:
            with get_connection(self.db_path) as conn:
                cursor = conn.cursor()

                # Use parameterized query to prevent SQL injection (NFR-4)
                cursor.execute(
                    "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                    (username, normalized_email, password_hash)
                )
                conn.commit()

                # Retrieve the created user with generated ID
                user_id = cursor.lastrowid
                cursor.execute(
                    "SELECT * FROM users WHERE id = ?",
                    (user_id,)
                )
                row = cursor.fetchone()

                if row is None:
                    raise sqlite3.Error(f"Failed to retrieve created user with id {user_id}")

                return User.from_db_row(row)

        except sqlite3.IntegrityError as e:
            # Map UNIQUE constraint violations to appropriate exceptions
            # This handles race conditions where fast-path checks pass but
            # concurrent requests insert the same username/email
            error_msg = str(e).lower()

            if "users.username" in error_msg or "username" in error_msg:
                logger.warning(f"Attempt to create user with duplicate username: {username}")
                raise UsernameExistsError(f"Username already exists: {username}")
            elif "users.email" in error_msg or "email" in error_msg:
                logger.warning(f"Attempt to create user with duplicate email: {normalized_email}")
                raise EmailExistsError(f"Email already registered: {email}")
            else:
                # Other integrity constraint violations
                logger.error(f"Integrity constraint violation: {e}")
                raise

        except sqlite3.OperationalError as e:
            # Handle SQLITE_BUSY errors (database locked)
            error_msg = str(e).lower()
            if "locked" in error_msg or "busy" in error_msg:
                logger.error(f"Database unavailable (SQLITE_BUSY): {e}")
                raise DatabaseUnavailableError("Database is temporarily unavailable. Please try again.")
            else:
                logger.error(f"Database operational error: {e}")
                raise

    def find_by_email(self, email: str) -> Optional[User]:
        """
        Find a user by email address (case-insensitive).

        Args:
            email: Email address to search for

        Returns:
            User object if found, None otherwise

        Architecture Reference: Section 3.2.3 (Repository Layer)
        Requirements: FR-11 (login by email)
        """
        # Normalize email to lowercase for case-insensitive lookup
        normalized_email = email.lower()

        try:
            with get_connection(self.db_path) as conn:
                cursor = conn.cursor()

                # Use parameterized query to prevent SQL injection
                # COLLATE NOCASE in schema ensures case-insensitive match
                cursor.execute(
                    "SELECT * FROM users WHERE email = ? COLLATE NOCASE",
                    (normalized_email,)
                )
                row = cursor.fetchone()

                if row is None:
                    return None

                return User.from_db_row(row)

        except sqlite3.Error as e:
            logger.error(f"Error finding user by email {normalized_email}: {e}")
            raise

    def find_by_username(self, username: str) -> Optional[User]:
        """
        Find a user by username (case-insensitive).

        Args:
            username: Username to search for

        Returns:
            User object if found, None otherwise

        Architecture Reference: Section 3.2.3 (Repository Layer)
        """
        try:
            with get_connection(self.db_path) as conn:
                cursor = conn.cursor()

                # Use parameterized query to prevent SQL injection
                # COLLATE NOCASE in schema ensures case-insensitive match
                cursor.execute(
                    "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
                    (username,)
                )
                row = cursor.fetchone()

                if row is None:
                    return None

                return User.from_db_row(row)

        except sqlite3.Error as e:
            logger.error(f"Error finding user by username {username}: {e}")
            raise

    def find_by_id(self, user_id: int) -> Optional[User]:
        """
        Find a user by their unique ID.

        Args:
            user_id: User's unique identifier (primary key)

        Returns:
            User object if found, None otherwise

        Architecture Reference: Section 3.2.3 (Repository Layer)
        """
        try:
            with get_connection(self.db_path) as conn:
                cursor = conn.cursor()

                # Use parameterized query to prevent SQL injection
                cursor.execute(
                    "SELECT * FROM users WHERE id = ?",
                    (user_id,)
                )
                row = cursor.fetchone()

                if row is None:
                    return None

                return User.from_db_row(row)

        except sqlite3.Error as e:
            logger.error(f"Error finding user by id {user_id}: {e}")
            raise

    def email_exists(self, email: str) -> bool:
        """
        Check if an email address is already registered (case-insensitive).

        This provides fast-path validation before expensive password hashing.
        Note: Database UNIQUE constraints are the authoritative enforcement
        mechanism (see create_user for race condition handling).

        Args:
            email: Email address to check

        Returns:
            True if email exists, False otherwise

        Architecture Reference: Section 7.1 (Fast-path validation)
        Design Review: BLOCKER-2 (fast-path + authoritative constraint)
        """
        # Normalize email to lowercase for case-insensitive check
        normalized_email = email.lower()

        try:
            with get_connection(self.db_path) as conn:
                cursor = conn.cursor()

                # Use parameterized query to prevent SQL injection
                cursor.execute(
                    "SELECT 1 FROM users WHERE email = ? COLLATE NOCASE LIMIT 1",
                    (normalized_email,)
                )
                return cursor.fetchone() is not None

        except sqlite3.Error as e:
            logger.error(f"Error checking if email exists {normalized_email}: {e}")
            raise

    def username_exists(self, username: str) -> bool:
        """
        Check if a username is already taken (case-insensitive).

        This provides fast-path validation before expensive password hashing.
        Note: Database UNIQUE constraints are the authoritative enforcement
        mechanism (see create_user for race condition handling).

        Args:
            username: Username to check

        Returns:
            True if username exists, False otherwise

        Architecture Reference: Section 7.1 (Fast-path validation)
        Design Review: BLOCKER-2 (fast-path + authoritative constraint)
        """
        try:
            with get_connection(self.db_path) as conn:
                cursor = conn.cursor()

                # Use parameterized query to prevent SQL injection
                cursor.execute(
                    "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE LIMIT 1",
                    (username,)
                )
                return cursor.fetchone() is not None

        except sqlite3.Error as e:
            logger.error(f"Error checking if username exists {username}: {e}")
            raise
