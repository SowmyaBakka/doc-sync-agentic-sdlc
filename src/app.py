"""
Flask application factory for User Registration and Login API.

This module implements the application factory pattern per architecture
Section 3.2.1 (API Layer) and Section 3.2.5 (Database Initialization).
It provides a create_app() function that:
1. Loads and validates configuration
2. Initializes Flask app
3. Initializes database schema
4. Registers blueprints (for routes)
5. Returns configured Flask application

The factory ensures fail-fast behavior: if configuration is invalid or
database initialization fails, the application will not start.

Environment Variables:
    JWT_SECRET_KEY: Required, min 32 characters
    JWT_EXPIRATION_HOURS: Optional (default 1)
    BCRYPT_WORK_FACTOR: Optional (default 12)
    DATABASE_PATH: Optional (default "./app.db")
    FLASK_ENV: Optional (default "production")
"""

import logging
from flask import Flask
from src.config.config import Config, validate_config, ConfigError
from src.database import initialize_database
from src.api.error_handlers import register_error_handlers

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_app(config: Config = None) -> Flask:
    """
    Create and configure the Flask application.

    This function implements the application factory pattern with the
    following startup sequence:
    1. Load and validate configuration from environment variables
    2. Initialize Flask app with configuration
    3. Initialize database schema (idempotent)
    4. Register blueprints for API routes
    5. Return configured Flask app

    The function fails fast with clear error messages if:
    - Configuration validation fails (missing/invalid env vars)
    - Database initialization fails (path unwritable, schema errors)

    Args:
        config: Optional Config instance. If None, creates new Config from env vars.

    Returns:
        Flask: Configured Flask application ready to accept requests

    Raises:
        ConfigError: If configuration validation fails
        sqlite3.Error: If database initialization fails
        OSError: If database path is not writable

    Example:
        >>> app = create_app()
        >>> app.run(host='0.0.0.0', port=5000)
    """
    logger.info("Starting application initialization...")

    # Step 1: Load and validate configuration
    try:
        if config is None:
            logger.info("Loading configuration from environment variables")
            config = Config()

        logger.info("Validating configuration")
        validate_config(config)
        logger.info("Configuration loaded and validated successfully")
    except ConfigError as e:
        logger.error(f"Configuration validation failed: {e}")
        raise

    # Step 2: Initialize Flask app
    logger.info("Initializing Flask application")
    app = Flask(__name__)

    # Set Flask configuration from Config object
    app.config['JWT_SECRET_KEY'] = config.JWT_SECRET_KEY
    app.config['JWT_EXPIRATION_HOURS'] = config.JWT_EXPIRATION_HOURS
    app.config['BCRYPT_WORK_FACTOR'] = config.BCRYPT_WORK_FACTOR
    app.config['DATABASE_PATH'] = config.DATABASE_PATH
    app.config['ENV'] = config.FLASK_ENV

    # Disable Flask default JSON sorting to maintain insertion order
    app.config['JSON_SORT_KEYS'] = False

    logger.info(f"Flask app initialized (ENV={config.FLASK_ENV})")

    # Step 3: Initialize database
    try:
        logger.info(f"Initializing database at {config.DATABASE_PATH}")
        initialize_database(config.DATABASE_PATH)
        logger.info("Database initialization completed successfully")
    except (OSError, Exception) as e:
        logger.error(f"Database initialization failed: {e}")
        raise

    # Step 4: Register error handlers
    logger.info("Registering error handlers")
    register_error_handlers(app)

    # Step 5: Register blueprints (routes added in later tasks)
    # Note: Blueprints will be registered here when implemented in TASK-14 and TASK-15
    # Example: app.register_blueprint(api_blueprint, url_prefix='/api')
    logger.info("Blueprint registration ready (no blueprints yet)")

    logger.info("Application initialization complete")
    return app
