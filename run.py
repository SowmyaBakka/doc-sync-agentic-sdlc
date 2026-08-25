"""
Development server entry point for User Registration and Login API.

This script starts the Flask development server for local development and testing.
For production deployment, use Gunicorn with gunicorn.conf.py instead.

Usage:
    python run.py

Environment Variables:
    JWT_SECRET_KEY: Required, min 32 characters
    DATABASE_PATH: Optional (default: ./app.db)
    FLASK_ENV: Optional (default: production)

Architecture Reference: Section 8.1 (Development Environment)
"""

from src.app import create_app

if __name__ == '__main__':
    # Create Flask app using application factory
    app = create_app()

    # Run development server
    # WARNING: Do not use this in production! Use Gunicorn instead.
    app.run(
        host='0.0.0.0',      # Accept connections from any IP (for Docker/VM testing)
        port=5000,           # Standard Flask development port
        debug=True           # Enable debug mode with auto-reload
    )
