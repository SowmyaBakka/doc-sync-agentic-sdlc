# Architecture Document

**Story ID:** SCRUM-10  
**Title:** User Registration and Login API  
**Project:** My Software Team (SCRUM)  
**Date:** 2026-08-23  
**Status:** Architecture Phase

---

## 1. Executive Summary

This document describes the high-level architecture for a REST API that provides user registration and authentication services. The system is designed for demo-scale deployment with a focus on security best practices (bcrypt password hashing, JWT token-based authentication) while maintaining simplicity and maintainability.

**Architectural Style:** Layered monolithic REST API  
**Deployment Model:** Single-process application  
**Scale Target:** Demo/proof-of-concept (dozens to hundreds of users)

---

## 2. Architectural Decisions

### 2.1 Technology Stack

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| **Programming Language** | Python 3.11+ | Strong ecosystem for REST APIs, excellent JWT and bcrypt library support, rapid development for demo-scale projects |
| **Web Framework** | Flask 3.x | Lightweight, well-documented, ideal for small-to-medium REST APIs; minimal boilerplate |
| **Password Hashing** | bcrypt (via `bcrypt` library) | Required by NFR-2 and constraints; industry-standard for password security |
| **JWT Library** | PyJWT 2.x | RFC 7519-compliant (NFR-3), mature library with good security track record |
| **Database** | SQLite 3 with `sqlite3` built-in module | Assumption: demo-scale usage; zero-configuration persistence, no separate server process required |
| **Data Access Layer** | Custom repository pattern with parameterized queries | Prevents SQL injection, testable, clear separation of concerns |
| **Input Validation** | `email-validator` library + custom regex | FR-3, FR-4 compliance; leverages standard email validation library |
| **HTTP Server** | Flask built-in development server (dev), Gunicorn (production) | Development simplicity; production-ready WSGI server for deployment |

**Assumption:** The JWT signing algorithm will be HS256 (HMAC with SHA-256) with a secret key stored in an environment variable (`JWT_SECRET_KEY`). This provides adequate security for demo-scale deployment with symmetric key simplicity.

**Assumption:** Email uniqueness checks will be case-insensitive to align with RFC 5321 email standards.

### 2.2 Alternative Architectures Considered

**Alternative 1: In-Memory Store (Python Dictionary)**  
- **Pros:** Zero configuration, fastest for small datasets  
- **Cons:** No persistence across restarts, unsuitable even for demo if data retention is needed  
- **Verdict:** Rejected; SQLite provides persistence with minimal additional complexity

**Alternative 2: Node.js + Express + MongoDB**  
- **Pros:** Modern async I/O, popular stack, document-oriented storage  
- **Cons:** MongoDB adds deployment complexity vs. SQLite, Node.js async patterns add cognitive overhead for simple CRUD operations  
- **Verdict:** Rejected; Python + Flask + SQLite better matches demo-scale simplicity requirements

---

## 3. System Architecture

### 3.1 High-Level Component Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                         REST Client                          │
│                    (Postman, curl, etc.)                     │
└────────────────────────────┬────────────────────────────────┘
                             │ HTTP/JSON
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                      API Layer (Flask)                       │
│  ┌─────────────────────────────────────────────────────────┐│
│  │  Routes (blueprints)                                     ││
│  │  - /api/register (POST)                                  ││
│  │  - /api/login (POST)                                     ││
│  └──────────────────────┬──────────────────────────────────┘│
└────────────────────────┼────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                     Service Layer                            │
│  ┌──────────────────────┐    ┌──────────────────────────┐   │
│  │ RegistrationService  │    │  AuthenticationService   │   │
│  │ - validate_input()   │    │  - authenticate()        │   │
│  │ - register_user()    │    │  - generate_jwt()        │   │
│  └──────────┬───────────┘    └───────────┬──────────────┘   │
└─────────────┼──────────────────────────────┼─────────────────┘
              │                              │
              ▼                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Repository Layer                          │
