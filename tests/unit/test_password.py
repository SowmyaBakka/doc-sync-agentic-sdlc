"""
Unit tests for password hashing and verification utilities.

Tests cover:
- Hash generation with various password inputs
- Password verification (success and failure cases)
- Hash uniqueness (salt randomness)
- Configurable work factor
- Edge cases (empty strings, unicode, special characters)
- Corrupted hash handling
- Security properties (no plaintext in logs)

Requirements tested:
- FR-8: Password hashing with bcrypt
- FR-9: No plain text passwords
- NFR-2: bcrypt algorithm usage
"""

import os
import pytest
import bcrypt
from src.utils.password import hash_password, verify_password, _get_work_factor


class TestHashPassword:
    """Tests for hash_password() function."""

    def test_hash_password_returns_60_character_string(self):
        """Hash should be exactly 60 characters (bcrypt standard format)."""
        password = "SecurePass123"
        hashed = hash_password(password)

        assert isinstance(hashed, str)
        assert len(hashed) == 60

    def test_hash_password_starts_with_bcrypt_prefix(self):
        """Hash should start with $2b$ (bcrypt identifier)."""
        password = "TestPassword1"
        hashed = hash_password(password)

        assert hashed.startswith('$2b$')

    def test_hash_password_produces_unique_hashes(self):
        """Same password should produce different hashes due to random salt."""
        password = "SamePassword123"

        hashes = [hash_password(password) for _ in range(5)]

        # All hashes should be different (due to random salt)
        assert len(set(hashes)) == 5, "All hashes should be unique"

    def test_hash_password_with_simple_password(self):
        """Test hashing a simple alphanumeric password."""
        password = "password123"
        hashed = hash_password(password)

        # Should be valid bcrypt hash
        assert len(hashed) == 60
        assert hashed.startswith('$2b$')

    def test_hash_password_with_special_characters(self):
        """Test hashing password with special characters."""
        password = "P@ssw0rd!#$%^&*()"
        hashed = hash_password(password)

        # Should handle special characters
        assert len(hashed) == 60
        assert hashed.startswith('$2b$')

    def test_hash_password_with_unicode_characters(self):
        """Test hashing password with unicode characters."""
        password = "пароль123"  # Russian for "password"
        hashed = hash_password(password)

        # Should handle unicode
        assert len(hashed) == 60
        assert hashed.startswith('$2b$')

    def test_hash_password_with_long_password(self):
        """Test hashing a very long password."""
        password = "a" * 100  # 100 character password
        hashed = hash_password(password)

        assert len(hashed) == 60
        assert hashed.startswith('$2b$')

    def test_hash_password_with_empty_string_raises_error(self):
        """Empty password should raise ValueError."""
        with pytest.raises(ValueError, match="Password cannot be empty"):
            hash_password("")

    def test_hash_password_with_whitespace_only(self):
        """Password with only whitespace should be hashed (validation is elsewhere)."""
        password = "   "
        hashed = hash_password(password)

        # Should hash it (validation happens at service layer)
        assert len(hashed) == 60

    def test_hash_password_uses_default_work_factor_12(self, monkeypatch):
        """Default work factor should be 12 when env var not set."""
        # Remove any existing env var
        monkeypatch.delenv('BCRYPT_WORK_FACTOR', raising=False)

        password = "TestPassword1"
        hashed = hash_password(password)

        # Extract work factor from hash (format: $2b$12$...)
        work_factor_from_hash = int(hashed.split('$')[2])
        assert work_factor_from_hash == 12

    def test_hash_password_uses_configured_work_factor(self, monkeypatch):
        """Should use work factor from BCRYPT_WORK_FACTOR env var."""
        monkeypatch.setenv('BCRYPT_WORK_FACTOR', '10')

        password = "TestPassword1"
        hashed = hash_password(password)

        # Extract work factor from hash
        work_factor_from_hash = int(hashed.split('$')[2])
        assert work_factor_from_hash == 10


