"""
User model and API request/response data structures.

This module defines data classes for the User entity and API request/response
structures for registration and login operations.

Architecture Reference: Section 4.3 (User Model)
Requirements: FR-1, FR-10
"""

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional


@dataclass
class User:
    """
    Represents a user entity from the database.

    Attributes:
        id: Unique user identifier (database primary key)
        username: Username (3-20 alphanumeric characters and underscores)
        email: Email address (case-insensitive unique)
        password_hash: Bcrypt hash of the user's password
        created_at: Timestamp when the user was created

    Architecture Reference: Section 4.1 (Database Schema)
    """
    id: int
    username: str
    email: str
    password_hash: str
    created_at: datetime

    @classmethod
    def from_db_row(cls, row) -> "User":
        """
        Create a User instance from a database row.

        Args:
            row: SQLite row object (with row_factory set to sqlite3.Row)

        Returns:
            User instance populated from the database row

        Example:
            >>> cursor.execute("SELECT * FROM users WHERE id=?", (1,))
            >>> row = cursor.fetchone()
            >>> user = User.from_db_row(row)
        """
        # Parse created_at as datetime if it's a string
        created_at = row["created_at"]
        if isinstance(created_at, str):
            # SQLite returns timestamps as strings in ISO format
            created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        elif isinstance(created_at, datetime):
            created_at = created_at
        else:
            # Handle UNIX timestamp (seconds since epoch)
            created_at = datetime.fromtimestamp(created_at)

        return cls(
            id=row["id"],
            username=row["username"],
            email=row["email"],
            password_hash=row["password_hash"],
            created_at=created_at
        )

    def to_dict(self, exclude_password: bool = True) -> dict:
        """
        Convert User to a dictionary for JSON serialization.

        Args:
            exclude_password: If True (default), exclude password_hash from output

        Returns:
            Dictionary representation of the User

        Example:
            >>> user.to_dict()
            {'id': 1, 'username': 'johndoe', 'email': 'john@example.com',
             'created_at': '2026-08-23T14:30:00Z'}
        """
        data = asdict(self)

        # Exclude password_hash for security (per Section 6.3)
        if exclude_password:
            data.pop("password_hash", None)

        # Format datetime as ISO 8601 string
        if isinstance(data.get("created_at"), datetime):
            data["created_at"] = data["created_at"].isoformat() + "Z"

        return data


@dataclass
class RegistrationRequest:
    """
    Request data structure for user registration.

    Attributes:
        username: Desired username (3-20 alphanumeric + underscore)
        email: Email address
        password: Plain text password (will be hashed before storage)

    Architecture Reference: Section 5.1 (POST /api/register)
    Requirements: FR-1
    """
    username: str
    email: str
    password: str

    @classmethod
    def from_dict(cls, data: dict) -> "RegistrationRequest":
        """
        Create a RegistrationRequest from a dictionary.

        Args:
            data: Dictionary containing username, email, password

        Returns:
            RegistrationRequest instance

        Raises:
            KeyError: If required fields are missing
        """
        return cls(
            username=data["username"],
            email=data["email"],
            password=data["password"]
        )


@dataclass
class RegistrationResponse:
    """
    Response data structure for successful user registration.

    Attributes:
        user_id: Unique identifier of the created user
        username: Username of the created user
        email: Email of the created user
        created_at: Timestamp when the user was created (ISO 8601 format)

    Architecture Reference: Section 5.1 (POST /api/register)
    Requirements: FR-1
    """
    user_id: int
    username: str
    email: str
    created_at: str  # ISO 8601 formatted string

    @classmethod
    def from_user(cls, user: User) -> "RegistrationResponse":
        """
        Create a RegistrationResponse from a User object.

        Args:
            user: User instance (typically just created)

        Returns:
            RegistrationResponse with user data (excluding password)
        """
        created_at_str = user.created_at.isoformat() + "Z" if isinstance(user.created_at, datetime) else user.created_at
        return cls(
            user_id=user.id,
            username=user.username,
            email=user.email,
            created_at=created_at_str
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


@dataclass
class LoginRequest:
    """
    Request data structure for user login.

    Attributes:
        email: User's email address
        password: User's plain text password

    Architecture Reference: Section 5.2 (POST /api/login)
    Requirements: FR-10
    """
    email: str
    password: str

    @classmethod
    def from_dict(cls, data: dict) -> "LoginRequest":
        """
        Create a LoginRequest from a dictionary.

        Args:
            data: Dictionary containing email and password

        Returns:
            LoginRequest instance

        Raises:
            KeyError: If required fields are missing
        """
        return cls(
            email=data["email"],
            password=data["password"]
        )


@dataclass
class LoginResponse:
    """
    Response data structure for successful login.

    Attributes:
        token: JWT token for authentication
        user_id: Unique identifier of the authenticated user
        username: Username of the authenticated user
        expires_at: Token expiration timestamp (ISO 8601 format)

    Architecture Reference: Section 5.2 (POST /api/login)
    Requirements: FR-10, FR-12, FR-13, FR-14
    """
    token: str
    user_id: int
    username: str
    expires_at: str  # ISO 8601 formatted string

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)
