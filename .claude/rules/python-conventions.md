---
paths:
  - "src/**/*.py"
---

# Python conventions for this project

- PEP 8, 4-space indentation, type hints on all function signatures.
- Every public function/method gets a docstring: one-line summary + Args/Returns.
- No bare `except:` — always catch a specific exception type.
- All error responses go through the shared error helper and match the
  format from `docs/architecture.md` §10.1: `{ "error": ..., "code": ... }`.
  Never construct an ad-hoc error dict inline.
- Database access only through the repository layer (`UserRepository` or
  its successors) — never raw SQL in route handlers or services.
- All SQL is parameterized. String-formatted or concatenated SQL is a
  blocking review finding, not a style nit.
- Secrets (JWT signing key, DB path if sensitive) are read from environment
  variables only — never hardcoded, never logged.
- Passwords are never logged, printed, or included in any exception
  message, even in debug output.