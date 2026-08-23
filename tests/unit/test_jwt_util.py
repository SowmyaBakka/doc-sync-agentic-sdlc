"""
Unit tests for JWT token generation and validation utilities.

Tests cover:
- Token generation with all required claims
- Token validation and decoding
- Expired token handling
- Invalid signature detection
- Malformed token handling
- Environment variable requirements
"""

import os
import time
import pytest
import jwt
from unittest.mock import patch

from src.utils.jwt_util import generate_token, validate_token, TOKEN_EXPIRATION_SECONDS


class TestGenerateToken:
    """Tests for JWT token generation."""

    def setup_method(self):
        """Set up test environment with JWT_SECRET_KEY."""
        os.environ['JWT_SECRET_KEY'] = 'test-secret-key-with-at-least-32-characters-long'

    def teardown_method(self):
        """Clean up environment variables."""
        if 'JWT_SECRET_KEY' in os.environ:
            del os.environ['JWT_SECRET_KEY']

    def test_generate_token_returns_valid_jwt_format(self):
        """Test that generated token has valid JWT format (3 base64url parts)."""
        token = generate_token(user_id=123, username='johndoe', email='john@example.com')

        # JWT should have 3 parts separated by dots
        parts = token.split('.')
        assert len(parts) == 3, f"JWT should have 3 parts, got {len(parts)}"

        # Each part should be non-empty
        assert all(len(part) > 0 for part in parts), "JWT parts should be non-empty"

    def test_generate_token_contains_all_required_claims(self):
        """Test that token payload contains all 7 required claims."""
        user_id = 123
        username = 'johndoe'
        email = 'john@example.com'

        token = generate_token(user_id=user_id, username=username, email=email)

        # Decode token without verification to inspect payload
        payload = jwt.decode(token, options={"verify_signature": False})

        # Check application-specific fields (FR-13)
        assert payload['user_id'] == user_id
        assert payload['username'] == username
        assert payload['email'] == email
        assert 'issued_at' in payload
        assert 'expires_at' in payload

        # Check RFC 7519 standard claims (MAJOR-3 resolution)
        assert 'iat' in payload
        assert 'exp' in payload

    def test_generate_token_expiration_exactly_one_hour(self):
        """Test that token expiration is exactly 3600 seconds (1 hour) from issuance."""
        token = generate_token(user_id=123, username='johndoe', email='john@example.com')

        payload = jwt.decode(token, options={"verify_signature": False})

        issued_at = payload['issued_at']
        expires_at = payload['expires_at']

        # Verify expiration is exactly 1 hour (3600 seconds) after issuance
        assert expires_at - issued_at == TOKEN_EXPIRATION_SECONDS
        assert expires_at - issued_at == 3600

    def test_generate_token_signature_valid(self):
        """Test that token signature is valid and can be verified."""
        secret_key = os.environ['JWT_SECRET_KEY']
        token = generate_token(user_id=123, username='johndoe', email='john@example.com')

        # This should not raise an exception if signature is valid
        payload = jwt.decode(token, secret_key, algorithms=['HS256'])
        assert payload is not None

    def test_generate_token_signature_invalid_with_wrong_key(self):
        """Test that token cannot be decoded with wrong secret key."""
        token = generate_token(user_id=123, username='johndoe', email='john@example.com')

        # Try to decode with different secret key
        wrong_key = 'wrong-secret-key-that-is-at-least-32-characters-long'

        with pytest.raises(jwt.InvalidTokenError):
            jwt.decode(token, wrong_key, algorithms=['HS256'])

    def test_generate_token_issued_at_equals_iat(self):
        """Test that issued_at and iat claims have the same value."""
        token = generate_token(user_id=123, username='johndoe', email='john@example.com')

        payload = jwt.decode(token, options={"verify_signature": False})

        assert payload['issued_at'] == payload['iat']

    def test_generate_token_expires_at_equals_exp(self):
        """Test that expires_at and exp claims have the same value."""
        token = generate_token(user_id=123, username='johndoe', email='john@example.com')

        payload = jwt.decode(token, options={"verify_signature": False})

        assert payload['expires_at'] == payload['exp']

    def test_generate_token_embeds_user_data_correctly(self):
        """Test that user_id, username, and email are correctly embedded."""
        user_id = 456
        username = 'testuser'
        email = 'test@example.com'

        token = generate_token(user_id=user_id, username=username, email=email)

        payload = jwt.decode(token, options={"verify_signature": False})

        assert payload['user_id'] == user_id
        assert payload['username'] == username
        assert payload['email'] == email

    def test_generate_token_raises_error_without_secret_key(self):
        """Test that generate_token raises ValueError if JWT_SECRET_KEY not set."""
        del os.environ['JWT_SECRET_KEY']

        with pytest.raises(ValueError, match="JWT_SECRET_KEY environment variable is not set"):
            generate_token(user_id=123, username='johndoe', email='john@example.com')

    def test_generate_token_tampering_detected(self):
        """Test that token tampering is detected during verification."""
        secret_key = os.environ['JWT_SECRET_KEY']
        token = generate_token(user_id=123, username='johndoe', email='john@example.com')

        # Tamper with the payload by modifying the middle part
        parts = token.split('.')
        # Decode the payload, modify it, re-encode
        import base64
        import json

        # Decode payload (middle part)
        # Add padding if needed
        payload_encoded = parts[1]
        padding = 4 - len(payload_encoded) % 4
        if padding != 4:
            payload_encoded += '=' * padding

        payload_bytes = base64.urlsafe_b64decode(payload_encoded)
        payload_dict = json.loads(payload_bytes)

        # Modify user_id
        payload_dict['user_id'] = 999

        # Re-encode
        modified_payload = base64.urlsafe_b64encode(
            json.dumps(payload_dict).encode()
        ).decode().rstrip('=')

        # Reconstruct token with modified payload
        tampered_token = f"{parts[0]}.{modified_payload}.{parts[2]}"

        # Verification should fail
        with pytest.raises(jwt.InvalidTokenError):
            jwt.decode(tampered_token, secret_key, algorithms=['HS256'])


