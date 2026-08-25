"""
Integration tests for registration API endpoint.

Tests verify the complete registration flow from HTTP request to database
persistence, using Flask test client with a real SQLite database.

Requirements Coverage:
    FR-1: Registration endpoint accepts username, email, password
    FR-2, FR-3, FR-4: Validation for username, email, password
    FR-5, FR-6, FR-7: Uniqueness enforcement with 409 responses
    FR-8, FR-9: Password hashing, no plaintext storage
    FR-16, FR-17: Error response format

Architecture Reference: Section 5.1 (POST /api/register)
"""

import pytest
import os
import tempfile
import sqlite3
from datetime import datetime
from src.app import create_app
from src.config.config import Config


@pytest.fixture
def test_db():
    """Create temporary SQLite database for testing."""
    fd, db_path = tempfile.mkstemp(suffix='.db')
    yield db_path
    os.close(fd)
    os.unlink(db_path)


@pytest.fixture
def app(test_db):
    """Create Flask app with test configuration."""
    # Set required environment variables for testing
    os.environ['JWT_SECRET_KEY'] = 'test-secret-key-minimum-32-characters-long'
    os.environ['DATABASE_PATH'] = test_db

    # Create config and app
    config = Config()
    app = create_app(config)
    app.config['TESTING'] = True

    return app


@pytest.fixture
def client(app):
    """Create Flask test client."""
    return app.test_client()


@pytest.fixture
def db_connection(test_db):
    """Provide direct database connection for verification."""
    conn = sqlite3.connect(test_db)
    conn.row_factory = sqlite3.Row
    yield conn
    conn.close()


# ===== Success Cases =====

def test_register_user_success(client, db_connection):
    """Test successful user registration returns 201 with user data."""
    # Arrange
    request_data = {
        "username": "johndoe",
        "email": "john@example.com",
        "password": "SecurePass123"
    }

    # Act
    response = client.post('/api/register', json=request_data)

    # Assert response
    assert response.status_code == 201
    assert response.content_type == 'application/json'

    data = response.get_json()
    assert 'user_id' in data
    assert data['username'] == "johndoe"
    assert data['email'] == "john@example.com"
    assert 'created_at' in data
    assert data['created_at'].endswith('Z')  # ISO 8601 format

    # Verify user in database
    cursor = db_connection.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", ("john@example.com",))
    user = cursor.fetchone()

    assert user is not None
    assert user['id'] == data['user_id']
    assert user['username'] == "johndoe"
    assert user['email'] == "john@example.com"
    assert user['password_hash'].startswith('$2b$')  # Bcrypt hash
    assert user['created_at'] is not None


def test_register_user_password_hashed(client, db_connection):
    """Test plaintext password is never stored in database (FR-9)."""
    # Arrange
    request_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "MyPassword123"
    }

    # Act
    response = client.post('/api/register', json=request_data)

    # Assert
    assert response.status_code == 201

    # Verify password is hashed, not plaintext
    cursor = db_connection.cursor()
    cursor.execute("SELECT password_hash FROM users WHERE email = ?", ("test@example.com",))
    user = cursor.fetchone()

    password_hash = user['password_hash']
    assert password_hash != "MyPassword123"  # Not plaintext
    assert password_hash.startswith('$2b$')  # Bcrypt format
    assert len(password_hash) == 60  # Bcrypt hash length


# ===== Missing Field Errors =====

def test_register_missing_username(client):
    """Test missing username returns 400 with MISSING_FIELD code."""
    request_data = {
        "username": "",
        "email": "test@example.com",
        "password": "Password123"
    }

    response = client.post('/api/register', json=request_data)

    assert response.status_code == 400
    data = response.get_json()
    assert data['code'] == "MISSING_FIELD"
    assert "username" in data['error'].lower()


def test_register_missing_email(client):
    """Test missing email returns 400 with MISSING_FIELD code."""
    request_data = {
        "username": "testuser",
        "email": "",
        "password": "Password123"
    }

    response = client.post('/api/register', json=request_data)

    assert response.status_code == 400
    data = response.get_json()
    assert data['code'] == "MISSING_FIELD"
    assert "email" in data['error'].lower()


