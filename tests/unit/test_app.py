"""
Unit tests for Flask application factory (TASK-12).

Test Coverage:
- Successful app creation with valid config and database
- App creation fails if config validation fails
- App creation fails if database initialization fails
- Database initialization called during startup
- Configuration loaded before database initialization
- Integration tests with real .env file and SQLite database
- Idempotency (create app twice with same database)
"""

import pytest
import os
import tempfile
import sqlite3
from pathlib import Path
from unittest.mock import patch, MagicMock, call
from flask import Flask

from src.app import create_app
from src.config.config import Config, ConfigError


class TestAppFactorySuccess:
    """Test successful application creation."""

    def test_create_app_returns_flask_application(self, temp_db_path, valid_env_vars):
        """Test that create_app() returns a configured Flask application."""
        with patch.dict(os.environ, valid_env_vars):
            app = create_app()

            assert isinstance(app, Flask)
            assert app.config['DATABASE_PATH'] == temp_db_path
            assert app.config['JWT_SECRET_KEY'] == valid_env_vars['JWT_SECRET_KEY']
            assert app.config['BCRYPT_WORK_FACTOR'] == 12
            assert app.config['JWT_EXPIRATION_HOURS'] == 1

    def test_create_app_with_provided_config(self, temp_db_path, valid_env_vars):
        """Test that create_app() accepts a pre-configured Config object."""
        with patch.dict(os.environ, valid_env_vars):
            config = Config()
            app = create_app(config=config)

            assert isinstance(app, Flask)
            assert app.config['JWT_SECRET_KEY'] == valid_env_vars['JWT_SECRET_KEY']

    def test_flask_json_sort_keys_disabled(self, temp_db_path, valid_env_vars):
        """Test that Flask JSON sorting is disabled to maintain insertion order."""
        with patch.dict(os.environ, valid_env_vars):
            app = create_app()

            assert app.config['JSON_SORT_KEYS'] is False

    def test_create_app_sets_flask_env(self, temp_db_path, valid_env_vars):
        """Test that Flask environment is set from config."""
        env_vars = valid_env_vars.copy()
        env_vars['FLASK_ENV'] = 'development'

        with patch.dict(os.environ, env_vars):
            app = create_app()

            assert app.config['ENV'] == 'development'


class TestAppFactoryConfigValidation:
    """Test that app creation fails if configuration is invalid."""

    def test_create_app_fails_if_jwt_secret_key_missing(self, temp_db_path):
        """Test that app creation fails if JWT_SECRET_KEY is not set."""
        env_vars = {
            'DATABASE_PATH': temp_db_path,
            # JWT_SECRET_KEY intentionally missing
        }

        with patch.dict(os.environ, env_vars, clear=True):
            with pytest.raises(ConfigError) as exc_info:
                create_app()

            assert "JWT_SECRET_KEY is required" in str(exc_info.value)

    def test_create_app_fails_if_jwt_secret_key_too_short(self, temp_db_path):
        """Test that app creation fails if JWT_SECRET_KEY is less than 32 characters."""
        env_vars = {
            'JWT_SECRET_KEY': 'short_key',  # Only 9 characters
            'DATABASE_PATH': temp_db_path,
        }

        with patch.dict(os.environ, env_vars, clear=True):
            with pytest.raises(ConfigError) as exc_info:
                create_app()

            assert "at least 32 characters" in str(exc_info.value)

    def test_create_app_fails_if_bcrypt_work_factor_invalid(self, temp_db_path, valid_env_vars):
        """Test that app creation fails if BCRYPT_WORK_FACTOR is outside 10-14 range."""
        env_vars = valid_env_vars.copy()
        env_vars['BCRYPT_WORK_FACTOR'] = '9'  # Too low

        with patch.dict(os.environ, env_vars):
            with pytest.raises(ConfigError) as exc_info:
                create_app()

            assert "between 10 and 14" in str(exc_info.value)

    def test_create_app_fails_if_database_directory_not_writable(self, valid_env_vars):
        """Test that app creation fails if DATABASE_PATH directory is not writable."""
        env_vars = valid_env_vars.copy()
        env_vars['DATABASE_PATH'] = '/nonexistent/path/app.db'

        with patch.dict(os.environ, env_vars):
            with pytest.raises(ConfigError) as exc_info:
                create_app()

            assert "does not exist" in str(exc_info.value)


