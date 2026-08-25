# Implementation Plan

**Story ID:** SCRUM-10  
**Title:** User Registration and Login API  
**Project:** My Software Team (SCRUM)  
**Date:** 2026-08-23  
**Status:** Implementation Planning Phase Complete  
**Architecture Version:** 1.1 (Post Design Review)

---

## Executive Summary

This implementation plan decomposes the approved architecture (v1.1) into 18 discrete, dependency-ordered tasks. Each task is sized for a single reviewable commit and includes clear acceptance criteria, test requirements, and traceability to functional requirements and architectural components.

**Implementation Approach:**
- Foundation-first: Database schema and models before business logic
- Security-critical components early: Password hashing and JWT generation before API endpoints
- Logical dependencies respected: Registration endpoint before login endpoint
- Parallel work enabled: Independent tasks clearly marked

**Total Estimated Effort:** 7 Small + 6 Medium + 5 Large = ~18 task units

---

## Task Breakdown

| Task ID | Description | Size | Requirements | Dependencies | Priority |
|---------|-------------|------|--------------|--------------|----------|
| TASK-1 | Project structure and dependencies | S | All (foundation) | None | P0 |
| TASK-2 | Database schema and initialization | M | FR-5, FR-9 | TASK-1 | P0 |
| TASK-3 | User model and data structures | S | FR-1, FR-10 | TASK-2 | P0 |
| TASK-4 | UserRepository implementation | M | FR-5, FR-6, FR-7 | TASK-3 | P0 |
| TASK-5 | Password hashing utilities | S | FR-8, FR-9, NFR-2 | TASK-1 | P0 |
| TASK-6 | JWT token generation utilities | M | FR-12, FR-13, FR-14, NFR-3 | TASK-1 | P0 |
| TASK-7 | Input validation utilities | M | FR-2, FR-3, FR-4 | TASK-1 | P1 |
| TASK-8 | Configuration management | S | Security best practices | TASK-1 | P0 |
| TASK-9 | Custom exception classes | S | FR-16, FR-17 | TASK-1 | P1 |
| TASK-10 | RegistrationService implementation | L | FR-1, FR-2, FR-3, FR-4, FR-5, FR-6, FR-7, FR-8, FR-9, FR-17 | TASK-4, TASK-5, TASK-7, TASK-9 | P1 |
| TASK-11 | AuthenticationService implementation | L | FR-10, FR-11, FR-12, FR-13, FR-14, FR-15 | TASK-4, TASK-5, TASK-6, TASK-9 | P1 |
| TASK-12 | Flask application factory and initialization | M | NFR-4, NFR-5 | TASK-2, TASK-8 | P1 |
| TASK-13 | Error handling middleware | M | FR-16, FR-17 | TASK-9, TASK-12 | P1 |
| TASK-14 | Registration API endpoint | L | FR-1, FR-6, FR-7, FR-17, NFR-4, NFR-5 | TASK-10, TASK-12, TASK-13 | P2 |
| TASK-15 | Login API endpoint | L | FR-10, FR-15, NFR-4, NFR-5 | TASK-11, TASK-12, TASK-13 | P2 |
| TASK-16 | Integration tests for registration flow | L | FR-1 through FR-9, FR-17 | TASK-14 | P2 |
| TASK-17 | Integration tests for login flow | M | FR-10 through FR-15 | TASK-15 | P2 |
| TASK-18 | Deployment configuration and documentation | S | NFR-1 | TASK-14, TASK-15 | P3 |

**Priority Levels:**
- **P0 (Critical Path):** Foundation components required by all downstream work
- **P1 (High):** Core business logic and infrastructure
- **P2 (Medium):** API layer and integration tests
- **P3 (Low):** Deployment and documentation finalization

---

## Detailed Task Specifications

### TASK-1: Project structure and dependencies
**Size:** Small  
**Requirements:** All (foundation)  
**Dependencies:** None  
**Blocks:** TASK-2, TASK-5, TASK-6, TASK-7, TASK-8, TASK-9

**Description:**
Initialize Python project structure with all required dependencies and tooling.

**Implementation Details:**
- Create directory structure:
  ```
  src/
    api/          (Flask routes)
    services/     (business logic)
    repositories/ (data access)
    models/       (data structures)
    utils/        (validation, hashing, JWT)
    config/       (configuration management)
  tests/
    unit/
    integration/
  ```
- Create `requirements.txt` with dependencies:
  - Flask==3.0.0
  - bcrypt==4.1.1
  - PyJWT==2.8.0
  - email-validator==2.1.0
  - python-dotenv==1.0.0
  - pytest==7.4.3
  - pytest-flask==1.3.0
- Create `.env.example` with required environment variables
- Create `.gitignore` excluding `.env`, `*.db`, `__pycache__/`
- Create `README.md` stub with setup instructions

**Acceptance Criteria:**
- [ ] Directory structure matches architecture (Section 3.1)
- [ ] All required dependencies installable via `pip install -r requirements.txt`
- [ ] `.env.example` documents all environment variables from architecture Section 9.1
- [ ] `.gitignore` excludes sensitive files

**Test Strategy:**
- Manual verification: `pip install -r requirements.txt` succeeds
- Manual verification: Import all required libraries in Python REPL

---

### TASK-2: Database schema and initialization
**Size:** Medium  
**Requirements:** FR-5, FR-9  
**Architecture Components:** 3.2.5 Database Initialization Component, Section 4.1 Schema  
**Dependencies:** TASK-1  
**Blocks:** TASK-3, TASK-4, TASK-12

**Description:**
Implement database schema creation and automatic initialization logic per architecture Section 3.2.5 and 4.1.

**Implementation Details:**
- Create `src/database.py` with schema creation functions
- SQL schema from architecture Section 4.1:
  ```sql
  CREATE TABLE users (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      username TEXT UNIQUE NOT NULL COLLATE NOCASE,
      email TEXT UNIQUE NOT NULL COLLATE NOCASE,
      password_hash TEXT NOT NULL,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
  );
  CREATE INDEX idx_users_email ON users(email COLLATE NOCASE);
  CREATE INDEX idx_users_username ON users(username COLLATE NOCASE);
  ```
- Implement `initialize_database(db_path)` function:
  - Check if `users` table exists using `sqlite_master` query
  - If not exists, execute schema SQL in single transaction
  - If schema creation fails, raise exception with clear message
  - Log initialization success/failure to stdout