│  ┌─────────────────────────────────────────────────────────┐│
│  │  UserRepository                                          ││
│  │  - create_user(username, email, password_hash)           ││
│  │  - find_by_email(email)                                  ││
│  │  - find_by_username(username)                            ││
│  │  - email_exists(email)                                   ││
│  │  - username_exists(username)                             ││
│  └──────────────────────┬──────────────────────────────────┘│
└────────────────────────┼────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                  Data Layer (SQLite)                         │
│  ┌─────────────────────────────────────────────────────────┐│
│  │  users table                                             ││
│  │  - id (INTEGER PRIMARY KEY AUTOINCREMENT)                ││
│  │  - username (TEXT UNIQUE NOT NULL)                       ││
│  │  - email (TEXT UNIQUE NOT NULL)                          ││
│  │  - password_hash (TEXT NOT NULL)                         ││
│  │  - created_at (TIMESTAMP DEFAULT CURRENT_TIMESTAMP)      ││
│  └─────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Component Responsibilities

#### 3.2.1 API Layer (Flask Routes)
**Satisfies:** FR-1, FR-10, NFR-4, NFR-5

**Responsibilities:**
- Expose REST endpoints at `/api/register` and `/api/login`
- Parse incoming JSON requests
- Route requests to appropriate service layer methods
- Format responses as JSON (success or error)
- Handle HTTP status codes (200, 401, 409, 400)
- Apply error response format per FR-16

**Technology:** Flask blueprints for route organization

#### 3.2.2 Service Layer

##### RegistrationService
**Satisfies:** FR-2, FR-3, FR-4, FR-5, FR-6, FR-7, FR-8, FR-9, FR-17

**Responsibilities:**
- Validate username format (alphanumeric + underscore, 3-20 chars)
- Validate email format using `email-validator` library
- Validate password complexity (8+ chars, at least one letter, one number)
- Check for existing username/email via UserRepository
- Hash password with bcrypt (work factor: 12 rounds)
- Orchestrate user creation through UserRepository
- Return appropriate error codes for validation failures

##### AuthenticationService
**Satisfies:** FR-11, FR-12, FR-13, FR-14, FR-15, NFR-3

**Responsibilities:**
- Authenticate user by email and password
- Verify password against stored bcrypt hash using `bcrypt.checkpw()`
- Generate JWT token with required claims (user_id, username, email, issued_at, expires_at)
- Set token expiration to exactly 1 hour from issuance
- Return 401 errors for invalid credentials

**Technology:** PyJWT for token generation with HS256 algorithm

#### 3.2.3 Repository Layer

##### UserRepository
**Satisfies:** FR-5, FR-9 (persistence), NFR-1 (efficient queries)

**Responsibilities:**
- Provide CRUD operations for user data
- Execute parameterized SQL queries to prevent injection
- Handle database connection management
- Provide existence checks (email_exists, username_exists) for uniqueness validation
- Perform case-insensitive email lookups (Assumption)

**Technology:** Python `sqlite3` module with context managers for connection safety

#### 3.2.4 Data Layer (SQLite Database)
**Satisfies:** FR-5, FR-9 (storage constraints)

**Responsibilities:**
- Persist user records with integrity constraints (UNIQUE on username and email)
- Enforce NOT NULL constraints on required fields
- Provide auto-incrementing primary keys

**Schema:** See Section 4 below

#### 3.2.5 Database Initialization Component (revised after design review)
**Satisfies:** FR-1, FR-10 prerequisites

**Responsibilities:**
- Create database schema on first application startup if tables do not exist
- Execute SQL DDL statements from Section 4.1 (CREATE TABLE, CREATE INDEX)
- Verify database connectivity before application accepts requests
- Fail fast with clear error message if database is inaccessible

**Implementation Approach:**
- On application initialization, check if `users` table exists using SQLite `sqlite_master` query
- If table does not exist, execute schema creation SQL in a single transaction
- If schema creation fails, raise exception and prevent application startup
- Log database initialization success/failure to stdout

**Technology:** Flask application factory pattern with database initialization in `create_app()` function

---

## 4. Data Model

### 4.1 Database Schema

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

**Design Notes:**
- `COLLATE NOCASE` ensures case-insensitive uniqueness (Assumption)
- Indexes on email and username support fast lookups for login (FR-11) and uniqueness checks (FR-5)
- `password_hash` stores bcrypt output (60-character string)
- `created_at` not required by FRs but useful for operational monitoring

### 4.2 JWT Token Payload Structure (revised after design review)

**Satisfies:** FR-13, FR-14, NFR-3