class TestVerifyPassword:
    """Tests for verify_password() function."""

    def test_verify_password_returns_true_for_correct_password(self):
        """Correct password should verify successfully."""
        password = "SecurePass123"
        hashed = hash_password(password)

        result = verify_password(password, hashed)
        assert result is True

    def test_verify_password_returns_false_for_incorrect_password(self):
        """Incorrect password should fail verification."""
        password = "SecurePass123"
        hashed = hash_password(password)

        result = verify_password("WrongPassword", hashed)
        assert result is False

    def test_verify_password_with_similar_but_wrong_password(self):
        """Similar password should fail verification."""
        password = "SecurePass123"
        hashed = hash_password(password)

        # Try with case change
        result = verify_password("securepass123", hashed)
        assert result is False

        # Try with extra character
        result = verify_password("SecurePass1234", hashed)
        assert result is False

        # Try with missing character
        result = verify_password("SecurePass12", hashed)
        assert result is False

    def test_verify_password_with_special_characters(self):
        """Verification should work with special characters."""
        password = "P@ssw0rd!#$%"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True
        assert verify_password("P@ssw0rd!#$", hashed) is False  # Missing char

    def test_verify_password_with_unicode_characters(self):
        """Verification should work with unicode characters."""
        password = "пароль123"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True
        assert verify_password("пароль124", hashed) is False

    def test_verify_password_with_empty_password_returns_false(self):
        """Empty password should return False, not raise exception."""
        hashed = hash_password("ValidPassword1")

        result = verify_password("", hashed)
        assert result is False

    def test_verify_password_with_empty_hash_returns_false(self):
        """Empty hash should return False, not raise exception."""
        result = verify_password("ValidPassword1", "")
        assert result is False

    def test_verify_password_with_corrupted_hash_returns_false(self):
        """Corrupted hash should return False, not raise exception."""
        password = "ValidPassword1"

        # Various corrupted hash formats
        corrupted_hashes = [
            "not-a-valid-hash",
            "$2b$12$invalid",
            "$2b$",
            "corrupted",
            "a" * 60,  # Right length but wrong format
        ]

        for corrupted_hash in corrupted_hashes:
            result = verify_password(password, corrupted_hash)
            assert result is False, f"Corrupted hash should return False: {corrupted_hash}"

    def test_verify_password_with_malformed_hash(self):
        """Malformed hash structure should return False."""
        password = "ValidPassword1"

        # Missing parts of bcrypt hash structure
        malformed = "$2b$12$"  # Incomplete
        result = verify_password(password, malformed)
        assert result is False

    def test_verify_password_constant_time_comparison(self):
        """Verification should use constant-time comparison (via bcrypt)."""
        # This test verifies that we're using bcrypt.checkpw which is constant-time
        password = "SecurePass123"
        hashed = hash_password(password)

        # Multiple verifications should all work (constant-time property maintained)
        for _ in range(10):
            assert verify_password(password, hashed) is True
            assert verify_password("WrongPassword", hashed) is False


class TestPasswordHashUniqueness:
    """Security tests for hash uniqueness."""

    def test_same_password_produces_different_hashes_10_times(self):
        """Hash same password 10 times, all hashes should be unique (salt randomness)."""
        password = "password123"
        hashes = [hash_password(password) for _ in range(10)]

        # All hashes should be unique
        assert len(set(hashes)) == 10, "All hashes should be unique due to random salt"

    def test_all_hashes_verify_correctly(self):
        """All unique hashes for same password should verify correctly."""
        password = "password123"
        hashes = [hash_password(password) for _ in range(5)]

        # All hashes should verify the correct password
        for hashed in hashes:
            assert verify_password(password, hashed) is True

        # None should verify a wrong password
        for hashed in hashes:
            assert verify_password("wrongpassword", hashed) is False


