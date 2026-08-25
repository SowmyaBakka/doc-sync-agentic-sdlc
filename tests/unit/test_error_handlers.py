"""
Unit tests for error handling middleware.

Tests verify that error handlers correctly map exceptions to JSON responses
with appropriate HTTP status codes and error codes per FR-16 and FR-17.

Requirements Coverage:
    FR-16: Error response format {"error": "message", "code": "CODE"}
    FR-17: Validation error codes and messages

Architecture Reference: Section 10 (Error Handling Strategy)
"""

import pytest
from flask import Flask, jsonify
from werkzeug.exceptions import NotFound, MethodNotAllowed, BadRequest
from src.api.error_handlers import register_error_handlers
from src.exceptions import (
    AppException,
    ValidationError,
    MissingFieldError,
    InvalidUsernameError,
    InvalidEmailError,
    InvalidPasswordError,
    UsernameExistsError,
    EmailExistsError,
    InvalidCredentialsError,
    DatabaseUnavailableError,
    InternalError
)


@pytest.fixture
def app():
    """Create Flask app with error handlers registered."""
    app = Flask(__name__)
    app.config['TESTING'] = True
    register_error_handlers(app)
    return app


@pytest.fixture
def client(app):
    """Create Flask test client."""
    return app.test_client()


# ===== AppException Handler Tests =====

def test_handle_missing_field_error(app, client):
    """Test MissingFieldError returns 400 with MISSING_FIELD code."""
    @app.route('/test-missing-field')
    def test_route():
        raise MissingFieldError("username")

    response = client.get('/test-missing-field')
    assert response.status_code == 400

    data = response.get_json()
    assert data['error'] == "Missing required field: username"
    assert data['code'] == "MISSING_FIELD"


def test_handle_invalid_username_error(app, client):
    """Test InvalidUsernameError returns 400 with INVALID_USERNAME code."""
    @app.route('/test-invalid-username')
    def test_route():
        raise InvalidUsernameError()

    response = client.get('/test-invalid-username')
    assert response.status_code == 400

    data = response.get_json()
    assert data['error'] == "Username must be 3-20 alphanumeric characters or underscores"
    assert data['code'] == "INVALID_USERNAME"


def test_handle_invalid_email_error(app, client):
    """Test InvalidEmailError returns 400 with INVALID_EMAIL code."""
    @app.route('/test-invalid-email')
    def test_route():
        raise InvalidEmailError()

    response = client.get('/test-invalid-email')
    assert response.status_code == 400

    data = response.get_json()
    assert data['error'] == "Invalid email format"
    assert data['code'] == "INVALID_EMAIL"


def test_handle_invalid_password_error(app, client):
    """Test InvalidPasswordError returns 400 with INVALID_PASSWORD code."""
    @app.route('/test-invalid-password')
    def test_route():
        raise InvalidPasswordError()

    response = client.get('/test-invalid-password')
    assert response.status_code == 400

    data = response.get_json()
    assert data['error'] == "Password must be at least 8 characters with one letter and one number"
    assert data['code'] == "INVALID_PASSWORD"


def test_handle_username_exists_error(app, client):
    """Test UsernameExistsError returns 409 with USERNAME_EXISTS code."""
    @app.route('/test-username-exists')
    def test_route():
        raise UsernameExistsError()

    response = client.get('/test-username-exists')
    assert response.status_code == 409

    data = response.get_json()
    assert data['error'] == "Username already exists"
    assert data['code'] == "USERNAME_EXISTS"


def test_handle_email_exists_error(app, client):
    """Test EmailExistsError returns 409 with EMAIL_EXISTS code."""
    @app.route('/test-email-exists')
    def test_route():
        raise EmailExistsError()

    response = client.get('/test-email-exists')
    assert response.status_code == 409

    data = response.get_json()
    assert data['error'] == "Email already registered"
    assert data['code'] == "EMAIL_EXISTS"


def test_handle_invalid_credentials_error(app, client):
    """Test InvalidCredentialsError returns 401 with INVALID_CREDENTIALS code."""
    @app.route('/test-invalid-credentials')
    def test_route():
        raise InvalidCredentialsError()

    response = client.get('/test-invalid-credentials')
    assert response.status_code == 401

    data = response.get_json()
    assert data['error'] == "Invalid email or password"
    assert data['code'] == "INVALID_CREDENTIALS"


def test_handle_database_unavailable_error(app, client):
    """Test DatabaseUnavailableError returns 503 with DATABASE_ERROR code."""
    @app.route('/test-database-unavailable')
    def test_route():
        raise DatabaseUnavailableError()

    response = client.get('/test-database-unavailable')
    assert response.status_code == 503

    data = response.get_json()
    assert data['error'] == "Database is temporarily unavailable. Please try again."
    assert data['code'] == "DATABASE_ERROR"


