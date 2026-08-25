# Requirements Document

**Story ID:** SCRUM-10  
**Title:** User Registration and Login API  
**Project:** My Software Team (SCRUM)  
**Date:** 2026-08-23  
**Status:** Requirements Phase Complete

---

## Original User Story

> **As a** new user,  
> **I want** to register and log in via a REST API,  
> **So that** I can access personalized features securely.

**Acceptance Criteria:**
* Can register with username, email and password
* Password is hashed before storing
* Can login with email and password
* Returns JWT token on successful login
* Returns 401 on invalid credentials
* Returns 409 if email already registered
* No plain text passwords stored ever

---

## Functional Requirements

| ID | Requirement |
|----|-------------|
| FR-1 | The system SHALL provide a REST API endpoint for user registration that accepts username, email, and password as required fields. |
| FR-2 | The system SHALL validate that username contains only alphanumeric characters and underscores, and is between 3 and 20 characters in length. |
| FR-3 | The system SHALL validate that email conforms to standard email format using regex or standard library validation. |
| FR-4 | The system SHALL validate that password is at least 8 characters long and contains at least one letter and at least one number. |
| FR-5 | The system SHALL enforce uniqueness constraints on both username and email during registration. |
| FR-6 | The system SHALL return HTTP 409 (Conflict) with an error message if the provided username already exists in the system. |
| FR-7 | The system SHALL return HTTP 409 (Conflict) with an error message if the provided email already exists in the system. |
| FR-8 | The system SHALL hash passwords using the bcrypt algorithm before storing them. |
| FR-9 | The system SHALL NOT store passwords in plain text under any circumstances. |
| FR-10 | The system SHALL provide a REST API endpoint for user login that accepts email and password. |
| FR-11 | The system SHALL authenticate users by comparing the provided password against the stored bcrypt hash. |
| FR-12 | The system SHALL return a JWT token upon successful login. |
| FR-13 | The JWT token SHALL contain the following claims: user_id, username, email, issued_at, and expires_at. |
| FR-14 | The JWT token SHALL expire 1 hour after issuance (expires_at = issued_at + 1 hour). |
| FR-15 | The system SHALL return HTTP 401 (Unauthorized) when login credentials are invalid. |
| FR-16 | The system SHALL return error responses in JSON format with the structure: `{ "error": "message", "code": "SOME_CODE" }`. |
| FR-17 | The system SHALL return appropriate error codes and messages for all validation failures during registration. |

---

## Non-Functional Requirements

| ID | Requirement |
|----|-------------|
| NFR-1 | The system SHOULD respond to registration and login requests within a reasonable time frame (target: couple hundred milliseconds). Note: This is not a hard SLA requirement. |
| NFR-2 | The system SHALL use bcrypt as the password hashing algorithm to ensure secure password storage. |
| NFR-3 | The system SHALL generate JWT tokens using a standard JWT library that complies with RFC 7519. |
| NFR-4 | API endpoints SHALL accept and return data in JSON format. |
| NFR-5 | The system SHALL be implemented as a REST API following standard REST conventions. |

---

## Assumptions

* **Assumption:** The persistence layer (database or storage mechanism) will be determined during the architecture phase. SQLite or an in-memory store is acceptable for demo-scale deployment.
* **Assumption:** The system is intended for demo-scale usage, not production-scale load.
* **Assumption:** JWT signing algorithm and secret key management will be determined during architecture/implementation phases.
* **Assumption:** The API will be accessed over HTTPS in production environments (transport security is external to this component).
* **Assumption:** Case sensitivity for username and email uniqueness checks will be determined during implementation (recommend case-insensitive for email per RFC 5321).

---

## Constraints

* Password hashing MUST use bcrypt (no other algorithms permitted).
* JWT token expiration MUST be exactly 1 hour.
* Username format is restricted to alphanumeric characters and underscores only.
* Username length is constrained to 3-20 characters.
* Password MUST contain at least 8 characters with at least one letter and one number.
* Error response format is fixed as `{ "error": "message", "code": "SOME_CODE" }`.
* JWT payload MUST contain exactly: user_id, username, email, issued_at, expires_at (no additional claims).

---

## Out of Scope

The following items are explicitly out of scope for this story:

* Email verification or confirmation links (no double-opt-in)
* Token refresh functionality
* Rate limiting on registration or login endpoints
* Audit logging of registration or login attempts
* Compliance requirements (GDPR, data retention policies, etc.)
* Load testing or specific concurrency targets
* Account recovery or password reset functionality
* Multi-factor authentication (MFA)
* OAuth or third-party authentication providers
* User profile management beyond registration
* Account deletion or deactivation

**Note:** Rate limiting should be considered as a future enhancement for production deployment.

---

## Open Questions

None. All clarifying questions have been answered.