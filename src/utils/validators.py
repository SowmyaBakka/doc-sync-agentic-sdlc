"""
Input validation utilities for user registration and login.

This module provides validation functions for username, email, and password
inputs per requirements FR-2, FR-3, FR-4 and architecture Section 6.3.

Design decisions from architecture v1.1:
- Username: ASCII-only alphanumeric + underscore, 3-20 chars (BLOCKER-3 resolution)
- Email: Standard email validation using email-validator library
- Password: 8+ chars with at least one letter and one number
- Empty strings treated as MISSING_FIELD (MAJOR-5 resolution)
"""

import re
from typing import Tuple, Optional
from email_validator import validate_email as _validate_email_lib, EmailNotValidError


def validate_username(username: str) -> Tuple[bool, Optional[str]]:
    """
    Validate username format per FR-2 and architecture Section 6.3.

    Requirements:
    - ASCII alphanumeric characters and underscores only (BLOCKER-3: prevents unicode/homoglyph attacks)
    - Length: 3-20 characters
    - Empty strings treated as MISSING_FIELD

    Args:
        username: The username string to validate

    Returns:
        Tuple of (is_valid, error_message)
        - (True, None) if valid
        - (False, "MISSING_FIELD") if empty string
        - (False, error_message) if invalid format

    Examples:
        >>> validate_username("johndoe")
        (True, None)
        >>> validate_username("user_123")
        (True, None)
        >>> validate_username("ab")
        (False, "Username must be 3-20 alphanumeric characters or underscores")
        >>> validate_username("")
        (False, "MISSING_FIELD")
    """
    # Empty string handling per MAJOR-5 resolution
    if username == "":
        return False, "MISSING_FIELD"

    # Regex validation: ASCII alphanumeric + underscore, 3-20 characters
    # BLOCKER-3 resolution: ASCII-only prevents unicode normalization ambiguities
    username_pattern = r'^[a-zA-Z0-9_]{3,20}$'

    if not re.match(username_pattern, username):
        return False, "Username must be 3-20 alphanumeric characters or underscores"

    return True, None


def validate_email(email: str) -> Tuple[bool, Optional[str]]:
    """
    Validate email format per FR-3 using email-validator library.

    Requirements:
    - Standard email format validation
    - Empty strings treated as MISSING_FIELD

    Args:
        email: The email string to validate

    Returns:
        Tuple of (is_valid, error_message)
        - (True, None) if valid
        - (False, "MISSING_FIELD") if empty string
        - (False, "Invalid email format") if malformed

    Examples:
        >>> validate_email("user@example.com")
        (True, None)
        >>> validate_email("john.doe+test@domain.co.uk")
        (True, None)
        >>> validate_email("notanemail")
        (False, "Invalid email format")
        >>> validate_email("")
        (False, "MISSING_FIELD")
    """
    # Empty string handling per MAJOR-5 resolution
    if email == "":
        return False, "MISSING_FIELD"

    try:
        # Use email-validator library for standard email validation per FR-3
        _validate_email_lib(email, check_deliverability=False)
        return True, None
    except EmailNotValidError:
        return False, "Invalid email format"


def validate_password(password: str) -> Tuple[bool, Optional[str]]:
    """
    Validate password complexity per FR-4.

    Requirements:
    - Minimum 8 characters
    - At least one letter [a-zA-Z]
    - At least one digit [0-9]
    - Empty strings treated as MISSING_FIELD

    Args:
        password: The password string to validate

    Returns:
        Tuple of (is_valid, error_message)
        - (True, None) if valid
        - (False, "MISSING_FIELD") if empty string
        - (False, error_message) if invalid complexity

    Examples:
        >>> validate_password("Password1")
        (True, None)
        >>> validate_password("SecurePass123")
        (True, None)
        >>> validate_password("short1")
        (False, "Password must be at least 8 characters with one letter and one number")
        >>> validate_password("")
        (False, "MISSING_FIELD")
    """
    # Empty string handling per MAJOR-5 resolution
    if password == "":
        return False, "MISSING_FIELD"

    # Check minimum length
    if len(password) < 8:
        return False, "Password must be at least 8 characters with one letter and one number"

    # Check for at least one letter
    if not re.search(r'[a-zA-Z]', password):
        return False, "Password must be at least 8 characters with one letter and one number"

    # Check for at least one digit
    if not re.search(r'[0-9]', password):
        return False, "Password must be at least 8 characters with one letter and one number"

    return True, None
