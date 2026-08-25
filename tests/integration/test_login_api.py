"""
Integration tests for login API endpoint.

Tests verify the complete authentication flow from HTTP request to JWT token
generation, using Flask test client with a real SQLite database.

Requirements Coverage:
    FR-10: Login endpoint accepts email, password
    FR-11: Password verification against bcrypt hash
    FR-12, FR-13, FR-14: JWT token generation with required claims and 1-hour expiration
    FR-15: 401 response for invalid credentials
    FR-16: Error response format

Architecture Reference: Section 5.2 (POST /api/login)
"""

import pytest
import os
import tempfile
import jwt
import time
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
def jwt_secret_key():
    """JWT secret key for testing."""
    return 'test-secret-key-minimum-32-characters-long'


@pytest.fixture
def app(test_db, jwt_secret_key):
    """Create Flask app with test configuration."""
    # Set required environment variables for testing
    os.environ['JWT_SECRET_KEY'] = jwt_secret_key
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
def registered_user(client):
    """Register a test user and return credentials."""
    credentials = {
        "username": "johndoe",
        "email": "john@example.com",
        "password": "SecurePass123"
    }

    # Register user
    response = client.post('/api/register', json=credentials)
    assert response.status_code == 201

    user_data = response.get_json()
    credentials['user_id'] = user_data['user_id']

    return credentials


# ===== Success Cases =====

def test_login_success(client, registered_user, jwt_secret_key):
    """Test successful login returns 200 with JWT token and user data."""
    # Arrange
    request_data = {
        "email": registered_user['email'],
        "password": registered_user['password']
    }

    # Act
    response = client.post('/api/login', json=request_data)

    # Assert response
    assert response.status_code == 200
    assert response.content_type == 'application/json'

    data = response.get_json()
    assert 'token' in data
    assert 'user_id' in data
    assert 'username' in data
    assert 'expires_at' in data

    assert data['user_id'] == registered_user['user_id']
    assert data['username'] == registered_user['username']
    assert data['expires_at'].endswith('Z')  # ISO 8601 format

    # Verify JWT token is valid
    token = data['token']
    decoded = jwt.decode(token, jwt_secret_key, algorithms=['HS256'])
    assert decoded['user_id'] == registered_user['user_id']
    assert decoded['username'] == registered_user['username']
    assert decoded['email'] == registered_user['email']


def test_login_jwt_token_structure(client, registered_user, jwt_secret_key):
    """Test JWT token contains all required claims (FR-13)."""
    # Arrange
    request_data = {
        "email": registered_user['email'],
        "password": registered_user['password']
    }

    # Act
    response = client.post('/api/login', json=request_data)
    data = response.get_json()
    token = data['token']

    # Decode token
    decoded = jwt.decode(token, jwt_secret_key, algorithms=['HS256'])

    # Assert all required claims present
    required_claims = {'user_id', 'username', 'email', 'issued_at', 'expires_at', 'iat', 'exp'}
    assert set(decoded.keys()) == required_claims

    # Verify application-specific claims
    assert decoded['user_id'] == registered_user['user_id']
    assert decoded['username'] == registered_user['username']
    assert decoded['email'] == registered_user['email']

    # Verify timestamps
    assert isinstance(decoded['issued_at'], int)
    assert isinstance(decoded['expires_at'], int)
    assert isinstance(decoded['iat'], int)
    assert isinstance(decoded['exp'], int)

    # Verify issued_at == iat and expires_at == exp (MAJOR-3 resolution)
    assert decoded['issued_at'] == decoded['iat']
    assert decoded['expires_at'] == decoded['exp']


def test_login_jwt_token_expiration(client, registered_user, jwt_secret_key):
    """Test JWT token expires exactly 1 hour after issuance (FR-14)."""
    # Arrange
    request_data = {
        "email": registered_user['email'],
        "password": registered_user['password']
    }

    # Act
    before_time = int(time.time())
    response = client.post('/api/login', json=request_data)
    after_time = int(time.time())

    data = response.get_json()
    token = data['token']

    # Decode token
    decoded = jwt.decode(token, jwt_secret_key, algorithms=['HS256'])

    # Assert expiration is exactly 3600 seconds (1 hour) after issuance
    issued_at = decoded['issued_at']
    expires_at = decoded['expires_at']

    assert expires_at - issued_at == 3600  # Exactly 1 hour

    # Verify timestamps are reasonable (within test execution time)
    assert before_time <= issued_at <= after_time
    assert before_time + 3600 <= expires_at <= after_time + 3600