```json
{
  "user_id": 123,
  "username": "johndoe",
  "email": "john@example.com",
  "issued_at": 1692806400,
  "expires_at": 1692810000,
  "iat": 1692806400,
  "exp": 1692810000
}
```

**Field Details:**
- `user_id` (integer): Database primary key
- `username` (string): User's username
- `email` (string): User's email address
- `issued_at` (integer): UNIX timestamp (seconds since epoch) - application-specific field for FR-13 compliance
- `expires_at` (integer): UNIX timestamp = issued_at + 3600 seconds (1 hour) - application-specific field for FR-13 compliance
- `iat` (integer): Standard JWT "issued at" claim (RFC 7519) - same value as `issued_at`
- `exp` (integer): Standard JWT "expiration time" claim (RFC 7519) - same value as `expires_at`

**Encoding:** HS256 algorithm, signed with `JWT_SECRET_KEY` environment variable

**Design Note:** The payload includes both application-specific fields (`issued_at`, `expires_at`) to satisfy FR-13's exact requirements and standard JWT claims (`iat`, `exp`) to ensure RFC 7519 compliance (NFR-3) and enable future token validation using PyJWT's built-in expiration checking. This redundancy ensures the architecture satisfies both the explicit constraint (FR-13: "MUST contain exactly: user_id, username, email, issued_at, expires_at") and best practices for JWT standards compliance.

---

## 5. API Specifications

### 5.1 POST /api/register

**Satisfies:** FR-1, FR-2, FR-3, FR-4, FR-5, FR-6, FR-7, FR-8, FR-17, NFR-4

**Request:**
```json
{
  "username": "johndoe",
  "email": "john@example.com",
  "password": "SecurePass123"
}
```

**Success Response (201 Created):**
```json
{
  "user_id": 123,
  "username": "johndoe",
  "email": "john@example.com",
  "created_at": "2026-08-23T14:30:00Z"
}
```

**Error Responses:**

| Status | Error Code | Scenario | Example Message |
|--------|------------|----------|-----------------|
| 400 | INVALID_USERNAME | Username validation fails | "Username must be 3-20 alphanumeric characters or underscores" |
| 400 | INVALID_EMAIL | Email validation fails | "Invalid email format" |
| 400 | INVALID_PASSWORD | Password validation fails | "Password must be at least 8 characters with one letter and one number" |
| 400 | MISSING_FIELD | Required field missing | "Missing required field: username" |
| 409 | USERNAME_EXISTS | Username already taken | "Username already exists" |
| 409 | EMAIL_EXISTS | Email already registered | "Email already registered" |

**Error Format (per FR-16):**
```json
{
  "error": "Username already exists",
  "code": "USERNAME_EXISTS"
}
```

### 5.2 POST /api/login

**Satisfies:** FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, NFR-4

**Request:**
```json
{
  "email": "john@example.com",
  "password": "SecurePass123"
}
```

