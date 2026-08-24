"""
Unit tests for input validation utilities.

Tests cover requirements FR-2, FR-3, FR-4 and architecture Section 6.3.
Test strategy per TASK-7 implementation plan:
- Valid inputs (happy path)
- Invalid formats (boundary conditions)
- Edge cases (empty strings, special characters, unicode, length boundaries)
- BLOCKER-3: Unicode/homoglyph attack prevention
- MAJOR-5: Empty string handling
"""

import pytest
from src.utils.validators import validate_username, validate_email, validate_password


class TestValidateUsername:
    """Test username validation per FR-2 and architecture Section 6.3."""

    # Valid cases: 3-20 chars, alphanumeric + underscore
    def test_valid_username_lowercase(self):
        """Test valid username with lowercase letters."""
        is_valid, error = validate_username("johndoe")
        assert is_valid is True
        assert error is None

    def test_valid_username_uppercase(self):
        """Test valid username with uppercase letters."""
        is_valid, error = validate_username("JOHNDOE")
        assert is_valid is True
        assert error is None

    def test_valid_username_mixed_case(self):
        """Test valid username with mixed case."""
        is_valid, error = validate_username("JohnDoe")
        assert is_valid is True
        assert error is None

    def test_valid_username_with_numbers(self):
        """Test valid username with numbers."""
        is_valid, error = validate_username("user123")
        assert is_valid is True
        assert error is None

    def test_valid_username_with_underscore(self):
        """Test valid username with underscores."""
        is_valid, error = validate_username("user_name")
        assert is_valid is True
        assert error is None

    def test_valid_username_alphanumeric_underscore(self):
        """Test valid username with all allowed characters."""
        is_valid, error = validate_username("user_123")
        assert is_valid is True
        assert error is None

    def test_valid_username_starts_with_underscore(self):
        """Test valid username starting with underscore."""
        is_valid, error = validate_username("_username")
        assert is_valid is True
        assert error is None

    def test_valid_username_ends_with_underscore(self):
        """Test valid username ending with underscore."""
        is_valid, error = validate_username("username_")
        assert is_valid is True
        assert error is None

    def test_valid_username_minimum_length(self):
        """Test valid username at minimum length (3 characters)."""
        is_valid, error = validate_username("abc")
        assert is_valid is True
        assert error is None

    def test_valid_username_maximum_length(self):
        """Test valid username at maximum length (20 characters)."""
        is_valid, error = validate_username("a" * 20)
        assert is_valid is True
        assert error is None

    # Invalid cases: too short, too long, special chars
    def test_invalid_username_too_short(self):
        """Test username too short (less than 3 characters)."""
        is_valid, error = validate_username("ab")
        assert is_valid is False
        assert error == "Username must be 3-20 alphanumeric characters or underscores"

    def test_invalid_username_one_char(self):
        """Test username with only one character."""
        is_valid, error = validate_username("a")
        assert is_valid is False
        assert error == "Username must be 3-20 alphanumeric characters or underscores"

    def test_invalid_username_too_long(self):
        """Test username too long (more than 20 characters)."""
        is_valid, error = validate_username("a" * 21)
        assert is_valid is False
        assert error == "Username must be 3-20 alphanumeric characters or underscores"

    def test_invalid_username_with_hyphen(self):
        """Test username with hyphen (not allowed)."""
        is_valid, error = validate_username("john-doe")
        assert is_valid is False
        assert error == "Username must be 3-20 alphanumeric characters or underscores"

    def test_invalid_username_with_space(self):
        """Test username with space (not allowed)."""
        is_valid, error = validate_username("john doe")
        assert is_valid is False
        assert error == "Username must be 3-20 alphanumeric characters or underscores"

    def test_invalid_username_with_dot(self):
        """Test username with dot (not allowed)."""
        is_valid, error = validate_username("john.doe")
        assert is_valid is False
        assert error == "Username must be 3-20 alphanumeric characters or underscores"

    def test_invalid_username_with_special_chars(self):
        """Test username with various special characters (not allowed)."""
        invalid_usernames = ["user@123", "user#name", "user$name", "user%name", "user&name"]
        for username in invalid_usernames:
            is_valid, error = validate_username(username)
            assert is_valid is False
            assert error == "Username must be 3-20 alphanumeric characters or underscores"

    # Unicode and homoglyph attack prevention (BLOCKER-3)
    def test_invalid_username_with_unicode_accents(self):
        """Test username with unicode accents (not allowed per BLOCKER-3)."""
        is_valid, error = validate_username("café")
        assert is_valid is False
        assert error == "Username must be 3-20 alphanumeric characters or underscores"

    def test_invalid_username_with_cyrillic_homoglyph(self):
        """Test username with Cyrillic 'a' homoglyph (not allowed per BLOCKER-3)."""
        # Cyrillic 'а' (U+0430) looks like Latin 'a' (U+0061)
        is_valid, error = validate_username("аdmin")  # First char is Cyrillic
        assert is_valid is False
        assert error == "Username must be 3-20 alphanumeric characters or underscores"

    def test_invalid_username_with_emoji(self):
        """Test username with emoji (not allowed per BLOCKER-3)."""
        is_valid, error = validate_username("user😀")
        assert is_valid is False
        assert error == "Username must be 3-20 alphanumeric characters or underscores"

    def test_invalid_username_with_chinese_chars(self):
        """Test username with Chinese characters (not allowed per BLOCKER-3)."""
        is_valid, error = validate_username("用户123")
        assert is_valid is False
        assert error == "Username must be 3-20 alphanumeric characters or underscores"

    # Empty string handling (MAJOR-5)
    def test_empty_string_returns_missing_field(self):
        """Test empty string treated as MISSING_FIELD per MAJOR-5."""
        is_valid, error = validate_username("")
        assert is_valid is False
        assert error == "MISSING_FIELD"