class TestValidateToken:
    """Tests for JWT token validation."""

    def setup_method(self):
        """Set up test environment with JWT_SECRET_KEY."""
        os.environ['JWT_SECRET_KEY'] = 'test-secret-key-with-at-least-32-characters-long'

    def teardown_method(self):
        """Clean up environment variables."""
        if 'JWT_SECRET_KEY' in os.environ:
            del os.environ['JWT_SECRET_KEY']

    def test_validate_token_returns_payload_for_valid_token(self):
        """Test that validate_token returns decoded payload for valid token."""
        user_id = 123
        username = 'johndoe'
        email = 'john@example.com'

        token = generate_token(user_id=user_id, username=username, email=email)

        payload = validate_token(token)

        assert payload['user_id'] == user_id
        assert payload['username'] == username
        assert payload['email'] == email
        assert 'issued_at' in payload
        assert 'expires_at' in payload
        assert 'iat' in payload
        assert 'exp' in payload

    def test_validate_token_raises_error_for_expired_token(self):
        """Test that validate_token raises ExpiredSignatureError for expired token."""
        secret_key = os.environ['JWT_SECRET_KEY']

        # Create an expired token by setting exp to past time
        past_time = int(time.time()) - 3600  # 1 hour ago
        expired_payload = {
            'user_id': 123,
            'username': 'johndoe',
            'email': 'john@example.com',
            'issued_at': past_time - 3600,
            'expires_at': past_time,
            'iat': past_time - 3600,
            'exp': past_time
        }

        expired_token = jwt.encode(expired_payload, secret_key, algorithm='HS256')

        with pytest.raises(jwt.ExpiredSignatureError, match="Token has expired"):
            validate_token(expired_token)

    def test_validate_token_raises_error_for_invalid_signature(self):
        """Test that validate_token raises InvalidTokenError for invalid signature."""
        # Generate token with one secret key
        original_key = os.environ['JWT_SECRET_KEY']
        token = generate_token(user_id=123, username='johndoe', email='john@example.com')

        # Change the secret key
        os.environ['JWT_SECRET_KEY'] = 'different-secret-key-with-at-least-32-characters'

        with pytest.raises(jwt.InvalidTokenError, match="Token signature is invalid"):
            validate_token(token)

        # Restore original key for cleanup
        os.environ['JWT_SECRET_KEY'] = original_key

    def test_validate_token_raises_error_for_malformed_token(self):
        """Test that validate_token raises InvalidTokenError for malformed token."""
        malformed_token = "this.is.not.a.valid.jwt.token"

        with pytest.raises(jwt.InvalidTokenError, match="Token is malformed or invalid"):
            validate_token(malformed_token)

    def test_validate_token_raises_error_for_incomplete_token(self):
        """Test that validate_token raises error for incomplete token (missing parts)."""
        incomplete_token = "header.payload"  # Missing signature

        with pytest.raises(jwt.InvalidTokenError):
            validate_token(incomplete_token)

    def test_validate_token_raises_error_without_secret_key(self):
        """Test that validate_token raises ValueError if JWT_SECRET_KEY not set."""
        token = generate_token(user_id=123, username='johndoe', email='john@example.com')

        del os.environ['JWT_SECRET_KEY']

        with pytest.raises(ValueError, match="JWT_SECRET_KEY environment variable is not set"):
            validate_token(token)

    def test_validate_token_raises_error_for_none_algorithm(self):
        """Test that validate_token rejects tokens with 'none' algorithm."""
        secret_key = os.environ['JWT_SECRET_KEY']

        # Try to create token with 'none' algorithm (security vulnerability)
        payload = {
            'user_id': 123,
            'username': 'johndoe',
            'email': 'john@example.com',
            'iat': int(time.time()),
            'exp': int(time.time()) + 3600
        }

        # PyJWT 2.x doesn't allow 'none' algorithm by default, but test rejection
        none_token = jwt.encode(payload, '', algorithm='none')

        with pytest.raises(jwt.InvalidTokenError):
            validate_token(none_token)

    def test_validate_token_with_future_issued_at(self):
        """Test that token with future issued_at is rejected (iat is validated by PyJWT)."""
        secret_key = os.environ['JWT_SECRET_KEY']

        # Create token with future issued_at (edge case)
        future_time = int(time.time()) + 3600
        payload = {
            'user_id': 123,
            'username': 'johndoe',
            'email': 'john@example.com',
            'issued_at': future_time,
            'expires_at': future_time + 3600,
            'iat': future_time,
            'exp': future_time + 3600
        }

        future_token = jwt.encode(payload, secret_key, algorithm='HS256')

        # PyJWT validates 'iat' claim and rejects future tokens
        with pytest.raises(jwt.InvalidTokenError):
            validate_token(future_token)