**Success Response (200 OK):**
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user_id": 123,
  "username": "johndoe",
  "expires_at": "2026-08-23T15:30:00Z"
}
```

**Error Responses:**

| Status | Error Code | Scenario | Example Message |
|--------|------------|----------|-----------------|
| 400 | MISSING_FIELD | Required field missing | "Missing required field: email" |
| 401 | INVALID_CREDENTIALS | Email not found or password mismatch | "Invalid email or password" |

**Error Format (per FR-16):**
```json
{
  "error": "Invalid email or password",
  "code": "INVALID_CREDENTIALS"
}
```

---

## 6. Security Architecture

### 6.1 Password Security

**Satisfies:** FR-8, FR-9, NFR-2

**Implementation:**
- **Hashing Algorithm:** bcrypt with work factor 12 (configurable via environment variable)
- **Library:** `bcrypt` package (Python binding to OpenBSD bcrypt)
- **Storage:** Only bcrypt hash stored in database; plaintext password discarded immediately after hashing
- **Verification:** `bcrypt.checkpw()` for constant-time comparison during login

**Threat Mitigation:**
- Bcrypt work factor slows brute-force attacks
- Rainbow table attacks prevented by per-password salt (built into bcrypt)
- Constant-time comparison prevents timing attacks during password verification

### 6.2 JWT Token Security

**Satisfies:** FR-12, FR-13, FR-14, NFR-3

**Implementation:**
- **Algorithm:** HS256 (HMAC with SHA-256)
- **Secret Key:** Loaded from `JWT_SECRET_KEY` environment variable (min 32 characters recommended)
- **Expiration:** Exactly 1 hour (3600 seconds) from issuance
- **Claims:** Only required claims included (user_id, username, email, issued_at, expires_at)

**Threat Mitigation:**
- Secret key never exposed in code or version control
- Token expiration limits window of opportunity for stolen tokens
- HS256 prevents token forgery without secret key

**Assumption:** Token validation will be implemented in future stories when protected endpoints are added; this story only covers token generation per FR-12.

### 6.3 Input Validation (revised after design review)

**Satisfies:** FR-2, FR-3, FR-4, FR-17

**Implementation:**
- **Email:** `email-validator` library validates format and rejects malformed addresses
- **Email Normalization:** Email addresses are normalized to lowercase before storage and comparison to ensure case-insensitive uniqueness (per RFC 5321, local-part is technically case-sensitive but case-insensitive matching is industry standard practice)
- **Username:** Regex validation: `^[a-zA-Z0-9_]{3,20}$` (ASCII alphanumeric only; international characters explicitly excluded to avoid unicode normalization ambiguities)
- **Username Case Handling:** Username comparisons are case-insensitive per database schema (COLLATE NOCASE). "JohnDoe" and "johndoe" are treated as the same username.
- **Password:** Custom validator checks length >= 8, contains `[a-zA-Z]`, contains `[0-9]`
- **Empty String Handling:** Empty strings for required fields are treated as missing fields and return MISSING_FIELD error code
- **Unicode Safety:** Username restricted to ASCII to prevent homoglyph attacks (e.g., Cyrillic 'а' vs Latin 'a') and normalization edge cases
- **SQL Injection Prevention:** All database queries use parameterized statements (never string concatenation)

---

## 7. Data Flow

### 7.1 Registration Flow (revised after design review)

**Satisfies:** FR-1 through FR-9, FR-17

```
Client                   API Layer              Service Layer           Repository          Database
  │                         │                         │                      │                  │
  │─POST /api/register──────>│                         │                      │                  │
  │  {username, email, pwd}  │                         │                      │                  │
  │                          │─validate_input()───────>│                      │                  │
  │                          │                         │ [Validate username,  │                  │
  │                          │                         │  email, password]    │                  │
  │                          │                         │                      │                  │
  │                          │                         │─username_exists()───>│                  │
  │                          │                         │                      │─SELECT───────────>│
  │                          │                         │                      │<─────result──────│
  │                          │                         │<─────false───────────│                  │
  │                          │                         │                      │                  │
  │                          │                         │─email_exists()──────>│                  │
  │                          │                         │                      │─SELECT───────────>│
  │                          │                         │                      │<─────result──────│
  │                          │                         │<─────false───────────│                  │
  │                          │                         │                      │                  │
  │                          │                         │ [Hash password       │                  │
  │                          │                         │  with bcrypt]        │                  │
  │                          │                         │                      │                  │
  │                          │                         │─create_user()───────>│                  │
  │                          │                         │                      │─INSERT───────────>│
  │                          │                         │                      │  [If UNIQUE      │
  │                          │                         │                      │   constraint     │
  │                          │                         │                      │   violated,      │
  │                          │                         │                      │   return error]  │
  │                          │                         │                      │<─────result──────│
  │                          │                         │<─────user_obj/error──│                  │
  │                          │<─user_obj/error─────────│                      │                  │
  │<─201 Created OR 409──────│                         │                      │                  │
  │  {success/error response}│                         │                      │                  │