class TestValidateEmail:
    """Test email validation per FR-3 using email-validator library."""

    # Valid cases: standard email formats
    def test_valid_email_simple(self):
        """Test valid simple email address."""
        is_valid, error = validate_email("user@example.com")
        assert is_valid is True
        assert error is None

    def test_valid_email_with_subdomain(self):
        """Test valid email with subdomain."""
        is_valid, error = validate_email("user@mail.example.com")
        assert is_valid is True
        assert error is None

    def test_valid_email_with_plus_addressing(self):
        """Test valid email with plus addressing (subaddressing)."""
        is_valid, error = validate_email("john.doe+test@example.com")
        assert is_valid is True
        assert error is None

    def test_valid_email_with_dots_in_local_part(self):
        """Test valid email with dots in local part."""
        is_valid, error = validate_email("john.doe@example.com")
        assert is_valid is True
        assert error is None

    def test_valid_email_with_numbers(self):
        """Test valid email with numbers."""
        is_valid, error = validate_email("user123@example456.com")
        assert is_valid is True
        assert error is None

    def test_valid_email_with_hyphen_in_domain(self):
        """Test valid email with hyphen in domain."""
        is_valid, error = validate_email("user@my-domain.com")
        assert is_valid is True
        assert error is None

    def test_valid_email_with_country_tld(self):
        """Test valid email with country code TLD."""
        is_valid, error = validate_email("user@example.co.uk")
        assert is_valid is True
        assert error is None

    def test_valid_email_long_tld(self):
        """Test valid email with long TLD."""
        is_valid, error = validate_email("user@example.technology")
        assert is_valid is True
        assert error is None

    # Invalid cases: malformed emails
    def test_invalid_email_no_at_symbol(self):
        """Test invalid email without @ symbol."""
        is_valid, error = validate_email("notanemail")
        assert is_valid is False
        assert error == "Invalid email format"

    def test_invalid_email_missing_local_part(self):
        """Test invalid email missing local part."""
        is_valid, error = validate_email("@example.com")
        assert is_valid is False
        assert error == "Invalid email format"

    def test_invalid_email_missing_domain(self):
        """Test invalid email missing domain."""
        is_valid, error = validate_email("user@")
        assert is_valid is False
        assert error == "Invalid email format"

    def test_invalid_email_missing_tld(self):
        """Test invalid email missing TLD."""
        is_valid, error = validate_email("user@domain")
        assert is_valid is False
        assert error == "Invalid email format"

    def test_invalid_email_double_at(self):
        """Test invalid email with double @ symbol."""
        is_valid, error = validate_email("user@@example.com")
        assert is_valid is False
        assert error == "Invalid email format"

    def test_invalid_email_spaces(self):
        """Test invalid email with spaces."""
        is_valid, error = validate_email("user name@example.com")
        assert is_valid is False
        assert error == "Invalid email format"

    def test_invalid_email_trailing_dot(self):
        """Test invalid email with trailing dot."""
        is_valid, error = validate_email("user@example.com.")
        assert is_valid is False
        assert error == "Invalid email format"

    def test_invalid_email_leading_dot(self):
        """Test invalid email with leading dot in local part."""
        is_valid, error = validate_email(".user@example.com")
        assert is_valid is False
        assert error == "Invalid email format"

    def test_invalid_email_consecutive_dots(self):
        """Test invalid email with consecutive dots."""
        is_valid, error = validate_email("user..name@example.com")
        assert is_valid is False
        assert error == "Invalid email format"

    # Empty string handling (MAJOR-5)
    def test_empty_string_returns_missing_field(self):
        """Test empty string treated as MISSING_FIELD per MAJOR-5."""
        is_valid, error = validate_email("")
        assert is_valid is False
        assert error == "MISSING_FIELD"


