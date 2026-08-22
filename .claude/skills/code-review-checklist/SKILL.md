---
name: code-review-checklist
description: Use during the Review phase (and design-level risk review) to evaluate code or architecture against a fixed set of quality categories - correctness, security, error handling, test coverage, clarity, DRY, dependency safety. Ensures consistent, comparable review notes every cycle.
---

# Review checklist

Evaluate each area explicitly — do not summarize as one paragraph. For
code review, check against the actual diff; for design review, check
against the proposed architecture.

| Area | Review Question |
|------|------------------|
| Correctness | Does each component behave as specified in requirements.md? |
| Security | Are secrets excluded from output? Is user input validated? |
| Error Handling | Are all API failures, missing files, and empty/malformed inputs handled gracefully? |
| Test Coverage | Do tests cover the happy path AND the "Not Found" / missing-field edge cases? |
| Code Clarity | Are function/variable names self-explanatory? Is logic easy to follow without comments? |
| DRY Principle | Is there duplicated logic that could be refactored into a shared function? |
| Dependency Safety | Does any dependency have a known-vulnerable version? (check with `npm audit`, `pip-audit`, or equivalent) |

## Output format

For each row, record: **Pass** / **Fail** / **N/A**, plus a one-line
specific note (file:line where relevant). Vague ratings without specifics
are not acceptable — "Security: Pass" with no note means it wasn't
actually checked.

Split findings into:
- **Blocking** — must fix before PR
- **Nice to have** — can be a follow-up task