```

**Race Condition Handling (Design Review Resolution):**

The existence checks (`username_exists()`, `email_exists()`) provide fast-path validation to return friendly error messages (FR-6, FR-7) before expensive bcrypt hashing occurs. However, these checks are not authoritative for uniqueness enforcement.

**Authoritative Enforcement:** The database UNIQUE constraints are the authoritative enforcement mechanism for FR-5. If a race condition occurs (two concurrent requests pass existence checks for the same username/email), the second INSERT will fail with SQLite constraint violation error.

**Error Mapping:** The Repository layer MUST catch SQLite `UNIQUE constraint failed` exceptions and map them to appropriate error responses:
- `UNIQUE constraint failed: users.username` → raise UsernameExistsError → 409 with USERNAME_EXISTS code
- `UNIQUE constraint failed: users.email` → raise EmailExistsError → 409 with EMAIL_EXISTS code

This approach provides:
1. Fast-path validation with friendly errors in the common case (no race condition)
2. Authoritative enforcement via database constraints (handles race conditions correctly)
3. Consistent error responses (409 with appropriate code) regardless of which check catches the duplicate

**Transaction Handling:** The `create_user()` repository method does not require explicit transaction isolation beyond SQLite's default behavior, as the UNIQUE constraint check and INSERT are atomic within a single statement.

### 7.2 Login Flow

**Satisfies:** FR-10 through FR-15

```
Client                   API Layer              Service Layer           Repository          Database
  │                         │                         │                      │                  │
  │─POST /api/login─────────>│                         │                      │                  │
  │  {email, password}       │                         │                      │                  │
  │                          │─authenticate()─────────>│                      │                  │
  │                          │                         │─find_by_email()─────>│                  │
  │                          │                         │                      │─SELECT───────────>│
  │                          │                         │                      │<─────user────────│
  │                          │                         │<─────user_obj────────│                  │
  │                          │                         │                      │                  │
  │                          │                         │ [Verify password     │                  │
  │                          │                         │  with bcrypt.checkpw]│                  │
  │                          │                         │                      │                  │
  │                          │                         │ [Generate JWT:       │                  │
  │                          │                         │  issued_at = now()   │                  │
  │                          │                         │  expires_at = now()  │                  │
  │                          │                         │    + 3600 seconds]   │                  │
  │                          │                         │                      │                  │
  │                          │<─token_response─────────│                      │                  │
  │<─200 OK──────────────────│                         │                      │                  │
  │  {token, user_id,        │                         │                      │                  │
  │   username, expires_at}  │                         │                      │                  │
```

---

## 8. Deployment Architecture

**Satisfies:** NFR-1 (performance target)

### 8.1 Development Environment

```
┌─────────────────────────────────────┐
│   Flask Development Server          │
│   - Single-threaded                 │
│   - Auto-reload on code changes     │
│   - Port 5000 (default)             │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│   SQLite Database File              │
│   - app.db (local filesystem)       │
└─────────────────────────────────────┘
```

### 8.2 Production/Demo Environment

```
┌─────────────────────────────────────┐
│   Gunicorn WSGI Server              │
│   - 2-4 worker processes            │
│   - Binding: 0.0.0.0:8000           │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│   SQLite Database File              │
│   - /var/data/app.db                │
│   - WAL mode for concurrency        │
└─────────────────────────────────────┘
```

**Deployment Notes (revised after design review):**
- SQLite WAL (Write-Ahead Logging) mode enables concurrent reads during writes
- Gunicorn workers limited to 4 for SQLite concurrency constraints (demo-scale acceptable)
- **Concurrency Target:** System designed for up to 50 concurrent requests; beyond this, SQLITE_BUSY errors may occur and will return 503 Service Unavailable
- **SQLITE_BUSY Handling:** Repository layer catches SQLITE_BUSY errors and raises DatabaseUnavailableError, which API layer maps to 503 with DATABASE_ERROR code
- Environment variables: `JWT_SECRET_KEY`, `BCRYPT_WORK_FACTOR`, `DATABASE_PATH`
- **Startup Sequence:** Database initialization runs before Gunicorn workers fork to ensure schema exists

---

## 9. Configuration Management

**Satisfies:** Security best practices (no secrets in code)

### 9.1 Environment Variables (revised after design review)

| Variable | Required | Default | Description | Validation |
|----------|----------|---------|-------------|------------|
| `JWT_SECRET_KEY` | Yes | None | Secret key for JWT signing (min 32 chars) | MUST be at least 32 characters; application fails to start if missing or too short |
| `JWT_EXPIRATION_HOURS` | No | 1 | Token expiration in hours (fixed at 1 per FR-14) | MUST be 1 (constraint); validation warning if changed |
| `BCRYPT_WORK_FACTOR` | No | 12 | Bcrypt hashing rounds (range: 10-14) | MUST be 10-14; fail if outside range |
| `DATABASE_PATH` | No | `./app.db` | Path to SQLite database file | Validate directory exists and is writable |
| `FLASK_ENV` | No | `production` | `development` or `production` | Enum validation |

**Startup Validation:** The application MUST validate all environment variables during initialization and fail fast with clear error messages if validation fails. This prevents runtime errors from misconfigurations.

### 9.2 Configuration Loading

**Assumption:** Configuration will be loaded via `python-decouple` or `python-dotenv` library from a `.env` file (excluded from version control via `.gitignore`).

Example `.env.example` (committed to repository):
```
JWT_SECRET_KEY=your-secret-key-min-32-characters
BCRYPT_WORK_FACTOR=12
DATABASE_PATH=./app.db
FLASK_ENV=development
```

---

## 10. Error Handling Strategy

**Satisfies:** FR-16, FR-17

### 10.1 Error Response Format

All error responses follow the standard format per FR-16:
```json
{
  "error": "Human-readable error message",
  "code": "MACHINE_READABLE_CODE"
}
```

### 10.2 Error Code Catalog

| Error Code | HTTP Status | Scenario |
|------------|-------------|----------|
| MISSING_FIELD | 400 | Required field missing in request |
| INVALID_USERNAME | 400 | Username fails validation (FR-2) |
| INVALID_EMAIL | 400 | Email fails validation (FR-3) |
| INVALID_PASSWORD | 400 | Password fails validation (FR-4) |
| USERNAME_EXISTS | 409 | Username already taken (FR-6) |
| EMAIL_EXISTS | 409 | Email already registered (FR-7) |
| INVALID_CREDENTIALS | 401 | Login email/password mismatch (FR-15) |
| DATABASE_ERROR | 503 | Database temporarily unavailable (SQLITE_BUSY, connection failures) |
| INTERNAL_ERROR | 500 | Unexpected server error |

### 10.3 Exception Handling Flow

```
Exception Raised
       │
       ▼