def test_login_case_insensitive_email(client, registered_user):
    """Test login email is case-insensitive."""
    # Arrange: User registered with lowercase email
    request_data = {
        "email": registered_user['email'].upper(),  # Try uppercase
        "password": registered_user['password']
    }

    # Act
    response = client.post('/api/login', json=request_data)

    # Assert success
    assert response.status_code == 200
    data = response.get_json()
    assert data['user_id'] == registered_user['user_id']


# ===== Missing Field Errors =====

def test_login_missing_email(client):
    """Test missing email returns 400 with MISSING_FIELD code."""
    request_data = {
        "email": "",
        "password": "Password123"
    }

    response = client.post('/api/login', json=request_data)

    assert response.status_code == 400
    data = response.get_json()
    assert data['code'] == "MISSING_FIELD"
    assert "email" in data['error'].lower()


def test_login_missing_password(client):
    """Test missing password returns 400 with MISSING_FIELD code."""
    request_data = {
        "email": "test@example.com",
        "password": ""
    }

    response = client.post('/api/login', json=request_data)

    assert response.status_code == 400
    data = response.get_json()
    assert data['code'] == "MISSING_FIELD"
    assert "password" in data['error'].lower()


def test_login_missing_json_body(client):
    """Test missing JSON body returns 415 or 400 error."""
    response = client.post('/api/login')

    # Flask returns 415 Unsupported Media Type when Content-Type is not application/json
    # This is acceptable behavior - client must send proper Content-Type header
    assert response.status_code in [400, 415]
    data = response.get_json()
    assert 'code' in data
    assert 'error' in data


# ===== Invalid Credentials (401 Unauthorized) =====

def test_login_email_not_found(client):
    """Test login with non-existent email returns 401 with INVALID_CREDENTIALS code (FR-15)."""
    request_data = {
        "email": "nonexistent@example.com",
        "password": "Password123"
    }

    response = client.post('/api/login', json=request_data)

    assert response.status_code == 401
    data = response.get_json()
    assert data['code'] == "INVALID_CREDENTIALS"
    assert data['error'] == "Invalid email or password"


def test_login_incorrect_password(client, registered_user):
    """Test login with incorrect password returns 401 with INVALID_CREDENTIALS code (FR-15)."""
    request_data = {
        "email": registered_user['email'],
        "password": "WrongPassword123"
    }

    response = client.post('/api/login', json=request_data)

    assert response.status_code == 401
    data = response.get_json()
    assert data['code'] == "INVALID_CREDENTIALS"
    assert data['error'] == "Invalid email or password"


def test_login_error_message_same_for_email_and_password(client, registered_user):
    """Test error message is identical for email not found and password incorrect (no enumeration)."""
    # Test email not found
    request_data = {
        "email": "nonexistent@example.com",
        "password": "Password123"
    }
    response1 = client.post('/api/login', json=request_data)
    data1 = response1.get_json()

    # Test password incorrect
    request_data = {
        "email": registered_user['email'],
        "password": "WrongPassword123"
    }
    response2 = client.post('/api/login', json=request_data)
    data2 = response2.get_json()

    # Assert both return same error message (prevents username enumeration)
    assert response1.status_code == response2.status_code == 401
    assert data1['code'] == data2['code'] == "INVALID_CREDENTIALS"
    assert data1['error'] == data2['error'] == "Invalid email or password"


# ===== Response Format Verification =====

def test_login_response_structure(client, registered_user):
    """Test login response has exactly required fields (FR-16)."""
    request_data = {
        "email": registered_user['email'],
        "password": registered_user['password']
    }

    response = client.post('/api/login', json=request_data)

    assert response.status_code == 200
    data = response.get_json()

    # Verify exactly 4 fields in success response
    expected_fields = {'token', 'user_id', 'username', 'expires_at'}
    assert set(data.keys()) == expected_fields

    # Verify types
    assert isinstance(data['token'], str)
    assert isinstance(data['user_id'], int)
    assert isinstance(data['username'], str)
    assert isinstance(data['expires_at'], str)