class TestTokenExpiration:
    """Tests specifically for token expiration behavior."""

    def setup_method(self):
        """Set up test environment with JWT_SECRET_KEY."""
        os.environ['JWT_SECRET_KEY'] = 'test-secret-key-with-at-least-32-characters-long'

    def teardown_method(self):
        """Clean up environment variables."""
        if 'JWT_SECRET_KEY' in os.environ:
            del os.environ['JWT_SECRET_KEY']

    def test_token_expiration_timing_is_correct(self):
        """Test that token expiration timing matches FR-14 (exactly 1 hour)."""
        # Generate token and capture time
        before_time = int(time.time())
        token = generate_token(user_id=123, username='johndoe', email='john@example.com')
        after_time = int(time.time())

        payload = validate_token(token)

        # issued_at should be between before and after
        assert before_time <= payload['issued_at'] <= after_time

        # expires_at should be issued_at + 3600
        assert payload['expires_at'] == payload['issued_at'] + 3600

        # exp should match expires_at
        assert payload['exp'] == payload['expires_at']

    def test_token_becomes_invalid_after_expiration(self):
        """Test that token is rejected after expiration time passes."""
        secret_key = os.environ['JWT_SECRET_KEY']

        # Create a token that expires in 1 second
        current_time = int(time.time())
        short_lived_payload = {
            'user_id': 123,
            'username': 'johndoe',
            'email': 'john@example.com',
            'issued_at': current_time,
            'expires_at': current_time + 1,
            'iat': current_time,
            'exp': current_time + 1
        }

        short_token = jwt.encode(short_lived_payload, secret_key, algorithm='HS256')

        # Token should be valid immediately
        payload = validate_token(short_token)
        assert payload['user_id'] == 123

        # Wait for token to expire
        time.sleep(2)

        # Token should now be expired
        with pytest.raises(jwt.ExpiredSignatureError):
            validate_token(short_token)


class TestSecurityProperties:
    """Tests for security properties of JWT implementation."""

    def setup_method(self):
        """Set up test environment with JWT_SECRET_KEY."""
        os.environ['JWT_SECRET_KEY'] = 'test-secret-key-with-at-least-32-characters-long'

    def teardown_method(self):
        """Clean up environment variables."""
        if 'JWT_SECRET_KEY' in os.environ:
            del os.environ['JWT_SECRET_KEY']

    def test_tokens_for_same_user_are_different(self):
        """Test that generating multiple tokens for same user produces different tokens due to timestamp."""
        token1 = generate_token(user_id=123, username='johndoe', email='john@example.com')
        time.sleep(1)  # Wait to ensure different timestamp
        token2 = generate_token(user_id=123, username='johndoe', email='john@example.com')

        # Tokens should be different due to different issued_at timestamps
        assert token1 != token2

    def test_hs256_algorithm_is_used(self):
        """Test that HS256 algorithm is used for token signing."""
        token = generate_token(user_id=123, username='johndoe', email='john@example.com')

        # Decode header without verification
        import base64
        import json

        header_encoded = token.split('.')[0]
        padding = 4 - len(header_encoded) % 4
        if padding != 4:
            header_encoded += '=' * padding

        header_bytes = base64.urlsafe_b64decode(header_encoded)
        header = json.loads(header_bytes)

        assert header['alg'] == 'HS256'
        assert header['typ'] == 'JWT'