def test_register_missing_password(client):
    """Test missing password returns 400 with MISSING_FIELD code."""
    request_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": ""
    }

    response = client.post('/api/register', json=request_data)

    assert response.status_code == 400
    data = response.get_json()
    assert data['code'] == "MISSING_FIELD"
    assert "password" in data['error'].lower()


def test_register_missing_json_body(client):
    """Test missing JSON body returns 415 or 400 error."""
    response = client.post('/api/register')

    # Flask returns 415 Unsupported Media Type when Content-Type is not application/json
    # This is acceptable behavior - client must send proper Content-Type header
    assert response.status_code in [400, 415]
    data = response.get_json()
    assert 'code' in data
    assert 'error' in data


# ===== Username Validation Errors =====

def test_register_username_too_short(client):
    """Test username < 3 characters returns 400 with INVALID_USERNAME code."""
    request_data = {
        "username": "ab",
        "email": "test@example.com",
        "password": "Password123"
    }

    response = client.post('/api/register', json=request_data)

    assert response.status_code == 400
    data = response.get_json()
    assert data['code'] == "INVALID_USERNAME"


def test_register_username_too_long(client):
    """Test username > 20 characters returns 400 with INVALID_USERNAME code."""
    request_data = {
        "username": "a" * 21,
        "email": "test@example.com",
        "password": "Password123"
    }

    response = client.post('/api/register', json=request_data)

    assert response.status_code == 400
    data = response.get_json()
    assert data['code'] == "INVALID_USERNAME"


def test_register_username_invalid_characters(client):
    """Test username with special characters returns 400 with INVALID_USERNAME code."""
    invalid_usernames = [
        "john-doe",  # Hyphen not allowed
        "john.doe",  # Dot not allowed
        "john@doe",  # @ not allowed
        "john doe",  # Space not allowed
    ]

    for username in invalid_usernames:
        request_data = {
            "username": username,
            "email": "test@example.com",
            "password": "Password123"
        }

        response = client.post('/api/register', json=request_data)

        assert response.status_code == 400
        data = response.get_json()
        assert data['code'] == "INVALID_USERNAME", f"Failed for username: {username}"


def test_register_username_unicode_rejected(client):
    """Test username with unicode characters returns 400 (BLOCKER-3 resolution)."""
    request_data = {
        "username": "café",  # Non-ASCII characters
        "email": "test@example.com",
        "password": "Password123"
    }

    response = client.post('/api/register', json=request_data)

    assert response.status_code == 400
    data = response.get_json()
    assert data['code'] == "INVALID_USERNAME"


# ===== Email Validation Errors =====

def test_register_invalid_email_format(client):
    """Test invalid email format returns 400 with INVALID_EMAIL code."""
    invalid_emails = [
        "notanemail",
        "user@",
        "@example.com",
        "user@domain",
        "user domain@example.com"
    ]

    for email in invalid_emails:
        request_data = {
            "username": "testuser",
            "email": email,
            "password": "Password123"
        }

        response = client.post('/api/register', json=request_data)

        assert response.status_code == 400
        data = response.get_json()
        assert data['code'] == "INVALID_EMAIL", f"Failed for email: {email}"


# ===== Password Validation Errors =====

def test_register_password_too_short(client):
    """Test password < 8 characters returns 400 with INVALID_PASSWORD code."""
    request_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "Pass1"
    }

    response = client.post('/api/register', json=request_data)

    assert response.status_code == 400
    data = response.get_json()
    assert data['code'] == "INVALID_PASSWORD"


def test_register_password_no_letters(client):
    """Test password without letters returns 400 with INVALID_PASSWORD code."""
    request_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "12345678"
    }

    response = client.post('/api/register', json=request_data)

    assert response.status_code == 400
    data = response.get_json()
    assert data['code'] == "INVALID_PASSWORD"


def test_register_password_no_digits(client):
    """Test password without digits returns 400 with INVALID_PASSWORD code."""
    request_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "NoDigitsHere"
    }

    response = client.post('/api/register', json=request_data)

    assert response.status_code == 400
    data = response.get_json()
    assert data['code'] == "INVALID_PASSWORD"


# ===== Uniqueness Enforcement (409 Conflict) =====

