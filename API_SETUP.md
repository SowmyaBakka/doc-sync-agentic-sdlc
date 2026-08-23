# User Registration and Login API - Setup Guide

## Overview

This is the implementation of SCRUM-10: User Registration and Login API with JWT authentication.

## Features

- User registration with username, email, and password
- Secure password hashing using bcrypt
- JWT token-based authentication
- Input validation for username, email, and password
- Duplicate email/username detection

## Prerequisites

- Python 3.11 or higher
- pip package manager

## Installation

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Configure environment variables:
   ```bash
   cp .env.example .env
   ```
   
3. Edit `.env` and set your `JWT_SECRET_KEY` (minimum 32 characters):
   ```bash
   # Generate a secure key:
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

## Running the Application

Development server:
```bash
python run.py
```

The API will be available at `http://localhost:5000`

## Running Tests

```bash
pytest
```

For test coverage:
```bash
pytest --cov=src tests/
```

## API Endpoints

- `POST /api/register` - Register a new user
- `POST /api/login` - Authenticate and receive JWT token

See `docs/architecture.md` Section 5 for detailed API specifications.

## Project Structure

```
src/
  api/          - Flask routes and error handlers
  services/     - Business logic (registration, authentication)
  repositories/ - Data access layer
  models/       - Data structures and models
  utils/        - Utilities (validation, hashing, JWT)
  config/       - Configuration management
tests/
  unit/         - Unit tests
  integration/  - Integration tests
```

## Security

- Passwords are hashed using bcrypt with configurable work factor (default: 12)
- JWT tokens expire after 1 hour
- All sensitive configuration stored in environment variables
- SQL injection prevention through parameterized queries
- Username restricted to ASCII alphanumeric + underscore (prevents unicode attacks)

## Environment Variables

See `.env.example` for all configuration options:

- `JWT_SECRET_KEY` (required) - Secret key for JWT signing, minimum 32 characters
- `JWT_EXPIRATION_HOURS` (optional, default: 1) - Token expiration time
- `BCRYPT_WORK_FACTOR` (optional, default: 12) - bcrypt hashing rounds (10-14)
- `DATABASE_PATH` (optional, default: ./app.db) - SQLite database file path
- `FLASK_ENV` (optional, default: production) - Flask environment

## Architecture

See `docs/architecture.md` for complete architectural specifications including:
- Component responsibilities
- Data model and database schema
- Security architecture
- Error handling strategy
- Deployment architecture