def test_login_error_response_structure(client):
    """Test login error response has exactly error and code fields (FR-16)."""
    request_data = {
        "email": "nonexistent@example.com",
        "password": "Password123"
    }

    response = client.post('/api/login', json=request_data)

    assert response.status_code == 401
    data = response.get_json()

    # Verify exactly 2 fields in error response
    assert set(data.keys()) == {'error', 'code'}
    assert isinstance(data['error'], str)
    assert isinstance(data['code'], str)


def test_login_expires_at_iso8601_format(client, registered_user):
    """Test expires_at is ISO 8601 formatted timestamp string."""
    request_data = {
        "email": registered_user['email'],
        "password": registered_user['password']
    }

    response = client.post('/api/login', json=request_data)
    data = response.get_json()

    expires_at = data['expires_at']

    # Verify ISO 8601 format (with Z suffix)
    assert expires_at.endswith('Z')

    # Verify parseable as datetime
    # Format: "2026-08-23T15:30:00Z"
    datetime.fromisoformat(expires_at.replace('Z', '+00:00'))


# ===== JWT Token Security =====

def test_login_jwt_token_format(client, registered_user):
    """Test JWT token has correct format (3 base64url parts separated by dots)."""
    request_data = {
        "email": registered_user['email'],
        "password": registered_user['password']
    }

    response = client.post('/api/login', json=request_data)
    data = response.get_json()
    token = data['token']

    # Verify JWT format: header.payload.signature
    parts = token.split('.')
    assert len(parts) == 3
    assert all(len(part) > 0 for part in parts)


def test_login_jwt_token_signed_with_hs256(client, registered_user, jwt_secret_key):
    """Test JWT token is signed with HS256 algorithm."""
    request_data = {
        "email": registered_user['email'],
        "password": registered_user['password']
    }

    response = client.post('/api/login', json=request_data)
    data = response.get_json()
    token = data['token']

    # Decode header without verification
    header = jwt.get_unverified_header(token)
    assert header['alg'] == 'HS256'
    assert header['typ'] == 'JWT'


def test_login_jwt_token_invalid_signature_rejected(client, registered_user):
    """Test JWT token with tampered signature is rejected."""
    request_data = {
        "email": registered_user['email'],
        "password": registered_user['password']
    }

    response = client.post('/api/login', json=request_data)
    data = response.get_json()
    token = data['token']

    # Tamper with token signature
    parts = token.split('.')
    tampered_token = f"{parts[0]}.{parts[1]}.TAMPERED"

    # Try to decode with correct secret key (should fail)
    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(tampered_token, 'test-secret-key-minimum-32-characters-long', algorithms=['HS256'])


# ===== Multiple Logins =====

def test_login_multiple_times_generates_different_tokens(client, registered_user):
    """Test multiple logins generate different tokens (timestamps differ)."""
    request_data = {
        "email": registered_user['email'],
        "password": registered_user['password']
    }

    # Login twice
    response1 = client.post('/api/login', json=request_data)
    time.sleep(1.1)  # Sleep longer than 1 second to ensure different timestamps
    response2 = client.post('/api/login', json=request_data)

    data1 = response1.get_json()
    data2 = response2.get_json()

    # Tokens should be different (different issued_at timestamps)
    assert data1['token'] != data2['token']


# ===== Integration with Registration =====

def test_login_after_registration_flow(client):
    """Test complete registration + login flow."""
    # Step 1: Register user
    register_data = {
        "username": "newuser",
        "email": "newuser@example.com",
        "password": "NewPassword123"
    }
    register_response = client.post('/api/register', json=register_data)
    assert register_response.status_code == 201
    user_data = register_response.get_json()

    # Step 2: Login with registered credentials
    login_data = {
        "email": "newuser@example.com",
        "password": "NewPassword123"
    }
    login_response = client.post('/api/login', json=login_data)
    assert login_response.status_code == 200

    login_result = login_response.get_json()
    assert login_result['user_id'] == user_data['user_id']
    assert login_result['username'] == user_data['username']
    assert 'token' in login_result
