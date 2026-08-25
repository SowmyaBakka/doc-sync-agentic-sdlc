# Automated Documentation Sync — Agentic SDLC (Claude Code edition)

Capstone exercise: run a full SDLC (requirements → architecture → design
review → implementation planning → implementation → review → verify → PR)
driven entirely by Claude Code subagents, skills, slash commands, and
hooks, standing in for GitHub Copilot's Agent Mode / Prompts /
Instructions / Skills / Hooks.

Each phase has its own dedicated agent (8 total, no grouping), and every
phase is independently re-checked by a shared `sdlc-checkgate` agent that
writes a `docs/.gates/<phase>.gate.md` PASS/FAIL verdict before the next
phase is allowed to run.

Modeled after [SowmyaBakka/automated-doc-sync](https://github.com/SowmyaBakka/automated-doc-sync)
(the GitHub Copilot version of this same capstone: a GitHub Actions
workflow that syncs `*.md` docs to GitHub Pages on merge to `main`).

See `CLAUDE.md` for the full workflow and phase-by-phase artifact map.

## Setup (VS Code)

1. Unzip this folder and open it in VS Code (`File > Open Folder`).
2. Install the standalone Claude Code CLI (needed for custom commands,
   subagents, and hooks — the graphical VS Code extension panel only
   supports a subset of these): see
   [docs.claude.com/en/docs/claude-code/setup](https://docs.claude.com/en/docs/claude-code/setup).
   Requires Node.js.
3. Open the **integrated terminal** in VS Code: `` Ctrl+` `` (Windows/
   Linux) or `` Cmd+` `` (Mac).
4. `cd` into this folder, then `git init && git add -A && git commit -m "scaffold agentic SDLC pipeline"`.
5. (Optional, needed for real Jira input) Add the Atlassian MCP:
   ```bash
   claude mcp add atlassian --url https://mcp.atlassian.com/v1/mcp
   ```
6. `chmod +x .claude/hooks-scripts/*.sh` (already set, but git/zip may
   reset the bit on some platforms — re-run if hooks silently no-op).
7. Run `claude` in that terminal. Sign in with your Anthropic account
   (Pro/Max/Team/Enterprise — no API key needed) the first time.
8. Sanity-check the project loaded: type `/agents` to see the 9 agents
   listed, and `/` to see the 9 commands (`run-sdlc` + the 8 phase
   commands) in the menu.

## Running the pipeline

**Easiest: let the orchestrator drive.**
```
/run-sdlc PROJ-123
```
(or `/run-sdlc "As a backend developer, I want ..."` to paste a story
directly). This runs the main session — not a subagent, since subagents
can't launch other subagents — through all 8 phases, delegating to each
phase agent and `sdlc-checkgate` in turn, and pausing for your explicit
"continue" after every gate before moving on. It will stop and ask before
implementing each task, and before actually opening a PR.

**Or run phases one at a time** for finer control — each will refuse to
run if the previous phase's checkgate hasn't recorded `Verdict: PASS`
(enforced by a `PreToolUse` hook — not just "does the file exist," but
"did the independent gate agent confirm it's good"):

```
/requirements PROJ-123
/architecture
/design-review
/impl-plan
/implement T-1
/implement T-2                # ...repeat per task
/review
/verify
/pr
```

Each command runs its phase agent, then automatically runs
`sdlc-checkgate` against the result, then reports the verdict. A FAIL
blocks the next command until you fix it and re-run.

## What's in here

```
CLAUDE.md                        overall instructions + phase/artifact/gate map
.claude/agents/                  8 phase agents (one per SDLC step) +
                                  1 shared sdlc-checkgate verifier agent
.claude/commands/                run-sdlc orchestrator + 8 phase commands,
                                  each chaining phase-agent -> checkgate
.claude/skills/                  6 reusable skills (Jira fetch, doc templates,
                                  review checklist, verification, PR writer,
                                  phase-gate-criteria)
.claude/settings.json            hooks: gate-verdict-gating + auto-test-on-edit
.claude/hooks-scripts/           the two hook shell scripts
docs/                            generated SDLC artifacts land here
docs/.gates/                     checkgate verdict files land here
src/, tests/                     the actual tool implementation lands here
```

---

# User Registration and Login API

A REST API for user registration and authentication with JWT token generation, built as the capstone project for the Agentic SDLC workflow.

## Features

- User registration with username, email, and password
- Password hashing with bcrypt (work factor 12)
- Email and username uniqueness enforcement (case-insensitive)
- User login with email and password
- JWT token generation with 1-hour expiration
- Comprehensive input validation
- Standardized JSON error responses
- SQLite database with automatic schema initialization

## Requirements

- Python 3.11+
- pip (Python package installer)

## Installation

1. **Clone the repository** (if not already done):
   ```bash
   git clone <repository-url>
   cd doc-sync-agentic-sdlc
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**:
   
   Copy the example environment file and configure it:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and set the required variables:
   ```
   JWT_SECRET_KEY=<your-secret-key-minimum-32-characters-long>
   BCRYPT_WORK_FACTOR=12
   DATABASE_PATH=./app.db
   FLASK_ENV=development
   ```
   
   **IMPORTANT:** Generate a secure random secret key for `JWT_SECRET_KEY` (minimum 32 characters). Example:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

4. **Initialize the database**:
   
   The database schema is automatically created on first application startup. No manual initialization needed.

## Running the Application

### Development Server

For local development and testing:

```bash
python run.py
```

The API will be available at `http://localhost:5000`

### Production Deployment

For production or demo environments, use Gunicorn:

```bash
gunicorn -c gunicorn.conf.py "src.app:create_app()"
```

The API will be available at `http://localhost:8000` (or the configured bind address)

**Note:** For production deployment, see [DEPLOYMENT.md](DEPLOYMENT.md) for the complete deployment checklist.

## API Endpoints

### POST /api/register

Register a new user.

**Request Body:**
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
  "user_id": 1,
  "username": "johndoe",
  "email": "john@example.com",
  "created_at": "2026-08-23T14:30:00Z"
}
```

**Error Responses:**
- `400 MISSING_FIELD`: Required field missing
- `400 INVALID_USERNAME`: Username validation fails (must be 3-20 alphanumeric characters or underscores)
- `400 INVALID_EMAIL`: Email validation fails
- `400 INVALID_PASSWORD`: Password validation fails (must be 8+ chars with letter and digit)
- `409 USERNAME_EXISTS`: Username already taken
- `409 EMAIL_EXISTS`: Email already registered

### POST /api/login

Authenticate a user and receive a JWT token.

**Request Body:**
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
  "user_id": 1,
  "username": "johndoe",
  "expires_at": "2026-08-23T15:30:00Z"
}
```

**Error Responses:**
- `400 MISSING_FIELD`: Required field missing
- `401 INVALID_CREDENTIALS`: Invalid email or password

**Error Response Format:**

All error responses follow this format:
```json
{
  "error": "Human-readable error message",
  "code": "MACHINE_READABLE_CODE"
}
```

## Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src

# Run only unit tests
pytest tests/unit/

# Run only integration tests
pytest tests/integration/

# Run specific test file
pytest tests/integration/test_registration_api.py -v
```

## Architecture

The application follows a layered architecture:

- **API Layer** (`src/api/`): Flask routes and error handlers
- **Service Layer** (`src/services/`): Business logic (registration, authentication)
- **Repository Layer** (`src/repositories/`): Data access (UserRepository)
- **Models** (`src/models/`): Data structures and DTOs
- **Utilities** (`src/utils/`): Validation, password hashing, JWT generation
- **Configuration** (`src/config/`): Environment variable loading and validation

For detailed architecture documentation, see [docs/architecture.md](docs/architecture.md)

## Security

- Passwords are hashed with bcrypt (work factor 12) before storage
- JWT tokens are signed with HS256 algorithm
- All database queries use parameterized statements (SQL injection prevention)
- Input validation on all user inputs
- Case-insensitive email/username uniqueness prevents duplicate accounts
- Combined error messages prevent username enumeration attacks
- Stack traces never exposed in error responses

## Known Limitations

- **Concurrency:** SQLite supports up to 50 concurrent requests. For production scale, migrate to PostgreSQL.
- **Rate Limiting:** Not implemented. Consider adding rate limiting middleware for production.
- **Token Refresh:** No token refresh mechanism. Tokens expire after 1 hour.
- **Audit Logging:** No audit trail for registration/login events.

For future enhancements, see [docs/architecture.md](docs/architecture.md) Section 13.

## License

This project is a capstone exercise for the Agentic SDLC workflow demonstration.

## Documentation

- [Requirements](docs/requirements.md) - Functional and non-functional requirements
- [Architecture](docs/architecture.md) - System architecture and design decisions
- [Implementation Plan](docs/impl-plan.md) - Task breakdown and dependencies
- [Deployment Guide](DEPLOYMENT.md) - Production deployment checklist
