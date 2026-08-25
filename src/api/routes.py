"""
API routes for User Registration and Login.

This module implements Flask blueprints for /api/register and /api/login endpoints
per architecture Section 3.2.1 (API Layer) and Section 5 (API Specifications).

Architecture Reference:
    - Section 3.2.1: API Layer
    - Section 5.1: POST /api/register
    - Section 5.2: POST /api/login

Requirements:
    - FR-1: Registration endpoint accepting username, email, password
    - FR-10: Login endpoint accepting email, password
    - NFR-4: JSON format for requests and responses
    - NFR-5: REST conventions
"""

import logging
from flask import Blueprint, request, jsonify, current_app
from src.services.registration_service import RegistrationService
from src.services.authentication_service import AuthenticationService
from src.exceptions import MissingFieldError

# Configure logging
logger = logging.getLogger(__name__)

# Create API blueprint
api_blueprint = Blueprint('api', __name__, url_prefix='/api')


@api_blueprint.route('/register', methods=['POST'])
def register():
    """
    Register a new user.

    Endpoint: POST /api/register

    Request Body (JSON):
        {
            "username": "johndoe",
            "email": "john@example.com",
            "password": "SecurePass123"
        }

    Success Response (201 Created):
        {
            "user_id": 123,
            "username": "johndoe",
            "email": "john@example.com",
            "created_at": "2026-08-23T14:30:00Z"
        }

    Error Responses:
        400 MISSING_FIELD: Required field missing
        400 INVALID_USERNAME: Username validation fails
        400 INVALID_EMAIL: Email validation fails
        400 INVALID_PASSWORD: Password validation fails
        409 USERNAME_EXISTS: Username already taken
        409 EMAIL_EXISTS: Email already registered
        503 DATABASE_ERROR: Database temporarily unavailable

    Architecture Reference: Section 5.1 (POST /api/register)
    Requirements: FR-1, FR-6, FR-7, FR-17, NFR-4, NFR-5

    Returns:
        tuple: (JSON response, HTTP status code)
    """
    # Parse JSON request body
    data = request.get_json()
    if data is None:
        logger.warning("Registration request missing JSON body")
        raise MissingFieldError()

    # Extract fields from request
    username = data.get('username', '')
    email = data.get('email', '')
    password = data.get('password', '')

    logger.info(f"Registration request received for username: {username}")

    # Call RegistrationService to handle business logic
    # Note: Service will raise appropriate exceptions if validation fails,
    # which will be caught by error handlers and converted to JSON responses
    db_path = current_app.config['DATABASE_PATH']
    registration_service = RegistrationService(db_path=db_path)
    user = registration_service.register_user(username, email, password)

    # Format success response per architecture Section 5.1
    response = {
        "user_id": user.id,
        "username": user.username,
        "email": user.email,
        "created_at": user.created_at.isoformat() + 'Z'  # ISO 8601 format with Z suffix
    }

    logger.info(f"Registration successful for user_id: {user.id}")
    return jsonify(response), 201


@api_blueprint.route('/login', methods=['POST'])
def login():
    """
    Authenticate a user and return JWT token.

    Endpoint: POST /api/login

    Request Body (JSON):
        {
            "email": "john@example.com",
            "password": "SecurePass123"
        }

    Success Response (200 OK):
        {
            "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            "user_id": 123,
            "username": "johndoe",
            "expires_at": "2026-08-23T15:30:00Z"
        }

    Error Responses:
        400 MISSING_FIELD: Required field missing
        401 INVALID_CREDENTIALS: Email not found or password incorrect
        503 DATABASE_ERROR: Database temporarily unavailable

    Architecture Reference: Section 5.2 (POST /api/login)
    Requirements: FR-10, FR-15, NFR-4, NFR-5

    Returns:
        tuple: (JSON response, HTTP status code)
    """
    # Parse JSON request body
    data = request.get_json()
    if data is None:
        logger.warning("Login request missing JSON body")
        raise MissingFieldError()

    # Extract fields from request
    email = data.get('email', '')
    password = data.get('password', '')

    logger.info(f"Login request received for email: {email}")

    # Call AuthenticationService to handle business logic
    # Note: Service will raise appropriate exceptions if authentication fails,
    # which will be caught by error handlers and converted to JSON responses
    db_path = current_app.config['DATABASE_PATH']
    from src.repositories.user_repository import UserRepository
    user_repository = UserRepository(db_path=db_path)
    authentication_service = AuthenticationService(user_repository=user_repository)
    auth_response = authentication_service.authenticate(email, password)

    # Format success response per architecture Section 5.2
    # auth_response already contains: token, user_id, username, expires_at
    response = {
        "token": auth_response['token'],
        "user_id": auth_response['user_id'],
        "username": auth_response['username'],
        "expires_at": auth_response['expires_at']
    }

    logger.info(f"Login successful for user_id: {auth_response['user_id']}")
    return jsonify(response), 200
