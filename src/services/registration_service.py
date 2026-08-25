"""
RegistrationService - Business logic for user registration.

This service orchestrates the user registration flow with comprehensive
validation, password hashing, and uniqueness enforcement per architecture
Sections 3.2.2 and 7.1.

Architecture Reference: Section 3.2.2 (RegistrationService), Section 7.1 (Registration Flow)
Requirements: FR-1, FR-2, FR-3, FR-4, FR-5, FR-6, FR-7, FR-8, FR-9, FR-17
Design Review: BLOCKER-2 (race condition handling), BLOCKER-3 (ASCII-only usernames)
"""

import logging
from typing import Optional

from src.models.user import User
from src.repositories.user_repository import UserRepository
from src.utils.validators import validate_username, validate_email, validate_password
from src.utils.password import hash_password
from src.exceptions import (
    MissingFieldError,
    InvalidUsernameError,
    InvalidEmailError,
    InvalidPasswordError,
    UsernameExistsError,
    EmailExistsError
)

# Configure logger (never log plaintext passwords per FR-9)
logger = logging.getLogger(__name__)


class RegistrationService:
    """
    Service for user registration with validation and security controls.

    This service implements the registration flow per architecture Section 7.1:
    1. Validate all inputs (username, email, password)
    2. Check uniqueness via repository (fast-path)
    3. Hash password with bcrypt
    4. Create user via repository (authoritative constraint enforcement)

    Architecture Reference: Section 3.2.2 (RegistrationService)
    Requirements: FR-1 through FR-9, FR-17
    """

    def __init__(self, user_repository: Optional[UserRepository] = None, db_path: str = "./app.db"):
        """
        Initialize the RegistrationService.

        Args:
            user_repository: UserRepository instance (optional, creates default if None)
            db_path: Path to SQLite database (used if user_repository is None)
        """
        self.user_repository = user_repository or UserRepository(db_path=db_path)

    def register_user(self, username: str, email: str, password: str) -> User:
        """
        Register a new user with comprehensive validation and security controls.

        This method implements the registration flow per architecture Section 7.1:
        1. Validate username format (FR-2)
        2. Validate email format (FR-3)
        3. Validate password complexity (FR-4)
        4. Check username existence (FR-6, fast-path)
        5. Check email existence (FR-7, fast-path)
        6. Hash password with bcrypt (FR-8, discard plaintext immediately)
        7. Create user via repository (FR-5, authoritative constraint enforcement)

        Args:
            username: Desired username (3-20 alphanumeric + underscore)
            email: Email address
            password: Plain text password (will be hashed, never logged or stored)

        Returns:
            User object with generated ID and created_at timestamp

        Raises:
            MissingFieldError: If username, email, or password is empty string
            InvalidUsernameError: If username fails validation (FR-2)
            InvalidEmailError: If email fails validation (FR-3)
            InvalidPasswordError: If password fails validation (FR-4)
            UsernameExistsError: If username already exists (FR-6, fast-path or constraint)
            EmailExistsError: If email already registered (FR-7, fast-path or constraint)
            DatabaseUnavailableError: If database is temporarily unavailable

        Architecture Reference: Section 7.1 (Registration Flow)
        Security: Plaintext password never logged or stored (FR-9)
        """
        # SECURITY: Log registration attempt without sensitive data (no password logging)
        logger.info(f"Registration attempt for username: {username}, email: {email}")

        # Step 1: Validate username format (FR-2)
        is_valid, error_msg = validate_username(username)
        if not is_valid:
            if error_msg == "MISSING_FIELD":
                logger.warning("Registration failed: username is empty")
                raise MissingFieldError("username")
            else:
                logger.warning(f"Registration failed: invalid username format - {error_msg}")
                raise InvalidUsernameError(error_msg)

        # Step 2: Validate email format (FR-3)
        is_valid, error_msg = validate_email(email)
        if not is_valid:
            if error_msg == "MISSING_FIELD":
                logger.warning("Registration failed: email is empty")
                raise MissingFieldError("email")
            else:
                logger.warning(f"Registration failed: invalid email format - {error_msg}")
                raise InvalidEmailError(error_msg)

        # Step 3: Validate password complexity (FR-4)
        is_valid, error_msg = validate_password(password)
        if not is_valid:
            if error_msg == "MISSING_FIELD":
                logger.warning("Registration failed: password is empty")
                raise MissingFieldError("password")
            else:
                logger.warning("Registration failed: invalid password complexity")
                raise InvalidPasswordError(error_msg)

        # Step 4: Check username existence (FR-6, fast-path validation)
        # This provides friendly error messages before expensive bcrypt hashing
        # Note: Database UNIQUE constraints are the authoritative enforcement (race condition handling)
        if self.user_repository.username_exists(username):
            logger.warning(f"Registration failed: username already exists - {username}")
            raise UsernameExistsError()

        # Step 5: Check email existence (FR-7, fast-path validation)
        # Normalize email to lowercase for case-insensitive check (per Section 6.3)
        normalized_email = email.lower()
        if self.user_repository.email_exists(normalized_email):
            logger.warning(f"Registration failed: email already registered - {normalized_email}")
            raise EmailExistsError()

        # Step 6: Hash password with bcrypt (FR-8)
        # SECURITY: Discard plaintext immediately after hashing (FR-9)
        # Note: hash_password uses work factor from BCRYPT_WORK_FACTOR env var
        try:
            password_hash = hash_password(password)
            # SECURITY: Explicitly clear plaintext from memory (best effort)
            # Note: Python's string immutability means we can't truly zero memory,
            # but we signal intent and ensure no further references
            password = None  # noqa: F841
            logger.debug("Password hashed successfully")
        except Exception as e:
            logger.error(f"Password hashing failed: {e}")
            raise

        # Step 7: Create user via repository (FR-5)
        # The repository handles race conditions by catching database UNIQUE constraint
        # violations and re-raising appropriate exceptions (UsernameExistsError, EmailExistsError)
        try:
            user = self.user_repository.create_user(
                username=username,
                email=normalized_email,
                password_hash=password_hash
            )
            logger.info(f"User registered successfully: user_id={user.id}, username={user.username}")
            return user
        except (UsernameExistsError, EmailExistsError):
            # Race condition: Fast-path checks passed but concurrent request
            # inserted the same username/email. Repository caught constraint violation.
            # Re-raise the exception from repository (already logged there)
            raise
        except Exception as e:
            logger.error(f"User creation failed: {e}")
            raise