- Enable SQLite WAL mode for concurrency per architecture Section 8.2
- Implement connection context manager for safe connection handling

**Acceptance Criteria:**
- [ ] `initialize_database()` creates schema if tables don't exist
- [ ] `initialize_database()` is idempotent (safe to call multiple times)
- [ ] UNIQUE constraints enforced on username and email (COLLATE NOCASE)
- [ ] Indexes created on username and email columns
- [ ] WAL mode enabled on database connection
- [ ] Database initialization logged to stdout
- [ ] Fails fast with clear error if database path unwritable

**Test Strategy:**
- **Unit Tests:**
  - Test schema creation on new database file
  - Test idempotency (calling twice doesn't fail)
  - Test unique constraint enforcement (insert duplicate email/username fails)
  - Test case-insensitive uniqueness ("John@example.com" vs "john@example.com")
  - Test inaccessible database path raises clear exception
- **Coverage Target:** 100% of database initialization logic

---

### TASK-3: User model and data structures
**Size:** Small  
**Requirements:** FR-1, FR-10  
**Architecture Components:** Data structures for API responses  
**Dependencies:** TASK-2  
**Blocks:** TASK-4, TASK-10, TASK-11

**Description:**
Define data classes for User entity and API request/response structures.

**Implementation Details:**
- Create `src/models/user.py` with data classes:
  - `User`: Represents database user record (id, username, email, password_hash, created_at)
  - `RegistrationRequest`: username, email, password (input validation in separate task)
  - `RegistrationResponse`: user_id, username, email, created_at
  - `LoginRequest`: email, password
  - `LoginResponse`: token, user_id, username, expires_at
- Use Python `dataclasses` or `typing.NamedTuple` for immutability
- Implement `to_dict()` methods for JSON serialization

**Acceptance Criteria:**
- [ ] User dataclass includes all fields from database schema
- [ ] Request/response classes match API specifications (Sections 5.1, 5.2)
- [ ] All classes JSON-serializable
- [ ] Timestamps represented as datetime objects

**Test Strategy:**
- **Unit Tests:**
  - Test User instantiation with all fields
  - Test request/response dataclass instantiation
  - Test `to_dict()` JSON serialization produces correct structure
  - Test datetime field handling
- **Coverage Target:** 100% of model classes

---

### TASK-4: UserRepository implementation
**Size:** Medium  
**Requirements:** FR-5, FR-6, FR-7  
**Architecture Components:** 3.2.3 Repository Layer  
**Dependencies:** TASK-3  
**Blocks:** TASK-10, TASK-11

**Description:**
Implement UserRepository with all database access methods and UNIQUE constraint error mapping per architecture Sections 3.2.3 and 7.1.

**Implementation Details:**
- Create `src/repositories/user_repository.py`
- Implement methods:
  - `create_user(username, email, password_hash) -> User`: Insert new user, map UNIQUE constraint violations to custom exceptions
  - `find_by_email(email) -> User | None`: Case-insensitive email lookup
  - `find_by_username(username) -> User | None`: Case-insensitive username lookup
  - `email_exists(email) -> bool`: Check email existence (fast-path validation)
  - `username_exists(username) -> bool`: Check username existence (fast-path validation)
- **Critical: Race Condition Handling (BLOCKER-2 resolution):**
  - Catch SQLite `UNIQUE constraint failed: users.username` → raise `UsernameExistsError`
  - Catch SQLite `UNIQUE constraint failed: users.email` → raise `EmailExistsError`
  - Catch `SQLITE_BUSY` → raise `DatabaseUnavailableError`
- All queries use parameterized statements (SQL injection prevention)
- Email normalization: Convert email to lowercase before storage and lookup
- Use connection context managers for safety

**Acceptance Criteria:**
- [ ] `create_user()` inserts user and returns User object with generated ID
- [ ] `create_user()` raises `UsernameExistsError` if username duplicate (case-insensitive)
- [ ] `create_user()` raises `EmailExistsError` if email duplicate (case-insensitive)
- [ ] `create_user()` raises `DatabaseUnavailableError` on SQLITE_BUSY
- [ ] `find_by_email()` case-insensitive ("John@Example.com" finds "john@example.com")
- [ ] `find_by_username()` case-insensitive
- [ ] `email_exists()` and `username_exists()` return boolean correctly
- [ ] All queries use parameterized statements (no string concatenation)

**Test Strategy:**
- **Unit Tests (with in-memory SQLite):**
  - Test successful user creation
  - Test duplicate username constraint raises UsernameExistsError
  - Test duplicate email constraint raises EmailExistsError
  - Test case-insensitive email lookup ("john@example.com" vs "JOHN@EXAMPLE.COM")
  - Test case-insensitive username lookup
  - Test `find_by_email()` returns None for non-existent email
  - Test email normalization (uppercase stored as lowercase)
  - Test race condition: Two concurrent `create_user()` with same email (mock UNIQUE constraint failure)
- **Coverage Target:** 100% of repository methods

---

### TASK-5: Password hashing utilities
**Size:** Small  
**Requirements:** FR-8, FR-9, NFR-2  
**Architecture Components:** 6.1 Password Security  
**Dependencies:** TASK-1  
**Blocks:** TASK-10, TASK-11

**Description:**
Implement bcrypt password hashing and verification utilities per architecture Section 6.1.

**Implementation Details:**
- Create `src/utils/password.py`
- Implement functions:
  - `hash_password(plaintext: str) -> str`: Hash password with bcrypt, work factor from config (default 12)
  - `verify_password(plaintext: str, hash: str) -> bool`: Verify password using `bcrypt.checkpw()` constant-time comparison
- Work factor configurable via `BCRYPT_WORK_FACTOR` environment variable (10-14 range)
- Never log plaintext passwords
- Handle bcrypt exceptions (corrupted hash) gracefully

**Acceptance Criteria:**
- [ ] `hash_password()` returns bcrypt hash string (60 characters)
- [ ] `hash_password()` produces different hashes for same password (salt randomness)
- [ ] `verify_password()` returns True for correct password
- [ ] `verify_password()` returns False for incorrect password
- [ ] `verify_password()` returns False (doesn't raise exception) for corrupted hash
- [ ] Work factor configurable via environment variable (10-14 range validated)
- [ ] No plaintext passwords logged

**Test Strategy:**
- **Unit Tests:**
  - Test hash generation produces 60-character string
  - Test hash uniqueness (hash same password twice, hashes differ)
  - Test successful password verification
  - Test failed password verification (wrong password)
  - Test verification with corrupted hash (simulate malformed hash string)
  - Test configurable work factor (set env var, verify bcrypt rounds)
- **Security Tests:**
  - Verify bcrypt salt is random (hash "password123" 10 times, all hashes unique)
  - Verify no plaintext in logs (mock logging, assert password never appears)
- **Coverage Target:** 100%

---

### TASK-6: JWT token generation utilities
**Size:** Medium  
**Requirements:** FR-12, FR-13, FR-14, NFR-3  
**Architecture Components:** 3.2.2 AuthenticationService, 4.2 JWT Structure, 6.2 JWT Security  
**Dependencies:** TASK-1  
**Blocks:** TASK-11

**Description:**
Implement JWT token generation with required claims per architecture Sections 4.2 and 6.2, including both custom and RFC 7519 standard claims (MAJOR-3 resolution).

**Implementation Details:**
- Create `src/utils/jwt_util.py`
- Implement function:
  - `generate_jwt(user_id: int, username: str, email: str) -> str`: Generate JWT with HS256 algorithm
- JWT payload includes (per architecture Section 4.2):
  - Application-specific fields: `user_id`, `username`, `email`, `issued_at`, `expires_at`
  - RFC 7519 standard claims: `iat`, `exp`
  - `issued_at` and `iat` both set to current UNIX timestamp
  - `expires_at` and `exp` both set to `issued_at + 3600` (1 hour)
- Secret key loaded from `JWT_SECRET_KEY` environment variable
- Algorithm: HS256
- Use PyJWT library for RFC 7519 compliance

**Acceptance Criteria:**
- [ ] `generate_jwt()` returns signed JWT string (3 base64url parts separated by dots)
- [ ] JWT payload contains all required fields: user_id, username, email, issued_at, expires_at, iat, exp
- [ ] Token expiration exactly 1 hour from issuance (FR-14)
- [ ] Token signed with HS256 algorithm
- [ ] Token verifiable with PyJWT using secret key
- [ ] `issued_at == iat` and `expires_at == exp` (UNIX timestamps)

**Test Strategy:**
- **Unit Tests:**
  - Test token generation produces valid JWT format (3 parts, base64url-encoded)
  - Test token payload contains all 7 required claims
  - Test token expiration timestamp is exactly 3600 seconds after issued_at
  - Test token signature valid (decode with PyJWT and secret key succeeds)
  - Test token signature invalid if secret key changed (decode fails)
  - Test `issued_at == iat` and `expires_at == exp`
  - Test user_id, username, email correctly embedded in payload
- **Security Tests:**
  - Test token cannot be decoded without correct secret key
  - Test token tampering detected (modify payload, signature verification fails)
- **Coverage Target:** 100%

---

### TASK-7: Input validation utilities
**Size:** Medium  
**Requirements:** FR-2, FR-3, FR-4  
**Architecture Components:** 6.3 Input Validation  
**Dependencies:** TASK-1  
**Blocks:** TASK-10

**Description:**
Implement input validation functions for username, email, and password per architecture Section 6.3 including empty string handling and ASCII-only username restriction (BLOCKER-3 resolution).

**Implementation Details:**
- Create `src/utils/validators.py`
- Implement functions:
  - `validate_username(username: str) -> tuple[bool, str | None]`: Returns (True, None) or (False, error_message)
    - Regex: `^[a-zA-Z0-9_]{3,20}$` (ASCII alphanumeric + underscore only)
    - Empty string treated as missing field (return False, "MISSING_FIELD")
  - `validate_email(email: str) -> tuple[bool, str | None]`:
    - Use `email-validator` library
    - Empty string treated as missing field
  - `validate_password(password: str) -> tuple[bool, str | None]`:
    - Length >= 8 characters
    - Contains at least one letter `[a-zA-Z]`
    - Contains at least one digit `[0-9]`
    - Empty string treated as missing field
- Return error messages matching architecture Section 5.1 error catalog

**Acceptance Criteria:**
- [ ] `validate_username()` accepts "user_123", "JohnDoe", "a1b2c3"
- [ ] `validate_username()` rejects "ab" (too short), "a"*21 (too long), "john-doe" (hyphen), "café" (non-ASCII)
- [ ] `validate_username()` treats empty string as MISSING_FIELD
- [ ] `validate_email()` accepts "user@example.com", "john.doe+test@domain.co.uk"
- [ ] `validate_email()` rejects "notanemail", "user@", "@example.com"
- [ ] `validate_email()` treats empty string as MISSING_FIELD
- [ ] `validate_password()` accepts "Password1", "abc12345", "SecurePass123"
- [ ] `validate_password()` rejects "short1" (too short), "noDigits", "12345678" (no letters)
- [ ] `validate_password()` treats empty string as MISSING_FIELD
- [ ] Error messages match architecture Section 5.1 catalog

**Test Strategy:**
- **Unit Tests:**
  - Test username validation: valid cases (3-20 chars, alphanumeric + underscore)
  - Test username validation: invalid cases (too short, too long, special chars, unicode)
  - Test email validation: valid cases (standard formats, plus-addressing, subdomains)
  - Test email validation: invalid cases (missing @, missing domain, malformed)
  - Test password validation: valid cases (8+ chars with letter and digit)
  - Test password validation: invalid cases (too short, no letters, no digits)
  - Test empty string handling for all validators (returns MISSING_FIELD)
- **Coverage Target:** 100%

---

### TASK-8: Configuration management
**Size:** Small  
**Requirements:** Security best practices  
**Architecture Components:** 9.1 Environment Variables, 9.2 Configuration Loading  
**Dependencies:** TASK-1  
**Blocks:** TASK-12

**Description:**
Implement configuration loading with environment variable validation per architecture Sections 9.1 and 9.2 (MAJOR-1 resolution).

**Implementation Details:**
- Create `src/config/config.py`
- Load environment variables using `python-dotenv`
- Implement `Config` class with properties:
  - `JWT_SECRET_KEY`: Required, min 32 characters (fail if missing or too short)
  - `JWT_EXPIRATION_HOURS`: Default 1, validate == 1 (constraint per FR-14, warn if changed)
  - `BCRYPT_WORK_FACTOR`: Default 12, validate 10-14 range
  - `DATABASE_PATH`: Default "./app.db", validate directory writable
  - `FLASK_ENV`: Default "production", validate enum (development/production)
- Implement `validate_config()` function:
  - Check all required variables present
  - Validate ranges and constraints
  - Fail fast with clear error messages if validation fails
- Log configuration warnings (e.g., JWT_EXPIRATION_HOURS != 1)

**Acceptance Criteria:**
- [ ] `Config` class loads all environment variables from `.env` file
- [ ] Validation fails if `JWT_SECRET_KEY` missing or < 32 characters
- [ ] Validation fails if `BCRYPT_WORK_FACTOR` outside 10-14 range
- [ ] Validation warns if `JWT_EXPIRATION_HOURS` != 1
- [ ] Validation fails if `DATABASE_PATH` directory unwritable
- [ ] Clear error messages for all validation failures
- [ ] Configuration loaded and validated at application startup

**Test Strategy:**
- **Unit Tests:**
  - Test config loading with valid `.env` file
  - Test validation failure for missing `JWT_SECRET_KEY`
  - Test validation failure for short `JWT_SECRET_KEY` (< 32 chars)
  - Test validation failure for invalid `BCRYPT_WORK_FACTOR` (9, 15)
  - Test validation warning for `JWT_EXPIRATION_HOURS != 1`
  - Test validation failure for unwritable `DATABASE_PATH`
  - Test default values applied when optional vars missing
- **Coverage Target:** 100%

---

### TASK-9: Custom exception classes
**Size:** Small  
**Requirements:** FR-16, FR-17  
**Architecture Components:** 10.2 Error Code Catalog  
**Dependencies:** TASK-1  
**Blocks:** TASK-10, TASK-11, TASK-13

**Description:**
Define custom exception classes for all error scenarios per architecture Section 10.2.

**Implementation Details:**
- Create `src/exceptions.py`
- Define exception classes (all inherit from base `AppException`):
  - `ValidationError`: Base for validation failures
    - `MissingFieldError`: HTTP 400, code "MISSING_FIELD"
    - `InvalidUsernameError`: HTTP 400, code "INVALID_USERNAME"
    - `InvalidEmailError`: HTTP 400, code "INVALID_EMAIL"
    - `InvalidPasswordError`: HTTP 400, code "INVALID_PASSWORD"
  - `ConflictError`: Base for uniqueness violations
    - `UsernameExistsError`: HTTP 409, code "USERNAME_EXISTS"
    - `EmailExistsError`: HTTP 409, code "EMAIL_EXISTS"
  - `AuthenticationError`:
    - `InvalidCredentialsError`: HTTP 401, code "INVALID_CREDENTIALS"
  - `DatabaseError`:
    - `DatabaseUnavailableError`: HTTP 503, code "DATABASE_ERROR"
  - `InternalError`: HTTP 500, code "INTERNAL_ERROR"
- Each exception stores `http_status`, `error_code`, and `message`

**Acceptance Criteria:**
- [ ] All exception classes defined per architecture Section 10.2 error catalog
- [ ] Each exception includes http_status, error_code, message attributes
- [ ] Exception hierarchy logical (validation errors grouped, conflict errors grouped)
- [ ] Error codes match architecture specification exactly

**Test Strategy:**
- **Unit Tests:**
  - Test exception instantiation with message
  - Test exception attributes (http_status, error_code, message)
  - Test exception inheritance hierarchy
- **Coverage Target:** 100%

---

### TASK-10: RegistrationService implementation
**Size:** Large  
**Requirements:** FR-1, FR-2, FR-3, FR-4, FR-5, FR-6, FR-7, FR-8, FR-9, FR-17  
**Architecture Components:** 3.2.2 RegistrationService, 7.1 Registration Flow  
**Dependencies:** TASK-4 (repository), TASK-5 (hashing), TASK-7 (validation), TASK-9 (exceptions)  
**Blocks:** TASK-14

**Description:**
Implement RegistrationService with full validation, hashing, and uniqueness enforcement per architecture Sections 3.2.2 and 7.1.

**Implementation Details:**
- Create `src/services/registration_service.py`
- Implement `RegistrationService` class with method:
  - `register_user(username: str, email: str, password: str) -> User`:
    1. Validate username format (raise InvalidUsernameError if invalid, MissingFieldError if empty)
    2. Validate email format (raise InvalidEmailError if invalid, MissingFieldError if empty)
    3. Validate password complexity (raise InvalidPasswordError if invalid, MissingFieldError if empty)
    4. Check username existence via repository (raise UsernameExistsError if exists) - fast-path
    5. Check email existence via repository (raise EmailExistsError if exists) - fast-path
    6. Hash password with bcrypt (discard plaintext immediately)
    7. Create user via repository (catches and re-raises constraint violations from race conditions)
    8. Return User object
- Never log plaintext passwords
- Email normalized to lowercase before repository calls

**Acceptance Criteria:**
- [ ] `register_user()` validates all inputs before database access
- [ ] `register_user()` raises appropriate exceptions for validation failures (matches Section 5.1 error catalog)
- [ ] `register_user()` raises UsernameExistsError if username taken (fast-path or constraint)
- [ ] `register_user()` raises EmailExistsError if email registered (fast-path or constraint)
- [ ] `register_user()` hashes password with bcrypt before storage
- [ ] `register_user()` returns User object on success
- [ ] Plaintext password never stored or logged
- [ ] Empty strings treated as missing fields

**Test Strategy:**
- **Unit Tests (mock repository and hashing):**
  - Test successful registration flow (all validations pass, user created)
  - Test username validation failures (too short, too long, invalid chars, empty)
  - Test email validation failures (invalid format, empty)
  - Test password validation failures (too short, no letters, no digits, empty)
  - Test username exists error (repository returns True from username_exists)
  - Test email exists error (repository returns True from email_exists)
  - Test password hashing called before repository create_user
  - Test race condition handling (repository create_user raises constraint violation, exception re-raised)
  - Test email normalization (uppercase email normalized to lowercase)
- **Security Tests:**
  - Mock logger, verify plaintext password never logged
  - Verify bcrypt hash passed to repository, not plaintext
- **Coverage Target:** 100%

---

### TASK-11: AuthenticationService implementation
**Size:** Large  
**Requirements:** FR-10, FR-11, FR-12, FR-13, FR-14, FR-15  
**Architecture Components:** 3.2.2 AuthenticationService, 7.2 Login Flow  
**Dependencies:** TASK-4 (repository), TASK-5 (hashing), TASK-6 (JWT), TASK-9 (exceptions)  
**Blocks:** TASK-15

**Description:**
Implement AuthenticationService with password verification and JWT generation per architecture Sections 3.2.2 and 7.2.

**Implementation Details:**
- Create `src/services/authentication_service.py`
- Implement `AuthenticationService` class with method:
  - `authenticate(email: str, password: str) -> dict`:
    1. Validate email and password not empty (raise MissingFieldError if empty)
    2. Normalize email to lowercase
    3. Find user by email via repository (returns None if not found)
    4. If user not found, raise InvalidCredentialsError ("Invalid email or password")
    5. Verify password against stored bcrypt hash using `verify_password()`
    6. If password incorrect, raise InvalidCredentialsError ("Invalid email or password")
    7. Generate JWT token with user_id, username, email
    8. Calculate expires_at timestamp (issued_at + 3600 seconds)
    9. Return dict: `{token, user_id, username, expires_at}` (matches Section 5.2 response)
- Combined error message prevents username enumeration (Section 6.3 security)
- Handle bcrypt verification exceptions (treat as invalid credentials)

**Acceptance Criteria:**
- [ ] `authenticate()` returns token response on successful login
- [ ] `authenticate()` raises InvalidCredentialsError if email not found
- [ ] `authenticate()` raises InvalidCredentialsError if password incorrect
- [ ] `authenticate()` raises MissingFieldError if email or password empty
- [ ] Combined error message "Invalid email or password" for both scenarios (no enumeration)
- [ ] JWT token generated with all required claims (FR-13)
- [ ] Token expiration exactly 1 hour (FR-14)
- [ ] Response format matches architecture Section 5.2
- [ ] Email lookup case-insensitive (normalized to lowercase)

**Test Strategy:**
- **Unit Tests (mock repository, hashing, JWT):**
  - Test successful authentication (email found, password correct, token returned)
  - Test email not found (raises InvalidCredentialsError)
  - Test password incorrect (raises InvalidCredentialsError)
  - Test empty email (raises MissingFieldError)
  - Test empty password (raises MissingFieldError)
  - Test email normalization (uppercase email finds user)
  - Test JWT generation called with correct parameters
  - Test response structure matches Section 5.2
  - Test expires_at timestamp calculation (current_time + 3600)
  - Test bcrypt exception handling (corrupted hash treated as invalid credentials)
- **Security Tests:**
  - Verify error message same for "email not found" and "password incorrect"
  - Verify email enumeration not possible via error messages
- **Coverage Target:** 100%

---

### TASK-12: Flask application factory and initialization
**Size:** Medium  
**Requirements:** NFR-4, NFR-5  
**Architecture Components:** 3.2.1 API Layer, 3.2.5 Database Initialization  
**Dependencies:** TASK-2 (database), TASK-8 (config)  
**Blocks:** TASK-13, TASK-14, TASK-15

**Description:**
Implement Flask application factory pattern with database initialization and configuration loading per architecture Sections 3.2.1 and 3.2.5.

**Implementation Details:**
- Create `src/app.py`
- Implement `create_app()` function:
  1. Load and validate configuration (calls `validate_config()`)
  2. Initialize Flask app
  3. Initialize database (calls `initialize_database()`)
  4. Register blueprints (routes added in later tasks)
  5. Return Flask app
- Database initialization runs before application accepts requests
- Fail fast with clear error if database initialization fails
- Log startup sequence to stdout

**Acceptance Criteria:**
- [ ] `create_app()` returns configured Flask application
- [ ] Configuration loaded and validated at startup
- [ ] Database schema initialized automatically if tables don't exist
- [ ] Application startup fails if configuration invalid
- [ ] Application startup fails if database initialization fails
- [ ] Startup sequence logged to stdout
- [ ] Blueprint registration ready (no-op if no routes yet)

**Test Strategy:**
- **Unit Tests:**
  - Test successful app creation with valid config and database
  - Test app creation fails if config validation fails
  - Test app creation fails if database initialization fails
  - Test database initialization called during startup
  - Test configuration loaded before database initialization
- **Integration Tests:**
  - Test app creation with real `.env` file and SQLite database
  - Test idempotency (create app twice with same database)
- **Coverage Target:** 100% of app factory logic

---

### TASK-13: Error handling middleware
**Size:** Medium  
**Requirements:** FR-16, FR-17  
**Architecture Components:** 10.1 Error Response Format, 10.3 Exception Handling Flow  
**Dependencies:** TASK-9 (exceptions), TASK-12 (Flask app)  
**Blocks:** TASK-14, TASK-15

**Description:**
Implement Flask error handlers to map exceptions to JSON error responses per architecture Sections 10.1 and 10.3.

**Implementation Details:**
- Create `src/api/error_handlers.py`
- Implement Flask error handlers using `@app.errorhandler()`:
  - Handle `AppException` and subclasses: Extract http_status, error_code, message, return JSON response per FR-16
  - Handle generic `Exception`: Log error, return HTTP 500 with INTERNAL_ERROR code
  - Handle Flask 400/404/405 exceptions: Return standardized JSON error format
- JSON response format: `{"error": "message", "code": "ERROR_CODE"}`
- Log 500-level errors with stack trace for debugging
- Never expose stack traces or sensitive data in error responses
- Register error handlers in `create_app()` function

**Acceptance Criteria:**
- [ ] All custom exceptions return JSON response with correct http_status and error_code
- [ ] Error response format matches `{"error": "message", "code": "CODE"}` exactly (FR-16)
- [ ] 500 Internal Errors logged with stack trace
- [ ] Stack traces never included in JSON responses (security)
- [ ] Flask 400/404/405 errors return standardized JSON format
- [ ] Error handlers registered in Flask app

**Test Strategy:**
- **Unit Tests:**
  - Test each exception type returns correct HTTP status and JSON format
  - Test ValidationError subclasses (400 status codes)
  - Test ConflictError subclasses (409 status codes)
  - Test AuthenticationError (401 status code)
  - Test DatabaseError (503 status code)
  - Test generic Exception returns 500 with INTERNAL_ERROR code
  - Test JSON response structure matches FR-16 format
  - Test stack traces not exposed in responses
- **Integration Tests:**
  - Test error handlers in Flask test client (trigger exceptions, verify responses)
- **Coverage Target:** 100%

---

### TASK-14: Registration API endpoint
**Size:** Large  
**Requirements:** FR-1, FR-6, FR-7, FR-17, NFR-4, NFR-5  
**Architecture Components:** 3.2.1 API Layer, 5.1 POST /api/register  
**Dependencies:** TASK-10 (RegistrationService), TASK-12 (Flask app), TASK-13 (error handlers)  
**Blocks:** TASK-16

**Description:**
Implement `/api/register` POST endpoint with request parsing, service orchestration, and response formatting per architecture Section 5.1.

**Implementation Details:**
- Create `src/api/routes.py` with Flask blueprint
- Implement `POST /api/register` route:
  1. Parse JSON request body
  2. Extract username, email, password fields
  3. Call `RegistrationService.register_user()`
  4. On success: Return 201 Created with RegistrationResponse JSON (user_id, username, email, created_at)
  5. On exception: Error handlers automatically return appropriate JSON error (400/409)
- Request validation delegated to RegistrationService (separation of concerns)
- Response format matches architecture Section 5.1
- Register blueprint in `create_app()`

**Acceptance Criteria:**
- [ ] `POST /api/register` accepts JSON request with username, email, password
- [ ] Successful registration returns 201 Created with user_id, username, email, created_at
- [ ] Missing fields return 400 with MISSING_FIELD code
- [ ] Invalid username returns 400 with INVALID_USERNAME code
- [ ] Invalid email returns 400 with INVALID_EMAIL code
- [ ] Invalid password returns 400 with INVALID_PASSWORD code
- [ ] Duplicate username returns 409 with USERNAME_EXISTS code
- [ ] Duplicate email returns 409 with EMAIL_EXISTS code
- [ ] Response format matches architecture Section 5.1 exactly
- [ ] Content-Type header is application/json

**Test Strategy:**
- **Integration Tests (Flask test client with real database):**
  - Test successful registration (valid inputs, 201 response, user in database)
  - Test missing username (400 MISSING_FIELD)
  - Test missing email (400 MISSING_FIELD)
  - Test missing password (400 MISSING_FIELD)
  - Test invalid username (too short, too long, special chars, unicode)
  - Test invalid email (malformed)
  - Test invalid password (too short, no letters, no digits)
  - Test duplicate username (register twice with same username, 409 second time)
  - Test duplicate email (register twice with same email, 409 second time)
  - Test case-insensitive uniqueness (register "John@Example.com", then "john@example.com" → 409)
  - Test response JSON structure matches Section 5.1
  - Test Content-Type header is application/json
- **Coverage Target:** 100% of route handler logic

---

### TASK-15: Login API endpoint
**Size:** Large  
**Requirements:** FR-10, FR-15, NFR-4, NFR-5  
**Architecture Components:** 3.2.1 API Layer, 5.2 POST /api/login  
**Dependencies:** TASK-11 (AuthenticationService), TASK-12 (Flask app), TASK-13 (error handlers)  
**Blocks:** TASK-17

**Description:**
Implement `/api/login` POST endpoint with authentication orchestration and token response per architecture Section 5.2.

**Implementation Details:**
- Add to `src/api/routes.py` blueprint
- Implement `POST /api/login` route:
  1. Parse JSON request body
  2. Extract email, password fields
  3. Call `AuthenticationService.authenticate()`
  4. On success: Return 200 OK with LoginResponse JSON (token, user_id, username, expires_at)
  5. On exception: Error handlers automatically return appropriate JSON error (400/401)
- Response format matches architecture Section 5.2
- expires_at returned as ISO 8601 timestamp string

**Acceptance Criteria:**
- [ ] `POST /api/login` accepts JSON request with email, password
- [ ] Successful login returns 200 OK with token, user_id, username, expires_at
- [ ] Missing email returns 400 with MISSING_FIELD code
- [ ] Missing password returns 400 with MISSING_FIELD code
- [ ] Invalid credentials (email not found) return 401 with INVALID_CREDENTIALS code
- [ ] Invalid credentials (password incorrect) return 401 with INVALID_CREDENTIALS code
- [ ] Error message "Invalid email or password" for both scenarios (no enumeration)
- [ ] Response format matches architecture Section 5.2 exactly
- [ ] expires_at is ISO 8601 formatted timestamp string
- [ ] Content-Type header is application/json

**Test Strategy:**
- **Integration Tests (Flask test client with real database):**
  - Test successful login (valid credentials, 200 response with token)
  - Test missing email (400 MISSING_FIELD)
  - Test missing password (400 MISSING_FIELD)
  - Test email not found (401 INVALID_CREDENTIALS)
  - Test password incorrect (401 INVALID_CREDENTIALS)
  - Test error message same for "email not found" and "password incorrect"
  - Test case-insensitive email login ("John@Example.com" logs in user registered as "john@example.com")
  - Test JWT token valid (decode token, verify claims)
  - Test expires_at timestamp is 1 hour from issued_at
  - Test response JSON structure matches Section 5.2
  - Test Content-Type header is application/json
- **Coverage Target:** 100% of route handler logic

---

### TASK-16: Integration tests for registration flow
**Size:** Large  
**Requirements:** FR-1 through FR-9, FR-17  
**Architecture Components:** Section 11.2 Integration Testing  
**Dependencies:** TASK-14  
**Blocks:** None

**Description:**
Comprehensive end-to-end integration tests for registration flow covering all requirements and edge cases.

**Implementation Details:**
- Create `tests/integration/test_registration_flow.py`
- Test scenarios:
  - **Happy Path:** Successful registration with valid inputs
  - **Validation Failures:** All invalid input combinations (username, email, password)
  - **Uniqueness Enforcement:** Duplicate username and email (case-insensitive)
  - **Race Conditions:** Concurrent registrations with same email (simulate with threads)
  - **Database Persistence:** Verify user stored correctly in database
  - **Password Security:** Verify bcrypt hash stored, plaintext not in database
  - **Response Format:** Verify JSON structure matches Section 5.1
  - **Error Format:** Verify error responses match FR-16 format
- Use Flask test client with real SQLite database (in-memory or temp file)
- Clean database between tests

**Acceptance Criteria:**
- [ ] All FR-1 through FR-9 requirements tested end-to-end
- [ ] Validation error scenarios tested (FR-2, FR-3, FR-4, FR-17)
- [ ] Uniqueness enforcement tested (FR-5, FR-6, FR-7)
- [ ] Password hashing verified (FR-8, FR-9)
- [ ] Race condition handling tested (BLOCKER-2 resolution)
- [ ] Case-insensitive uniqueness tested (BLOCKER-3 resolution)
- [ ] Response formats verified (FR-16)
- [ ] All tests pass

**Test Strategy:**
- **Integration Tests:**
  - 20+ test cases covering all requirements
  - Database state verified after each operation
  - Concurrent request simulation for race condition testing
- **Coverage Target:** All FR-1 through FR-9 requirements validated

---

### TASK-17: Integration tests for login flow
**Size:** Medium  
**Requirements:** FR-10 through FR-15  
**Architecture Components:** Section 11.2 Integration Testing  
**Dependencies:** TASK-15  
**Blocks:** None

**Description:**
Comprehensive end-to-end integration tests for login flow covering all authentication requirements.

**Implementation Details:**
- Create `tests/integration/test_login_flow.py`
- Test scenarios:
  - **Happy Path:** Successful login with valid credentials
  - **Invalid Credentials:** Email not found, password incorrect
  - **JWT Token Validation:** Decode token, verify claims structure (FR-13)
  - **Token Expiration:** Verify expires_at is exactly 1 hour from issued_at (FR-14)
  - **Case-Insensitive Email:** Login with different case from registration
  - **Error Messages:** Verify "Invalid email or password" for both scenarios (no enumeration)
  - **Response Format:** Verify JSON structure matches Section 5.2
  - **Error Format:** Verify error responses match FR-16 format
- Use Flask test client with real SQLite database
- Pre-populate test users for login tests

**Acceptance Criteria:**
- [ ] All FR-10 through FR-15 requirements tested end-to-end
- [ ] Authentication success and failure tested
- [ ] JWT token claims verified (FR-13)
- [ ] Token expiration verified (FR-14)
- [ ] 401 responses verified (FR-15)
- [ ] Case-insensitive email login tested
- [ ] Username enumeration prevention verified
- [ ] Response formats verified (FR-16)
- [ ] All tests pass

**Test Strategy:**
- **Integration Tests:**
  - 15+ test cases covering all authentication requirements
  - JWT token decoded and claims inspected
  - Timestamp calculations verified
- **Coverage Target:** All FR-10 through FR-15 requirements validated

---

### TASK-18: Deployment configuration and documentation
**Size:** Small  
**Requirements:** NFR-1  
**Architecture Components:** Section 8 Deployment Architecture  
**Dependencies:** TASK-14, TASK-15  
**Blocks:** None

**Description:**
Create deployment configuration and documentation for development and production environments per architecture Section 8.

**Implementation Details:**
- Create `run.py` entry point script for development server
- Create `gunicorn.conf.py` for production deployment (4 workers, WAL mode)
- Update `README.md` with:
  - Installation instructions (`pip install -r requirements.txt`)
  - Configuration setup (copy `.env.example` to `.env`, set JWT_SECRET_KEY)
  - Development server instructions (`python run.py`)
  - Production deployment instructions (Gunicorn)
  - API endpoint documentation (brief reference to architecture Section 5)
- Create `DEPLOYMENT.md` with:
  - Production deployment checklist
  - Environment variable requirements and validation
  - SQLite WAL mode configuration
  - Concurrency limits (50 concurrent requests target)
  - Startup validation sequence
- Create `.env.example` with all required variables and comments

**Acceptance Criteria:**
- [ ] `run.py` starts Flask development server on port 5000
- [ ] `gunicorn.conf.py` configures 4 workers per architecture Section 8.2
- [ ] `README.md` includes setup and running instructions
- [ ] `DEPLOYMENT.md` documents production deployment requirements
- [ ] `.env.example` documents all environment variables with comments
- [ ] SQLite WAL mode documented for production
- [ ] Concurrency limits documented (50 requests target)

**Test Strategy:**
- **Manual Testing:**
  - Verify development server starts with `python run.py`
  - Verify Gunicorn starts with config file
  - Verify documentation instructions complete and accurate
- **No Automated Tests:** Documentation task

---

## Implementation Order and Parallelization

### Phase 0: Foundation (Critical Path)
**Sequential Tasks:**
1. TASK-1 (project structure)
2. TASK-2 (database schema)
3. TASK-3 (models)

**Duration:** 1-2 days

---

### Phase 1: Core Infrastructure (Can Parallelize)
**Parallel Group A (Security):**
- TASK-5 (password hashing)
- TASK-6 (JWT generation)

**Parallel Group B (Validation & Config):**
- TASK-7 (input validation)
- TASK-8 (configuration)
- TASK-9 (exceptions)

**Sequential After Phase 0:**
- TASK-4 (repository) - depends on TASK-3

**Duration:** 2-3 days (with parallelization)

---

### Phase 2: Business Logic (Can Parallelize After Dependencies)
**Sequential:**
- TASK-10 (RegistrationService) - depends on TASK-4, TASK-5, TASK-7, TASK-9
- TASK-11 (AuthenticationService) - depends on TASK-4, TASK-5, TASK-6, TASK-9

**Note:** TASK-10 and TASK-11 CAN'T run parallel as both need TASK-4 completed first

**Duration:** 2-3 days

---

### Phase 3: API Layer (Sequential After Dependencies)
**Sequential:**
1. TASK-12 (Flask app factory) - depends on TASK-2, TASK-8
2. TASK-13 (error handlers) - depends on TASK-9, TASK-12
3. TASK-14 (registration endpoint) - depends on TASK-10, TASK-12, TASK-13
4. TASK-15 (login endpoint) - depends on TASK-11, TASK-12, TASK-13

**Note:** TASK-14 and TASK-15 can potentially run parallel if different developers, but safer to sequence due to shared error handler testing

**Duration:** 2-3 days

---

### Phase 4: Testing and Deployment (Can Parallelize)
**Parallel Group:**
- TASK-16 (registration tests) - depends on TASK-14
- TASK-17 (login tests) - depends on TASK-15
- TASK-18 (deployment docs) - depends on TASK-14, TASK-15

**Duration:** 1-2 days

---

## Total Estimated Timeline

**With 1-2 developers (limited parallelization):** 8-12 working days  
**With 3-4 developers (maximum parallelization):** 6-8 working days

**Critical Path:** TASK-1 → TASK-2 → TASK-3 → TASK-4 → TASK-10 → TASK-12 → TASK-13 → TASK-14 → TASK-16

---

## Risk Management

### Technical Risks

| Risk | Impact | Mitigation | Tasks Affected |
|------|--------|------------|----------------|
| Race condition handling complexity | HIGH | Architecture BLOCKER-2 resolved with clear UNIQUE constraint strategy | TASK-4, TASK-10, TASK-16 |
| Unicode normalization bugs | HIGH | Architecture BLOCKER-3 resolved with ASCII-only usernames | TASK-7, TASK-10, TASK-16 |
| SQLite concurrency limits | MEDIUM | Architecture Section 8.2 documents 50 request target, SQLITE_BUSY handling | TASK-2, TASK-4, TASK-16 |
| JWT secret key weakness | MEDIUM | Architecture MAJOR-1 resolution enforces 32-char minimum at startup | TASK-8, TASK-12 |
| Bcrypt performance | LOW | Work factor configurable (10-14), default 12 benchmarked | TASK-5, TASK-10 |

### Process Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Dependency blocking | MEDIUM | Clear dependency graph, parallelize where possible |
| Test coverage gaps | HIGH | Each task includes specific test strategy, coverage targets |
| Scope creep | MEDIUM | All tasks traced to requirements, out-of-scope items documented in architecture Section 13 |
| Configuration errors in production | MEDIUM | Startup validation (TASK-8) fails fast with clear errors |

---

## Testing Strategy Summary

### Unit Testing
**Coverage Target:** 90%+ for all non-API code

**Components:**
- Repository layer (TASK-4): 100% coverage with in-memory SQLite
- Password hashing (TASK-5): 100% coverage including security tests
- JWT generation (TASK-6): 100% coverage including signature validation
- Input validation (TASK-7): 100% coverage with valid/invalid cases
- Service layer (TASK-10, TASK-11): 100% coverage with mocked dependencies
- Error handlers (TASK-13): 100% coverage with all exception types

### Integration Testing
**Coverage Target:** All functional requirements validated end-to-end

**Components:**
- Registration flow (TASK-16): FR-1 through FR-9
- Login flow (TASK-17): FR-10 through FR-15
- Error response format (TASK-16, TASK-17): FR-16, FR-17
- Race condition handling (TASK-16): BLOCKER-2 resolution
- Case-insensitive uniqueness (TASK-16, TASK-17): BLOCKER-3 resolution

### Security Testing
**Focus Areas:**
- No plaintext passwords in database or logs (TASK-5, TASK-10, TASK-16)
- Bcrypt hash uniqueness (TASK-5)
- JWT signature validation (TASK-6)
- SQL injection prevention (TASK-4)
- Username enumeration prevention (TASK-11, TASK-17)
- Unicode/homoglyph attack prevention (TASK-7, TASK-16)

---

## Requirements Traceability Matrix

| Requirement | Tasks | Test Coverage |
|-------------|-------|---------------|
| FR-1 (registration endpoint) | TASK-14 | TASK-16 |
| FR-2 (username validation) | TASK-7, TASK-10 | TASK-16 |
| FR-3 (email validation) | TASK-7, TASK-10 | TASK-16 |
| FR-4 (password validation) | TASK-7, TASK-10 | TASK-16 |
| FR-5 (uniqueness enforcement) | TASK-2, TASK-4, TASK-10 | TASK-16 |
| FR-6 (409 duplicate username) | TASK-4, TASK-9, TASK-10, TASK-14 | TASK-16 |
| FR-7 (409 duplicate email) | TASK-4, TASK-9, TASK-10, TASK-14 | TASK-16 |
| FR-8 (bcrypt hashing) | TASK-5, TASK-10 | TASK-16 |
| FR-9 (no plaintext passwords) | TASK-2, TASK-5, TASK-10 | TASK-16 |
| FR-10 (login endpoint) | TASK-15 | TASK-17 |
| FR-11 (password verification) | TASK-5, TASK-11 | TASK-17 |
| FR-12 (JWT token return) | TASK-6, TASK-11, TASK-15 | TASK-17 |
| FR-13 (JWT claims) | TASK-6 | TASK-17 |
| FR-14 (1-hour expiration) | TASK-6, TASK-8 | TASK-17 |
| FR-15 (401 invalid credentials) | TASK-9, TASK-11, TASK-15 | TASK-17 |
| FR-16 (error format) | TASK-9, TASK-13 | TASK-16, TASK-17 |
| FR-17 (validation error codes) | TASK-7, TASK-9, TASK-10, TASK-14 | TASK-16 |
| NFR-1 (response time) | TASK-2 (indexes), TASK-5 (work factor), TASK-18 | Manual benchmarking |
| NFR-2 (bcrypt algorithm) | TASK-5 | TASK-5 unit tests |
| NFR-3 (RFC 7519 JWT) | TASK-6 | TASK-6, TASK-17 |
| NFR-4 (JSON format) | TASK-12, TASK-14, TASK-15 | TASK-16, TASK-17 |
| NFR-5 (REST conventions) | TASK-12, TASK-14, TASK-15 | TASK-16, TASK-17 |

**Coverage:** 22/22 requirements (100%) mapped to implementation tasks and tests

---

## Open Questions and Blockers

### External Dependencies
**None identified.** All dependencies available via `pip install`.

### Configuration Requirements
**Required before implementation:**
- [ ] JWT secret key generated (min 32 characters) for development `.env`
- [ ] Database file path decided (default: `./app.db`)

**Action:** Developer generates random 32+ character string for `JWT_SECRET_KEY` before starting TASK-1.

### Design Decisions Deferred to Implementation
**None.** All design decisions resolved in architecture v1.1 post design review.

### Known Limitations (Accepted)
Per architecture Section 13 "Out of Scope":
- No rate limiting (future enhancement)
- No token refresh (future enhancement)
- No audit logging (future enhancement)
- SQLite concurrency limit: 50 concurrent requests target (upgrade to PostgreSQL for production scale)

---

## Sign-Off

**Implementation Plan Status:** Ready for Development  
**Total Tasks:** 18  
**Requirements Coverage:** 22/22 (100%)  
**Architecture Version:** 1.1 (Post Design Review)

**Next Phase:** Implementation (`/implement TASK-1`) to begin development of TASK-1 through TASK-18 in dependency order.

---

**Plan Completed:** 2026-08-23  
**Planner:** Implementation Planning Agent  
**Approval:** Pending human review and checkgate verification
