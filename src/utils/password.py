"""
Password hashing and verification utilities.

This module provides secure password hashing using bcrypt with configurable
work factor. Plaintext passwords are never logged or stored.

Security Requirements:
- FR-8: Hash passwords using bcrypt before storage
- FR-9: Never store passwords in plain text
- NFR-2: Use bcrypt algorithm for password security
"""

import os
import bcrypt
from typing import Union


def _get_work_factor() -> int:
    """
    Get bcrypt work factor from environment variable.

    Returns:
        int: Work factor between 10-14, defaults to 12

    Note:
        Work factor determines the computational cost of hashing.
        Higher values are more secure but slower.
        - 10: Fast, lower security
        - 12: Balanced (default)
        - 14: Slow, higher security
    """
    # Read from environment variable BCRYPT_WORK_FACTOR
    work_factor_str = os.environ.get('BCRYPT_WORK_FACTOR', '12')

    try:
        work_factor = int(work_factor_str)
    except ValueError:
        # Invalid format, use default
        work_factor = 12

    # Validate range (10-14)
    if work_factor < 10 or work_factor > 14:
        work_factor = 12

    return work_factor


def hash_password(plaintext: str) -> str:
    """
    Hash a password using bcrypt.

    Args:
        plaintext: The plaintext password to hash

    Returns:
        str: The bcrypt hash (60 characters)

    Raises:
        ValueError: If plaintext is empty

    Example:
        >>> hashed = hash_password("SecurePass123")
        >>> len(hashed)
        60
        >>> hashed.startswith('$2b$')
        True

    Security Notes:
        - Uses bcrypt with work factor from BCRYPT_WORK_FACTOR env var (default: 12)
        - Each hash includes a unique random salt
        - Same password will produce different hashes (salt randomness)
        - Plaintext is never logged or stored
    """
    if not plaintext:
        raise ValueError("Password cannot be empty")

    # Get work factor from configuration
    work_factor = _get_work_factor()

    # Convert plaintext to bytes
    plaintext_bytes = plaintext.encode('utf-8')

    # Generate salt with configured work factor
    salt = bcrypt.gensalt(rounds=work_factor)

    # Hash the password
    hashed = bcrypt.hashpw(plaintext_bytes, salt)

    # Return as string (bcrypt returns bytes)
    return hashed.decode('utf-8')


def verify_password(plaintext: str, hash: str) -> bool:
    """
    Verify a password against a bcrypt hash.

    Args:
        plaintext: The plaintext password to verify
        hash: The bcrypt hash to compare against

    Returns:
        bool: True if password matches, False otherwise

    Example:
        >>> hashed = hash_password("SecurePass123")
        >>> verify_password("SecurePass123", hashed)
        True
        >>> verify_password("WrongPassword", hashed)
        False

    Security Notes:
        - Uses constant-time comparison via bcrypt.checkpw()
        - Prevents timing attacks
        - Returns False (doesn't raise exception) for corrupted hashes
        - Plaintext is never logged or stored
    """
    if not plaintext or not hash:
        return False

    try:
        # Convert both to bytes
        plaintext_bytes = plaintext.encode('utf-8')
        hash_bytes = hash.encode('utf-8')

        # Verify using bcrypt's constant-time comparison
        return bcrypt.checkpw(plaintext_bytes, hash_bytes)

    except:  # noqa: E722
        # Corrupted hash or invalid input - return False instead of raising
        # This prevents information leakage about hash validity
        # Note: bcrypt can raise various exceptions for corrupted hashes
        # including PanicException from the Rust implementation
        # We use bare except to catch all exceptions including system exceptions
        return False
