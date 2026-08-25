"""
Unit tests for configuration management module.

Tests cover:
- Config loading with valid .env file
- Validation failures for all required and optional fields
- Default value handling
- Edge cases and error messages
"""

import os
import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch
from src.config.config import Config, validate_config, ConfigError


class TestConfigLoading:
    """Test configuration loading from environment variables."""

    def test_load_config_with_all_variables(self, monkeypatch):
        """Test config loading with all environment variables set."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.setenv("JWT_EXPIRATION_HOURS", "1")
        monkeypatch.setenv("BCRYPT_WORK_FACTOR", "12")
        monkeypatch.setenv("DATABASE_PATH", "./test.db")
        monkeypatch.setenv("FLASK_ENV", "development")

        config = Config()

        assert config.JWT_SECRET_KEY == "a" * 32
        assert config.JWT_EXPIRATION_HOURS == 1
        assert config.BCRYPT_WORK_FACTOR == 12
        assert config.DATABASE_PATH == "./test.db"
        assert config.FLASK_ENV == "development"

    def test_load_config_with_defaults(self, monkeypatch):
        """Test config loading with only required variables, defaults applied."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        # Clear optional variables to test defaults
        monkeypatch.delenv("JWT_EXPIRATION_HOURS", raising=False)
        monkeypatch.delenv("BCRYPT_WORK_FACTOR", raising=False)
        monkeypatch.delenv("DATABASE_PATH", raising=False)
        monkeypatch.delenv("FLASK_ENV", raising=False)

        config = Config()

        assert config.JWT_SECRET_KEY == "a" * 32
        assert config.JWT_EXPIRATION_HOURS == 1  # Default
        assert config.BCRYPT_WORK_FACTOR == 12  # Default
        assert config.DATABASE_PATH == "./app.db"  # Default
        assert config.FLASK_ENV == "production"  # Default

    def test_load_config_invalid_integer_jwt_expiration(self, monkeypatch):
        """Test config loading fails with non-integer JWT_EXPIRATION_HOURS."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.setenv("JWT_EXPIRATION_HOURS", "not-an-integer")

        with pytest.raises(ConfigError) as excinfo:
            Config()

        assert "JWT_EXPIRATION_HOURS must be an integer" in str(excinfo.value)

    def test_load_config_invalid_integer_bcrypt_work_factor(self, monkeypatch):
        """Test config loading fails with non-integer BCRYPT_WORK_FACTOR."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.setenv("BCRYPT_WORK_FACTOR", "not-an-integer")

        with pytest.raises(ConfigError) as excinfo:
            Config()

        assert "BCRYPT_WORK_FACTOR must be an integer" in str(excinfo.value)


