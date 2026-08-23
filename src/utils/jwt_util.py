"""
JWT Token Generation and Validation Utilities

This module provides functions for generating and validating JWT tokens
using the HS256 algorithm. Tokens include both application-specific claims
(user_id, username, email, issued_at, expires_at) and RFC 7519 standard
claims (iat, exp) for standards compliance.

Environment Variables:
    JWT_SECRET_KEY: Secret key for token signing (min 32 characters required)
"""

import os
import time
from typing import Dict, Any, Optional
import jwt
from jwt.exceptions import InvalidTokenError, ExpiredSignatureError, DecodeError, InvalidSignatureError


# Token expiration time in seconds (1 hour as per FR-14)
TOKEN_EXPIRATION_SECONDS = 3600


def generate_token(user_id: int, username: str, email: str) -> str:
    """
    Generate a JWT token with required claims.

    The token includes:
    - Application-specific fields: user_id, username, email, issued_at, expires_at
    - RFC 7519 standard claims: iat, exp

    Args:
        user_id: User's database ID
        username: User's username
        email: User's email address

    Returns:
        str: Signed JWT token string

    Raises:
        ValueError: If JWT_SECRET_KEY environment variable is not set

    Satisfies: FR-12, FR-13, FR-14, NFR-3
    """
    # Read JWT_SECRET_KEY from environment variable
    # Note: Validation of minimum 32 characters should be done at startup in config module
    secret_key = os.environ.get('JWT_SECRET_KEY')
    if not secret_key:
        raise ValueError("JWT_SECRET_KEY environment variable is not set")

    # Calculate timestamps
    current_time = int(time.time())
    expiration_time = current_time + TOKEN_EXPIRATION_SECONDS

    # Build payload with both application-specific and standard JWT claims
    payload = {
        # Application-specific fields (per FR-13)
        'user_id': user_id,
        'username': username,
        'email': email,
        'issued_at': current_time,
        'expires_at': expiration_time,

        # RFC 7519 standard claims (per NFR-3 and MAJOR-3 from design review)
        'iat': current_time,
        'exp': expiration_time
    }

    # Generate token with HS256 algorithm
    token = jwt.encode(payload, secret_key, algorithm='HS256')

    return token


def validate_token(token: str) -> Dict[str, Any]:
    """
    Validate and decode a JWT token.

    Args:
        token: JWT token string to validate

    Returns:
        dict: Decoded token payload containing all claims

    Raises:
        ValueError: If JWT_SECRET_KEY environment variable is not set
        jwt.ExpiredSignatureError: If token has expired
        jwt.InvalidTokenError: If token signature is invalid or token is malformed

    Satisfies: FR-12, FR-13, NFR-3
    """
    # Read JWT_SECRET_KEY from environment variable
    secret_key = os.environ.get('JWT_SECRET_KEY')
    if not secret_key:
        raise ValueError("JWT_SECRET_KEY environment variable is not set")

    try:
        # Decode and verify token
        # PyJWT automatically validates signature and expiration (exp claim)
        payload = jwt.decode(token, secret_key, algorithms=['HS256'])
        return payload
    except ExpiredSignatureError:
        # Token has expired - re-raise with clear message
        raise jwt.ExpiredSignatureError("Token has expired")
    except InvalidSignatureError:
        # Invalid signature - must catch before InvalidTokenError (parent class)
        raise jwt.InvalidTokenError("Token signature is invalid")
    except DecodeError:
        # Malformed token - re-raise with clear message
        raise jwt.InvalidTokenError("Token is malformed or invalid")
    except InvalidTokenError:
        # Other validation failures (e.g., immature signature, invalid algorithm)
        raise jwt.InvalidTokenError("Token signature is invalid")
