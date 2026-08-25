---
paths:
  - "tests/**/*.py"
---

# Testing conventions for this project

- One test file per source module: `src/foo.py` -> `tests/test_foo.py`.
- Every test function name states the scenario, not just the function
  under test: `test_register_rejects_duplicate_email`, not `test_register_2`.
- Every new endpoint/service method needs at minimum: one happy-path test
  and one failure-path test (invalid input, not-found, or conflict) —
  matching the requirement this project's agents are held to elsewhere.
- Use a fresh in-memory or temp-file SQLite database per test (fixture),
  never a shared file that persists state between test runs.
- Assert on the actual response status code AND the error `code` field
  (per FR-16 format) — not just "it raised an exception."
- No network calls, no real bcrypt work-factor-12 hashing in tight loops
  in tests that don't need it — mock or use a lower work factor for speed
  where the test isn't specifically about hashing behavior.