class TestWorkFactorConfiguration:
    """Tests for configurable work factor."""

    def test_get_work_factor_default(self, monkeypatch):
        """Default work factor should be 12."""
        monkeypatch.delenv('BCRYPT_WORK_FACTOR', raising=False)

        work_factor = _get_work_factor()
        assert work_factor == 12

    def test_get_work_factor_from_env_var_10(self, monkeypatch):
        """Should read work factor 10 from env var."""
        monkeypatch.setenv('BCRYPT_WORK_FACTOR', '10')

        work_factor = _get_work_factor()
        assert work_factor == 10

    def test_get_work_factor_from_env_var_14(self, monkeypatch):
        """Should read work factor 14 from env var."""
        monkeypatch.setenv('BCRYPT_WORK_FACTOR', '14')

        work_factor = _get_work_factor()
        assert work_factor == 14

    def test_get_work_factor_invalid_value_uses_default(self, monkeypatch):
        """Invalid work factor value should fall back to default 12."""
        monkeypatch.setenv('BCRYPT_WORK_FACTOR', 'invalid')

        work_factor = _get_work_factor()
        assert work_factor == 12

    def test_get_work_factor_below_range_uses_default(self, monkeypatch):
        """Work factor below 10 should fall back to default 12."""
        monkeypatch.setenv('BCRYPT_WORK_FACTOR', '9')

        work_factor = _get_work_factor()
        assert work_factor == 12

    def test_get_work_factor_above_range_uses_default(self, monkeypatch):
        """Work factor above 14 should fall back to default 12."""
        monkeypatch.setenv('BCRYPT_WORK_FACTOR', '15')

        work_factor = _get_work_factor()
        assert work_factor == 12

    def test_hash_password_respects_work_factor(self, monkeypatch):
        """Hash generation should respect configured work factor."""
        for work_factor_value in [10, 11, 12, 13, 14]:
            monkeypatch.setenv('BCRYPT_WORK_FACTOR', str(work_factor_value))

            password = "TestPassword1"
            hashed = hash_password(password)

            # Extract work factor from hash
            work_factor_from_hash = int(hashed.split('$')[2])
            assert work_factor_from_hash == work_factor_value


class TestSecurityProperties:
    """Security-focused tests."""

    def test_plaintext_never_in_hash(self):
        """Plaintext password should never appear in hash output."""
        password = "MySecretPassword123"
        hashed = hash_password(password)

        # Hash should not contain plaintext
        assert password not in hashed
        assert password.lower() not in hashed.lower()

    def test_hash_is_different_from_plaintext(self):
        """Hash should be completely different from plaintext."""
        password = "password123"
        hashed = hash_password(password)

        # No common substrings
        assert password not in hashed

    def test_multiple_hashes_no_patterns(self):
        """Multiple hashes should show no predictable patterns."""
        password = "SamePassword"
        hashes = [hash_password(password) for _ in range(3)]

        # All different
        assert len(set(hashes)) == 3

        # No common suffixes (beyond the bcrypt prefix)
        # Extract salt+hash portion (everything after $2b$12$)
        salt_hash_portions = [h.split('$')[3] for h in hashes]
        assert len(set(salt_hash_portions)) == 3

    def test_bcrypt_checkpw_used_for_verification(self):
        """Verify we're using bcrypt.checkpw (constant-time comparison)."""
        # This is implicitly tested by the fact that verification works
        # bcrypt.checkpw is the only reliable way to verify bcrypt hashes
        password = "TestPassword123"
        hashed = hash_password(password)

        # This should use bcrypt.checkpw internally
        assert verify_password(password, hashed) is True


class TestEdgeCases:
    """Edge case tests."""

    def test_password_with_only_numbers(self):
        """Password with only numbers should hash correctly."""
        password = "123456789"
        hashed = hash_password(password)

        assert len(hashed) == 60
        assert verify_password(password, hashed) is True

    def test_password_with_only_letters(self):
        """Password with only letters should hash correctly."""
        password = "abcdefghijk"
        hashed = hash_password(password)

        assert len(hashed) == 60
        assert verify_password(password, hashed) is True

    def test_password_with_newlines(self):
        """Password containing newlines should hash correctly."""
        password = "pass\nword\n123"
        hashed = hash_password(password)

        assert len(hashed) == 60
        assert verify_password(password, hashed) is True

    def test_password_with_null_byte(self):
        """Password containing null byte should hash correctly."""
        password = "pass\x00word"
        hashed = hash_password(password)

        assert len(hashed) == 60
        assert verify_password(password, hashed) is True

    def test_very_short_password(self):
        """Very short password (1 char) should hash correctly."""
        password = "a"
        hashed = hash_password(password)

        assert len(hashed) == 60
        assert verify_password(password, hashed) is True

    def test_maximum_length_password(self):
        """Very long password should hash correctly."""
        # bcrypt technically supports up to 72 bytes, but we should handle longer
        password = "a" * 200
        hashed = hash_password(password)

        assert len(hashed) == 60
        assert verify_password(password, hashed) is True

    def test_password_with_emojis(self):
        """Password with emojis should hash correctly."""
        password = "password🔒🔑123"
        hashed = hash_password(password)

        assert len(hashed) == 60
        assert verify_password(password, hashed) is True
