"""
Authentication Service - Business logic for user login and JWT generation.

This module implements the AuthenticationService with password verification
and JWT token generation per architecture Sections 3.2.2 and 7.2.

Architecture Reference: Section 3.2.2 (AuthenticationService), Section 7.2 (Login Flow)
Requirements: FR-10, FR-11, FR-12, FR-13, FR-14, FR-15
Security: Section 6.3 (username enumeration prevention with combined error messages)
"""

import time
from datetime import datetime
from typing import Dict

from src.repositories.user_repository import UserRepository
from src.utils.password import verify_password
from src.utils.jwt_util import generate_token
from src.exceptions import (
    MissingFieldError,
    InvalidCredentialsError
)


class AuthenticationService:
    """
    Service for user authentication and JWT token generation.

    Provides secure login functionality with password verification and
    JWT token generation. Prevents username enumeration by using identical
    error messages for "email not found" and "password incorrect" scenarios.

    Architecture Reference: Section 3.2.2 (AuthenticationService)
    Security: Section 6.3 (username enumeration prevention)
    """

    def __init__(self, user_repository: UserRepository = None):
        """
        Initialize the AuthenticationService.

        Args:
            user_repository: UserRepository instance (default: creates new instance)
        """
        self.user_repository = user_repository or UserRepository()

    def authenticate(self, email: str, password: str) -> Dict[str, any]:
        """
        Authenticate a user and generate a JWT token.

        This method implements the login flow per architecture Section 7.2:
        1. Validate email and password not empty (raise MissingFieldError if empty)
        2. Normalize email to lowercase
        3. Find user by email via repository (returns None if not found)
        4. If user not found, raise InvalidCredentialsError (combined error message)
        5. Verify password against stored bcrypt hash
        6. If password incorrect, raise InvalidCredentialsError (combined error message)
        7. Generate JWT token with user_id, username, email
        8. Calculate expires_at timestamp (issued_at + 3600 seconds)
        9. Return dict with token, user_id, username, expires_at

        Args:
            email: User's email address
            password: User's plaintext password

        Returns:
            dict: Response dictionary with structure:
                {
                    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                    "user_id": 123,
                    "username": "johndoe",
                    "expires_at": "2026-08-23T15:30:00Z"
                }

        Raises:
            MissingFieldError: If email or password is empty
            InvalidCredentialsError: If email not found or password incorrect
                (combined error message: "Invalid email or password")

        Security Notes:
            - Combined error message prevents username enumeration (Section 6.3)
            - Email lookup is case-insensitive (normalized to lowercase)
            - Password verification uses constant-time comparison (bcrypt)
            - Bcrypt exceptions treated as invalid credentials (no information leakage)

        Architecture Reference: Section 7.2 (Login Flow)
        Requirements: FR-10, FR-11, FR-12, FR-13, FR-14, FR-15
        """
        # Step 1: Validate email and password not empty
        if not email or not email.strip():
            raise MissingFieldError("email")
        if not password or not password.strip():
            raise MissingFieldError("password")

        # Step 2: Normalize email to lowercase (per Section 6.3)
        normalized_email = email.lower()

        # Step 3: Find user by email via repository
        user = self.user_repository.find_by_email(normalized_email)

        # Step 4: If user not found, raise InvalidCredentialsError
        # Use combined error message to prevent username enumeration
        if user is None:
            raise InvalidCredentialsError("Invalid email or password")

        # Step 5: Verify password against stored bcrypt hash
        try:
            password_valid = verify_password(password, user.password_hash)
        except Exception:
            # Treat any bcrypt exception as invalid credentials
            # This prevents information leakage about hash validity
            password_valid = False

        # Step 6: If password incorrect, raise InvalidCredentialsError
        # Use same error message as "email not found" to prevent enumeration
        if not password_valid:
            raise InvalidCredentialsError("Invalid email or password")

        # Step 7: Generate JWT token with user_id, username, email
        token = generate_token(
            user_id=user.id,
            username=user.username,
            email=user.email
        )

        # Step 8: Calculate expires_at timestamp (issued_at + 3600 seconds)
        # issued_at is current time (same as token generation)
        current_time = int(time.time())
        expires_at_timestamp = current_time + 3600  # 1 hour = 3600 seconds

        # Convert to ISO 8601 string format for response
        expires_at_dt = datetime.fromtimestamp(expires_at_timestamp)
        expires_at_str = expires_at_dt.isoformat() + "Z"

        # Step 9: Return response dict matching Section 5.2 format
        return {
            "token": token,
            "user_id": user.id,
            "username": user.username,
            "expires_at": expires_at_str
        }