def test_handle_internal_error(app, client):
    """Test InternalError returns 500 with INTERNAL_ERROR code."""
    @app.route('/test-internal-error')
    def test_route():
        raise InternalError()

    response = client.get('/test-internal-error')
    assert response.status_code == 500

    data = response.get_json()
    assert data['error'] == "An internal error occurred"
    assert data['code'] == "INTERNAL_ERROR"


# ===== HTTPException Handler Tests =====

def test_handle_404_not_found(client):
    """Test 404 Not Found returns standardized JSON format."""
    response = client.get('/nonexistent-route')
    assert response.status_code == 404

    data = response.get_json()
    assert 'error' in data
    assert data['code'] == "NOT_FOUND"


def test_handle_405_method_not_allowed(app, client):
    """Test 405 Method Not Allowed returns standardized JSON format."""
    @app.route('/test-post-only', methods=['POST'])
    def test_route():
        return jsonify({"success": True})

    # Try GET on POST-only route
    response = client.get('/test-post-only')
    assert response.status_code == 405

    data = response.get_json()
    assert 'error' in data
    assert data['code'] == "METHOD_NOT_ALLOWED"


# ===== Generic Exception Handler Tests =====

def test_handle_generic_exception(app, client):
    """Test generic Exception returns 500 with INTERNAL_ERROR code."""
    @app.route('/test-generic-exception')
    def test_route():
        raise ValueError("Something went wrong")

    response = client.get('/test-generic-exception')
    assert response.status_code == 500

    data = response.get_json()
    assert data['error'] == "An internal error occurred"
    assert data['code'] == "INTERNAL_ERROR"
    # Verify exception details are NOT exposed in response (security)
    assert "ValueError" not in data['error']
    assert "Something went wrong" not in data['error']


def test_handle_runtime_error(app, client):
    """Test RuntimeError returns 500 with generic INTERNAL_ERROR."""
    @app.route('/test-runtime-error')
    def test_route():
        raise RuntimeError("Unexpected runtime error")

    response = client.get('/test-runtime-error')
    assert response.status_code == 500

    data = response.get_json()
    assert data['error'] == "An internal error occurred"
    assert data['code'] == "INTERNAL_ERROR"


# ===== JSON Response Format Tests =====

def test_error_response_format_validation(app, client):
    """Test all error responses have exactly 'error' and 'code' fields."""
    @app.route('/test-format')
    def test_route():
        raise InvalidUsernameError()

    response = client.get('/test-format')
    data = response.get_json()

    # Verify exactly two fields: error and code
    assert len(data) == 2
    assert 'error' in data
    assert 'code' in data
    assert isinstance(data['error'], str)
    assert isinstance(data['code'], str)


def test_error_response_json_content_type(app, client):
    """Test error responses have application/json Content-Type."""
    @app.route('/test-content-type')
    def test_route():
        raise ValidationError("Test error", "TEST_ERROR")

    response = client.get('/test-content-type')
    assert response.content_type == 'application/json'


# ===== Custom Error Message Tests =====

def test_custom_error_messages(app, client):
    """Test custom error messages are preserved in responses."""
    @app.route('/test-custom-message')
    def test_route():
        raise InvalidUsernameError("Custom validation message")

    response = client.get('/test-custom-message')
    data = response.get_json()

    assert data['error'] == "Custom validation message"
    assert data['code'] == "INVALID_USERNAME"


# ===== Stack Trace Security Tests =====

def test_stack_trace_not_exposed_in_500_errors(app, client):
    """Test stack traces are never exposed in 500 error responses."""
    @app.route('/test-stack-trace')
    def test_route():
        # Create a traceable error
        try:
            1 / 0
        except ZeroDivisionError:
            raise RuntimeError("Error with traceback")

    response = client.get('/test-stack-trace')
    data = response.get_json()

    # Verify no stack trace information in response
    assert "Traceback" not in str(data)
    assert "ZeroDivisionError" not in str(data)
    assert "1 / 0" not in str(data)
    assert data['error'] == "An internal error occurred"


# ===== Multiple Error Types Test =====

def test_multiple_validation_errors_sequence():
    """Test handling multiple different validation errors in sequence."""
    # Create fresh app for each error to avoid route registration issues
    validation_errors = [
        (InvalidUsernameError(), 400, "INVALID_USERNAME"),
        (InvalidEmailError(), 400, "INVALID_EMAIL"),
        (InvalidPasswordError(), 400, "INVALID_PASSWORD"),
        (MissingFieldError("email"), 400, "MISSING_FIELD")
    ]

    for idx, (error, expected_status, expected_code) in enumerate(validation_errors):
        app = Flask(__name__)
        app.config['TESTING'] = True
        register_error_handlers(app)
        client = app.test_client()

        @app.route(f'/test-sequence-{idx}')
        def test_route():
            raise error

        response = client.get(f'/test-sequence-{idx}')
        assert response.status_code == expected_status

        data = response.get_json()
        assert data['code'] == expected_code
