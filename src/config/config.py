"""
Configuration management module for loading and validating environment variables.

This module implements configuration loading with validation per architecture
Sections 9.1 and 9.2. It provides fail-fast validation at application startup
to ensure all required configuration is present and valid.

Environment Variables:
    JWT_SECRET_KEY: Required, min 32 characters
    JWT_EXPIRATION_HOURS: Optional (default 1), must be 1 per FR-14
    BCRYPT_WORK_FACTOR: Optional (default 12), range 10-14
    DATABASE_PATH: Optional (default "./app.db"), directory must be writable
    FLASK_ENV: Optional (default "production"), enum: development/production
"""

import os
import logging
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv


# Configure logging
logger = logging.getLogger(__name__)


class ConfigError(Exception):
    """Raised when configuration validation fails."""
    pass


class Config:
    """
    Application configuration loaded from environment variables.

    This class loads configuration from .env file and validates all values
    at initialization. Validation failures raise ConfigError immediately.
    """

    def __init__(self):
        """
        Initialize configuration by loading environment variables.

        Raises:
            ConfigError: If any validation fails
        """
        # Load environment variables from .env file
        load_dotenv()

        self._jwt_secret_key: Optional[str] = None
        self._jwt_expiration_hours: int = 1
        self._bcrypt_work_factor: int = 12
        self._database_path: str = "./app.db"
        self._flask_env: str = "production"

        # Load and validate configuration
        self._load_config()

    def _load_config(self):
        """Load all configuration values from environment variables."""
        # JWT_SECRET_KEY (required)
        self._jwt_secret_key = os.getenv("JWT_SECRET_KEY")

        # JWT_EXPIRATION_HOURS (optional, default 1)
        expiration_str = os.getenv("JWT_EXPIRATION_HOURS")
        if expiration_str:
            try:
                self._jwt_expiration_hours = int(expiration_str)
            except ValueError:
                raise ConfigError(
                    f"JWT_EXPIRATION_HOURS must be an integer, got: {expiration_str}"
                )

        # BCRYPT_WORK_FACTOR (optional, default 12)
        work_factor_str = os.getenv("BCRYPT_WORK_FACTOR")
        if work_factor_str:
            try:
                self._bcrypt_work_factor = int(work_factor_str)
            except ValueError:
                raise ConfigError(
                    f"BCRYPT_WORK_FACTOR must be an integer, got: {work_factor_str}"
                )

        # DATABASE_PATH (optional, default "./app.db")
        db_path = os.getenv("DATABASE_PATH")
        if db_path:
            self._database_path = db_path

        # FLASK_ENV (optional, default "production")
        flask_env = os.getenv("FLASK_ENV")
        if flask_env:
            self._flask_env = flask_env

    @property
    def JWT_SECRET_KEY(self) -> str:
        """
        JWT secret key for token signing.

        Returns:
            str: Secret key (min 32 characters)

        Raises:
            ConfigError: If not set or too short (enforced by validate_config)
        """
        return self._jwt_secret_key

    @property
    def JWT_EXPIRATION_HOURS(self) -> int:
        """
        JWT token expiration in hours.

        Returns:
            int: Expiration hours (must be 1 per FR-14)
        """
        return self._jwt_expiration_hours

    @property
    def BCRYPT_WORK_FACTOR(self) -> int:
        """
        Bcrypt work factor (hashing rounds).

        Returns:
            int: Work factor (range: 10-14)
        """
        return self._bcrypt_work_factor

    @property
    def DATABASE_PATH(self) -> str:
        """
        Path to SQLite database file.

        Returns:
            str: Database file path
        """
        return self._database_path

    @property
    def FLASK_ENV(self) -> str:
        """
        Flask environment (development or production).

        Returns:
            str: Environment name
        """
        return self._flask_env


def validate_config(config: Config) -> None:
    """
    Validate configuration values and fail fast if invalid.

    This function performs comprehensive validation of all configuration
    values per architecture Section 9.1. It raises ConfigError immediately
    if any validation fails, and logs warnings for non-critical issues.

    Args:
        config: Config instance to validate

    Raises:
        ConfigError: If any required validation fails
    """
    errors = []

    # Validate JWT_SECRET_KEY (required, min 32 characters)
    if not config.JWT_SECRET_KEY:
        errors.append("JWT_SECRET_KEY is required but not set")
    elif len(config.JWT_SECRET_KEY) < 32:
        errors.append(
            f"JWT_SECRET_KEY must be at least 32 characters, got {len(config.JWT_SECRET_KEY)} characters"
        )

    # Validate JWT_EXPIRATION_HOURS (must be exactly 1 per FR-14)
    if config.JWT_EXPIRATION_HOURS != 1:
        logger.warning(
            f"JWT_EXPIRATION_HOURS is set to {config.JWT_EXPIRATION_HOURS}, "
            f"but FR-14 requires it to be exactly 1 hour. "
            f"This may cause token expiration issues."
        )

    # Validate BCRYPT_WORK_FACTOR (range: 10-14)
    if config.BCRYPT_WORK_FACTOR < 10 or config.BCRYPT_WORK_FACTOR > 14:
        errors.append(
            f"BCRYPT_WORK_FACTOR must be between 10 and 14, got {config.BCRYPT_WORK_FACTOR}"
        )

    # Validate DATABASE_PATH (directory must exist and be writable)
    db_path = Path(config.DATABASE_PATH)
    db_dir = db_path.parent

    # If directory is current directory (.), it should exist
    # Otherwise, check if parent directory exists
    if str(db_dir) == ".":
        db_dir = Path.cwd()

    if not db_dir.exists():
        errors.append(
            f"DATABASE_PATH directory does not exist: {db_dir}"
        )
    elif not os.access(db_dir, os.W_OK):
        errors.append(
            f"DATABASE_PATH directory is not writable: {db_dir}"
        )

    # Validate FLASK_ENV (enum: development or production)
    valid_envs = ["development", "production"]
    if config.FLASK_ENV not in valid_envs:
        errors.append(
            f"FLASK_ENV must be one of {valid_envs}, got: {config.FLASK_ENV}"
        )

    # Fail fast if any errors occurred
    if errors:
        error_message = "Configuration validation failed:\n" + "\n".join(f"  - {err}" for err in errors)
        raise ConfigError(error_message)

    logger.info("Configuration validation passed")