class TestValidateConfig:
    """Test configuration validation function."""

    def test_validate_config_all_valid(self, monkeypatch):
        """Test validation passes with all valid configuration."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.setenv("JWT_EXPIRATION_HOURS", "1")
        monkeypatch.setenv("BCRYPT_WORK_FACTOR", "12")
        monkeypatch.setenv("DATABASE_PATH", "./test.db")
        monkeypatch.setenv("FLASK_ENV", "production")

        config = Config()
        # Should not raise any exception
        validate_config(config)

    def test_validate_config_missing_jwt_secret_key(self, monkeypatch):
        """Test validation fails if JWT_SECRET_KEY is missing."""
        monkeypatch.delenv("JWT_SECRET_KEY", raising=False)

        config = Config()

        with pytest.raises(ConfigError) as excinfo:
            validate_config(config)

        assert "JWT_SECRET_KEY is required but not set" in str(excinfo.value)

    def test_validate_config_short_jwt_secret_key(self, monkeypatch):
        """Test validation fails if JWT_SECRET_KEY is too short (< 32 chars)."""
        monkeypatch.setenv("JWT_SECRET_KEY", "short")  # Only 5 characters

        config = Config()

        with pytest.raises(ConfigError) as excinfo:
            validate_config(config)

        assert "JWT_SECRET_KEY must be at least 32 characters" in str(excinfo.value)
        assert "got 5 characters" in str(excinfo.value)

    def test_validate_config_jwt_secret_key_exactly_32_chars(self, monkeypatch):
        """Test validation passes with JWT_SECRET_KEY exactly 32 characters."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)

        config = Config()
        # Should not raise exception
        validate_config(config)

    def test_validate_config_bcrypt_work_factor_too_low(self, monkeypatch):
        """Test validation fails if BCRYPT_WORK_FACTOR is below 10."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.setenv("BCRYPT_WORK_FACTOR", "9")

        config = Config()

        with pytest.raises(ConfigError) as excinfo:
            validate_config(config)

        assert "BCRYPT_WORK_FACTOR must be between 10 and 14" in str(excinfo.value)
        assert "got 9" in str(excinfo.value)

    def test_validate_config_bcrypt_work_factor_too_high(self, monkeypatch):
        """Test validation fails if BCRYPT_WORK_FACTOR is above 14."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.setenv("BCRYPT_WORK_FACTOR", "15")

        config = Config()

        with pytest.raises(ConfigError) as excinfo:
            validate_config(config)

        assert "BCRYPT_WORK_FACTOR must be between 10 and 14" in str(excinfo.value)
        assert "got 15" in str(excinfo.value)

    def test_validate_config_bcrypt_work_factor_valid_range(self, monkeypatch):
        """Test validation passes with BCRYPT_WORK_FACTOR in valid range (10-14)."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)

        for work_factor in [10, 11, 12, 13, 14]:
            monkeypatch.setenv("BCRYPT_WORK_FACTOR", str(work_factor))
            config = Config()
            # Should not raise exception
            validate_config(config)

    def test_validate_config_jwt_expiration_hours_not_one_warning(self, monkeypatch, caplog):
        """Test validation warns if JWT_EXPIRATION_HOURS is not 1."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.setenv("JWT_EXPIRATION_HOURS", "2")

        config = Config()

        with caplog.at_level("WARNING"):
            validate_config(config)

        assert "JWT_EXPIRATION_HOURS is set to 2" in caplog.text
        assert "FR-14 requires it to be exactly 1 hour" in caplog.text

    def test_validate_config_database_path_unwritable_directory(self, monkeypatch):
        """Test validation fails if DATABASE_PATH directory is not writable."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)

        # Mock os.access to simulate unwritable directory
        with patch('os.access') as mock_access:
            def access_side_effect(path, mode):
                # Return False for write access, True for other checks
                if mode == os.W_OK:
                    return False
                return True

            mock_access.side_effect = access_side_effect
            monkeypatch.setenv("DATABASE_PATH", "./test.db")

            config = Config()

            with pytest.raises(ConfigError) as excinfo:
                validate_config(config)

            assert "DATABASE_PATH directory is not writable" in str(excinfo.value)

    def test_validate_config_database_path_nonexistent_directory(self, monkeypatch):
        """Test validation fails if DATABASE_PATH directory does not exist."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.setenv("DATABASE_PATH", "/nonexistent/path/test.db")

        config = Config()

        with pytest.raises(ConfigError) as excinfo:
            validate_config(config)

        assert "DATABASE_PATH directory does not exist" in str(excinfo.value)

    def test_validate_config_database_path_current_directory(self, monkeypatch):
        """Test validation passes with DATABASE_PATH in current directory."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.setenv("DATABASE_PATH", "./test.db")

        config = Config()
        # Should not raise exception (current directory is writable)
        validate_config(config)

    def test_validate_config_flask_env_invalid(self, monkeypatch):
        """Test validation fails if FLASK_ENV is not development or production."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.setenv("FLASK_ENV", "staging")

        config = Config()

        with pytest.raises(ConfigError) as excinfo:
            validate_config(config)

        assert "FLASK_ENV must be one of" in str(excinfo.value)
        assert "staging" in str(excinfo.value)

    def test_validate_config_flask_env_valid_values(self, monkeypatch):
        """Test validation passes with valid FLASK_ENV values."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)

        for env in ["development", "production"]:
            monkeypatch.setenv("FLASK_ENV", env)
            config = Config()
            # Should not raise exception
            validate_config(config)

    def test_validate_config_multiple_errors(self, monkeypatch):
        """Test validation reports all errors when multiple validations fail."""
        monkeypatch.setenv("JWT_SECRET_KEY", "short")  # Too short
        monkeypatch.setenv("BCRYPT_WORK_FACTOR", "20")  # Too high
        monkeypatch.setenv("FLASK_ENV", "invalid")  # Invalid enum
        monkeypatch.setenv("DATABASE_PATH", "/nonexistent/test.db")  # Nonexistent directory

        config = Config()

        with pytest.raises(ConfigError) as excinfo:
            validate_config(config)

        error_message = str(excinfo.value)
        assert "JWT_SECRET_KEY must be at least 32 characters" in error_message
        assert "BCRYPT_WORK_FACTOR must be between 10 and 14" in error_message
        assert "FLASK_ENV must be one of" in error_message
        assert "DATABASE_PATH directory does not exist" in error_message


class TestConfigDefaultValues:
    """Test default values are applied correctly."""

    def test_default_jwt_expiration_hours(self, monkeypatch):
        """Test JWT_EXPIRATION_HOURS defaults to 1."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.delenv("JWT_EXPIRATION_HOURS", raising=False)

        config = Config()
        assert config.JWT_EXPIRATION_HOURS == 1

    def test_default_bcrypt_work_factor(self, monkeypatch):
        """Test BCRYPT_WORK_FACTOR defaults to 12."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.delenv("BCRYPT_WORK_FACTOR", raising=False)

        config = Config()
        assert config.BCRYPT_WORK_FACTOR == 12

    def test_default_database_path(self, monkeypatch):
        """Test DATABASE_PATH defaults to ./app.db."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.delenv("DATABASE_PATH", raising=False)

        config = Config()
        assert config.DATABASE_PATH == "./app.db"

    def test_default_flask_env(self, monkeypatch):
        """Test FLASK_ENV defaults to production."""
        monkeypatch.setenv("JWT_SECRET_KEY", "a" * 32)
        monkeypatch.delenv("FLASK_ENV", raising=False)

        config = Config()
        assert config.FLASK_ENV == "production"