class TestValidatePassword:
    """Test password validation per FR-4."""

    # Valid cases: 8+ chars with letter and number
    def test_valid_password_simple(self):
        """Test valid simple password."""
        is_valid, error = validate_password("Password1")
        assert is_valid is True
        assert error is None

    def test_valid_password_with_multiple_numbers(self):
        """Test valid password with multiple numbers."""
        is_valid, error = validate_password("SecurePass123")
        assert is_valid is True
        assert error is None

    def test_valid_password_minimum_complexity(self):
        """Test valid password at minimum complexity (8 chars, 1 letter, 1 number)."""
        is_valid, error = validate_password("abc12345")
        assert is_valid is True
        assert error is None

    def test_valid_password_numbers_first(self):
        """Test valid password with numbers first."""
        is_valid, error = validate_password("12345abc")
        assert is_valid is True
        assert error is None

    def test_valid_password_mixed_letters_numbers(self):
        """Test valid password with mixed letters and numbers."""
        is_valid, error = validate_password("a1b2c3d4")
        assert is_valid is True
        assert error is None

    def test_valid_password_long(self):
        """Test valid long password."""
        is_valid, error = validate_password("ThisIsAVeryLongPassword12345")
        assert is_valid is True
        assert error is None

    def test_valid_password_with_special_chars(self):
        """Test valid password with special characters (allowed but not required)."""
        is_valid, error = validate_password("Pass@word1!")
        assert is_valid is True
        assert error is None

    def test_valid_password_uppercase_lowercase_numbers(self):
        """Test valid password with uppercase, lowercase, and numbers."""
        is_valid, error = validate_password("MyPassword123")
        assert is_valid is True
        assert error is None

    def test_valid_password_exactly_8_chars(self):
        """Test valid password at exactly 8 characters."""
        is_valid, error = validate_password("Passw0rd")
        assert is_valid is True
        assert error is None

    # Invalid cases: too short, no letters, no digits
    def test_invalid_password_too_short(self):
        """Test invalid password too short (less than 8 characters)."""
        is_valid, error = validate_password("Pass1")
        assert is_valid is False
        assert error == "Password must be at least 8 characters with one letter and one number"

    def test_invalid_password_7_chars_with_letter_number(self):
        """Test invalid password with 7 characters (just below minimum)."""
        is_valid, error = validate_password("Pass123")
        assert is_valid is False
        assert error == "Password must be at least 8 characters with one letter and one number"

    def test_invalid_password_no_letters(self):
        """Test invalid password with no letters."""
        is_valid, error = validate_password("12345678")
        assert is_valid is False
        assert error == "Password must be at least 8 characters with one letter and one number"

    def test_invalid_password_no_digits(self):
        """Test invalid password with no digits."""
        is_valid, error = validate_password("Password")
        assert is_valid is False
        assert error == "Password must be at least 8 characters with one letter and one number"

    def test_invalid_password_only_lowercase_no_digits(self):
        """Test invalid password with only lowercase letters."""
        is_valid, error = validate_password("password")
        assert is_valid is False
        assert error == "Password must be at least 8 characters with one letter and one number"

    def test_invalid_password_only_special_chars(self):
        """Test invalid password with only special characters."""
        is_valid, error = validate_password("!@#$%^&*")
        assert is_valid is False
        assert error == "Password must be at least 8 characters with one letter and one number"

    def test_invalid_password_special_chars_and_numbers_no_letters(self):
        """Test invalid password with special chars and numbers but no letters."""
        is_valid, error = validate_password("12345!@#")
        assert is_valid is False
        assert error == "Password must be at least 8 characters with one letter and one number"

    def test_invalid_password_special_chars_and_letters_no_numbers(self):
        """Test invalid password with special chars and letters but no numbers."""
        is_valid, error = validate_password("Password!@#")
        assert is_valid is False
        assert error == "Password must be at least 8 characters with one letter and one number"

    # Empty string handling (MAJOR-5)
    def test_empty_string_returns_missing_field(self):
        """Test empty string treated as MISSING_FIELD per MAJOR-5."""
        is_valid, error = validate_password("")
        assert is_valid is False
        assert error == "MISSING_FIELD"

    # Edge cases
    def test_password_with_whitespace(self):
        """Test password with whitespace (allowed if meets other requirements)."""
        is_valid, error = validate_password("Pass word1")
        assert is_valid is True
        assert error is None

    def test_password_with_tab(self):
        """Test password with tab character (allowed if meets other requirements)."""
        is_valid, error = validate_password("Pass\tword1")
        assert is_valid is True
        assert error is None

    def test_password_with_unicode(self):
        """Test password with unicode characters (allowed if meets other requirements)."""
        is_valid, error = validate_password("Pässwörd1")
        assert is_valid is True
        assert error is None
