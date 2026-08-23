"""
Database initialization and schema management.

This module provides functions for creating and initializing the SQLite database
schema for the User Registration and Login API. It ensures the database is ready
for use before the application accepts requests.

Environment Variables:
    DATABASE_PATH: Path to the SQLite database file (default: ./app.db)
"""

import sqlite3
import logging
from pathlib import Path
from contextlib import contextmanager
from typing import Generator

logger = logging.getLogger(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL COLLATE NOCASE,
    email TEXT UNIQUE NOT NULL COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email COLLATE NOCASE);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username COLLATE NOCASE);
"""


@contextmanager
def get_connection(db_path: str) -> Generator[sqlite3.Connection, None, None]:
    """
    Context manager for safe database connection handling.

    Ensures connections are properly closed and enables WAL mode for concurrency.

    Args:
        db_path: Path to the SQLite database file

    Yields:
        sqlite3.Connection: Database connection with row factory enabled

    Raises:
        sqlite3.Error: If database connection fails
    """
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        # Enable WAL mode for better concurrency (per architecture Section 8.2)
        conn.execute("PRAGMA journal_mode=WAL")
        yield conn
    finally:
        if conn:
            conn.close()


def initialize_database(db_path: str = "./app.db") -> None:
    """
    Initialize the database schema if it doesn't exist.

    This function is idempotent - safe to call multiple times. It:
    1. Validates that the database path is writable
    2. Creates the users table with UNIQUE constraints if it doesn't exist
    3. Creates indexes on username and email columns
    4. Enables WAL mode for concurrency

    Args:
        db_path: Path to the SQLite database file

    Raises:
        OSError: If the database path is not writable
        sqlite3.Error: If schema creation fails

    Example:
        >>> initialize_database("./app.db")
        Database initialized successfully at ./app.db
    """
    # Validate that the parent directory exists and is writable
    db_file = Path(db_path)
    parent_dir = db_file.parent

    if not parent_dir.exists():
        raise OSError(f"Database directory does not exist: {parent_dir}")

    if not parent_dir.is_dir():
        raise OSError(f"Database path parent is not a directory: {parent_dir}")

    # Check if we can write to the directory
    if not parent_dir.stat().st_mode & 0o200:  # Check write permission
        raise OSError(f"Database directory is not writable: {parent_dir}")

    try:
        with get_connection(db_path) as conn:
            # Check if users table exists
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
            )
            table_exists = cursor.fetchone() is not None

            if not table_exists:
                logger.info(f"Creating database schema at {db_path}")
                # Execute schema creation in a single transaction
                cursor.executescript(SCHEMA_SQL)
                conn.commit()
                logger.info(f"Database initialized successfully at {db_path}")
            else:
                logger.info(f"Database schema already exists at {db_path}")

    except sqlite3.Error as e:
        error_msg = f"Failed to initialize database at {db_path}: {str(e)}"
        logger.error(error_msg)
        raise sqlite3.Error(error_msg) from e


def table_exists(db_path: str, table_name: str) -> bool:
    """
    Check if a table exists in the database.

    Args:
        db_path: Path to the SQLite database file
        table_name: Name of the table to check

    Returns:
        bool: True if table exists, False otherwise

    Raises:
        sqlite3.Error: If database query fails
    """
    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                (table_name,)
            )
            return cursor.fetchone() is not None
    except sqlite3.Error as e:
        logger.error(f"Error checking if table {table_name} exists: {str(e)}")
        raise