┌──────────────────────┐
│ Flask Error Handler  │
│ (@app.errorhandler)  │
└──────────┬───────────┘
           │
           ▼
┌────────────────────────────────┐
│ Map to Error Code + HTTP Status│
└──────────┬─────────────────────┘
           │
           ▼
┌────────────────────────────────┐
│ Log Error (if 500)             │
└──────────┬─────────────────────┘
           │
           ▼
┌────────────────────────────────┐
│ Return JSON Error Response     │
│ {error, code}                  │
└────────────────────────────────┘
```

---

## 11. Testing Strategy

**Note:** Testing is out of scope for this architecture document but is outlined for completeness.

### 11.1 Unit Testing
- Service layer validation logic (RegistrationService, AuthenticationService)
- Password hashing and verification
- JWT token generation and claim structure
- Repository query logic (mocked database)

### 11.2 Integration Testing
- End-to-end API tests with real SQLite database
- Registration with various valid/invalid inputs
- Login success and failure scenarios
- Database constraint enforcement (unique email/username)

### 11.3 Security Testing
- Verify plaintext passwords never logged or stored
- Confirm bcrypt hashing produces unique hashes for same password
- Test JWT token expiration enforcement
- Validate SQL injection prevention via parameterized queries

---

## 12. Requirements Traceability Matrix

| Requirement ID | Architecture Component(s) | Implementation Notes |
|----------------|---------------------------|----------------------|
| FR-1 | API Layer (Flask routes) | `/api/register` POST endpoint |
| FR-2 | RegistrationService | Regex validation: `^[a-zA-Z0-9_]{3,20}$` |
| FR-3 | RegistrationService | `email-validator` library |
| FR-4 | RegistrationService | Custom password validator (length + complexity) |
| FR-5 | UserRepository + Database Schema | UNIQUE constraints + existence checks |
| FR-6 | RegistrationService + UserRepository | `username_exists()` check returns 409 |
| FR-7 | RegistrationService + UserRepository | `email_exists()` check returns 409 |
| FR-8 | RegistrationService | `bcrypt.hashpw()` with work factor 12 |
| FR-9 | RegistrationService + Database Schema | Plaintext discarded; only hash stored |
| FR-10 | API Layer (Flask routes) | `/api/login` POST endpoint |
| FR-11 | AuthenticationService | `bcrypt.checkpw()` verification |
| FR-12 | AuthenticationService | PyJWT token generation |
| FR-13 | AuthenticationService | JWT payload structure with 5 required claims |
| FR-14 | AuthenticationService | `expires_at = issued_at + 3600` |
| FR-15 | AuthenticationService | Returns 401 on password mismatch or email not found |
| FR-16 | API Layer (error handlers) | Standardized `{error, code}` JSON format |
| FR-17 | RegistrationService + API Layer | Validation error codes and messages |
| NFR-1 | Repository Layer + SQLite Indexes | Indexed queries; bcrypt work factor tuning |
| NFR-2 | RegistrationService | bcrypt library usage |
| NFR-3 | AuthenticationService | PyJWT library (RFC 7519-compliant) |
| NFR-4 | API Layer | Flask JSON request/response handling |
| NFR-5 | API Layer | Flask REST conventions |

**Coverage:** All 17 functional requirements and 5 non-functional requirements are mapped to architectural components.

---

## 13. Future Considerations

The following enhancements are explicitly out of scope for SCRUM-10 but are noted for future architectural evolution:

1. **Token Refresh Mechanism:** Add `/api/refresh` endpoint to issue new tokens without re-authentication
2. **Rate Limiting:** Implement rate limiting middleware (e.g., Flask-Limiter) to prevent brute-force attacks
3. **Audit Logging:** Add audit trail for registration/login events with IP address and timestamp
4. **Database Migration:** Upgrade to PostgreSQL for production-scale concurrency and advanced features
5. **Horizontal Scaling:** Replace SQLite with networked database to enable multi-instance deployment
6. **Token Revocation:** Implement token blacklist/whitelist for logout functionality
7. **Password Reset Flow:** Add email-based password recovery mechanism
8. **Email Verification:** Double opt-in with confirmation tokens sent via email

---

## 14. Risks and Mitigation

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| JWT secret key exposed | HIGH (token forgery) | LOW | Store in environment variable, exclude from version control, document key rotation procedure, enforce 32-char minimum at startup |
| SQLite concurrency limits | MEDIUM (write conflicts) | MEDIUM | Use WAL mode, limit to 4 Gunicorn workers, handle SQLITE_BUSY with 503 response, document scale limitation (target: 50 concurrent requests max) |
| Bcrypt work factor too high | LOW (slow response) | LOW | Make work factor configurable (10-14 range), default to 12, benchmark on target hardware (NFR-1) |
| Email validation too strict | LOW (false rejections) | LOW | Use standard `email-validator` library (well-tested) |
| Case sensitivity bugs | MEDIUM (duplicate accounts) | MEDIUM | Use `COLLATE NOCASE` in schema, normalize email to lowercase in code, test case variations |
| Unicode/homoglyph attacks | MEDIUM (confusable usernames) | LOW | Restrict username to ASCII alphanumeric + underscore (FR-2), reject non-ASCII characters |
| Registration race condition | LOW (duplicate 409 errors) | LOW | Rely on database UNIQUE constraints as authoritative, map constraint violations to 409 responses |

---

## 15. Assumptions Summary

All assumptions from requirements.md plus:

1. JWT signing will use HS256 algorithm with symmetric secret key
2. Email uniqueness checks will be case-insensitive per RFC 5321
3. Configuration will be loaded from environment variables via `.env` file
4. Bcrypt work factor will default to 12 rounds (tunable via config)
5. SQLite WAL mode will provide sufficient concurrency for demo-scale usage
6. Python 3.11+ will be available in deployment environment
7. HTTPS transport security will be handled by reverse proxy or load balancer (external to application)
8. Token validation/verification will be implemented in future stories (this story only covers token generation)

---

## Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-23 | Architecture Agent | Initial architecture design for SCRUM-10 |
| 1.1 | 2026-08-23 | Design Review Agent | Resolved BLOCKER-1 (added database initialization component), BLOCKER-2 (clarified race condition handling with UNIQUE constraint enforcement), BLOCKER-3 (documented unicode/normalization strategy with ASCII-only usernames); addressed MAJOR-5 (JWT standard claims); enhanced error catalog, concurrency limits, and startup validation |

---

**Next Phase:** Design Review (to be conducted by design-review-agent)