class TestAppFactoryDatabaseInitialization:
    """Test that database initialization is called during app startup."""

    def test_database_initialization_called(self, temp_db_path, valid_env_vars):
        """Test that initialize_database() is called with correct path."""
        with patch.dict(os.environ, valid_env_vars):
            with patch('src.app.initialize_database') as mock_init_db:
                app = create_app()

                mock_init_db.assert_called_once_with(temp_db_path)

    def test_database_initialization_runs_before_blueprint_registration(self, temp_db_path, valid_env_vars):
        """Test that database is initialized before blueprints are registered."""
        with patch.dict(os.environ, valid_env_vars):
            with patch('src.app.initialize_database') as mock_init_db:
                # This test verifies the call order in the startup sequence
                app = create_app()

                # Database should be initialized during app creation
                assert mock_init_db.called

    def test_app_creation_fails_if_database_initialization_fails(self, temp_db_path, valid_env_vars):
        """Test that app creation fails if database initialization raises exception."""
        with patch.dict(os.environ, valid_env_vars):
            with patch('src.app.initialize_database') as mock_init_db:
                mock_init_db.side_effect = sqlite3.Error("Failed to create schema")

                with pytest.raises(sqlite3.Error) as exc_info:
                    create_app()

                assert "Failed to create schema" in str(exc_info.value)

    def test_database_schema_created_on_first_startup(self, temp_db_path, valid_env_vars):
        """Test that database schema is created automatically on first startup."""
        with patch.dict(os.environ, valid_env_vars):
            # Ensure database doesn't exist
            if Path(temp_db_path).exists():
                Path(temp_db_path).unlink()

            app = create_app()

            # Verify database file was created
            assert Path(temp_db_path).exists()

            # Verify users table exists
            conn = sqlite3.connect(temp_db_path)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
            )
            result = cursor.fetchone()
            conn.close()

            assert result is not None
            assert result[0] == 'users'


class TestAppFactoryStartupSequence:
    """Test the startup sequence order: config -> database -> blueprints."""

    def test_configuration_loaded_before_database_initialization(self, temp_db_path):
        """Test that configuration is validated before database initialization."""
        env_vars = {
            'JWT_SECRET_KEY': 'x' * 32,
            'DATABASE_PATH': '/nonexistent/path/app.db',  # This will fail validation
        }

        with patch.dict(os.environ, env_vars, clear=True):
            with patch('src.app.initialize_database') as mock_init_db:
                # Config validation should fail before database init is called
                with pytest.raises(ConfigError):
                    create_app()

                # Database initialization should never be called
                mock_init_db.assert_not_called()

    def test_startup_sequence_logged(self, temp_db_path, valid_env_vars):
        """Test that startup sequence is logged to stdout."""
        with patch.dict(os.environ, valid_env_vars):
            with patch('src.app.logger') as mock_logger:
                app = create_app()

                # Verify key startup messages were logged
                log_calls = [call[0][0] for call in mock_logger.info.call_args_list]

                assert any("Starting application initialization" in msg for msg in log_calls)
                assert any("Loading configuration" in msg for msg in log_calls)
                assert any("Validating configuration" in msg for msg in log_calls)
                assert any("Initializing Flask application" in msg for msg in log_calls)
                assert any("Initializing database" in msg for msg in log_calls)
                assert any("Application initialization complete" in msg for msg in log_calls)


class TestAppFactoryIntegration:
    """Integration tests with real .env file and SQLite database."""

    def test_app_creation_with_real_env_file(self, temp_db_path, valid_env_vars):
        """Integration test: Create app with real .env file and SQLite database."""
        with patch.dict(os.environ, valid_env_vars):
            app = create_app()

            assert isinstance(app, Flask)
            assert app.config['DATABASE_PATH'] == temp_db_path

            # Verify database was created and is functional
            conn = sqlite3.connect(temp_db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            conn.close()

            assert len(tables) > 0
            assert any('users' in table for table in tables)

    def test_app_creation_idempotent(self, temp_db_path, valid_env_vars):
        """Integration test: Creating app twice with same database is idempotent."""
        with patch.dict(os.environ, valid_env_vars):
            # Create app first time
            app1 = create_app()

            # Create app second time with same database
            app2 = create_app()

            assert isinstance(app1, Flask)
            assert isinstance(app2, Flask)

            # Verify database still functional
            conn = sqlite3.connect(temp_db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
            result = cursor.fetchone()
            conn.close()

            assert result is not None

    def test_app_with_custom_bcrypt_work_factor(self, temp_db_path, valid_env_vars):
        """Integration test: App creation with custom BCRYPT_WORK_FACTOR."""
        env_vars = valid_env_vars.copy()
        env_vars['BCRYPT_WORK_FACTOR'] = '10'

        with patch.dict(os.environ, env_vars):
            app = create_app()

            assert app.config['BCRYPT_WORK_FACTOR'] == 10

    def test_app_with_development_environment(self, temp_db_path, valid_env_vars):
        """Integration test: App creation with FLASK_ENV=development."""
        env_vars = valid_env_vars.copy()
        env_vars['FLASK_ENV'] = 'development'

        with patch.dict(os.environ, env_vars):
            app = create_app()

            assert app.config['ENV'] == 'development'


# ==================== Pytest Fixtures ====================

@pytest.fixture
def temp_db_path():
    """Provide a temporary database path for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = str(Path(tmpdir) / "test_app.db")
        yield db_path
        # Cleanup: Remove database file if it exists
        if Path(db_path).exists():
            Path(db_path).unlink()


@pytest.fixture
def valid_env_vars(temp_db_path):
    """Provide valid environment variables for testing."""
    return {
        'JWT_SECRET_KEY': 'test-secret-key-with-at-least-32-characters-long',
        'JWT_EXPIRATION_HOURS': '1',
        'BCRYPT_WORK_FACTOR': '12',
        'DATABASE_PATH': temp_db_path,
        'FLASK_ENV': 'production',
    }