def test_register_duplicate_username(client):
    """Test duplicate username returns 409 with USERNAME_EXISTS code (FR-6)."""
    # Register first user
    request_data = {
        "username": "johndoe",
        "email": "john@example.com",
        "password": "Password123"
    }
    response = client.post('/api/register', json=request_data)
    assert response.status_code == 201

    # Try to register second user with same username
    request_data = {
        "username": "johndoe",
        "email": "different@example.com",
        "password": "Password456"
    }
    response = client.post('/api/register', json=request_data)

    assert response.status_code == 409
    data = response.get_json()
    assert data['code'] == "USERNAME_EXISTS"
    assert data['error'] == "Username already exists"


def test_register_duplicate_email(client):
    """Test duplicate email returns 409 with EMAIL_EXISTS code (FR-7)."""
    # Register first user
    request_data = {
        "username": "johndoe",
        "email": "john@example.com",
        "password": "Password123"
    }
    response = client.post('/api/register', json=request_data)
    assert response.status_code == 201

    # Try to register second user with same email
    request_data = {
        "username": "differentuser",
        "email": "john@example.com",
        "password": "Password456"
    }
    response = client.post('/api/register', json=request_data)

    assert response.status_code == 409
    data = response.get_json()
    assert data['code'] == "EMAIL_EXISTS"
    assert data['error'] == "Email already registered"


def test_register_case_insensitive_email_uniqueness(client):
    """Test email uniqueness is case-insensitive (BLOCKER-3 resolution)."""
    # Register user with lowercase email
    request_data = {
        "username": "johndoe",
        "email": "john@example.com",
        "password": "Password123"
    }
    response = client.post('/api/register', json=request_data)
    assert response.status_code == 201

    # Try to register with uppercase email
    request_data = {
        "username": "differentuser",
        "email": "JOHN@EXAMPLE.COM",
        "password": "Password456"
    }
    response = client.post('/api/register', json=request_data)

    assert response.status_code == 409
    data = response.get_json()
    assert data['code'] == "EMAIL_EXISTS"


def test_register_case_insensitive_username_uniqueness(client):
    """Test username uniqueness is case-insensitive."""
    # Register user with lowercase username
    request_data = {
        "username": "johndoe",
        "email": "john@example.com",
        "password": "Password123"
    }
    response = client.post('/api/register', json=request_data)
    assert response.status_code == 201

    # Try to register with uppercase username
    request_data = {
        "username": "JOHNDOE",
        "email": "different@example.com",
        "password": "Password456"
    }
    response = client.post('/api/register', json=request_data)

    assert response.status_code == 409
    data = response.get_json()
    assert data['code'] == "USERNAME_EXISTS"


# ===== Valid Username Formats =====

def test_register_valid_username_formats(client):
    """Test various valid username formats are accepted."""
    valid_usernames = [
        "abc",  # Minimum length
        "user_123",  # With underscore and digits
        "JohnDoe",  # Mixed case
        "a1b2c3",  # Alphanumeric
        "a" * 20  # Maximum length
    ]

    for idx, username in enumerate(valid_usernames):
        request_data = {
            "username": username,
            "email": f"user{idx}@example.com",
            "password": "Password123"
        }

        response = client.post('/api/register', json=request_data)

        assert response.status_code == 201, f"Failed for valid username: {username}"
        data = response.get_json()
        assert data['username'] == username


# ===== Response Format Verification =====

def test_register_response_structure(client):
    """Test registration response has exactly required fields (FR-16)."""
    request_data = {
        "username": "johndoe",
        "email": "john@example.com",
        "password": "Password123"
    }

    response = client.post('/api/register', json=request_data)

    assert response.status_code == 201
    data = response.get_json()

    # Verify exactly 4 fields in success response
    expected_fields = {'user_id', 'username', 'email', 'created_at'}
    assert set(data.keys()) == expected_fields

    # Verify types
    assert isinstance(data['user_id'], int)
    assert isinstance(data['username'], str)
    assert isinstance(data['email'], str)
    assert isinstance(data['created_at'], str)


def test_register_error_response_structure(client):
    """Test registration error response has exactly error and code fields (FR-16)."""
    request_data = {
        "username": "ab",  # Invalid: too short
        "email": "test@example.com",
        "password": "Password123"
    }

    response = client.post('/api/register', json=request_data)

    assert response.status_code == 400
    data = response.get_json()

    # Verify exactly 2 fields in error response
    assert set(data.keys()) == {'error', 'code'}
    assert isinstance(data['error'], str)
    assert isinstance(data['code'], str)
