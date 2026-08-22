---
name: verification-suite
description: Use during the Verify phase to run and report on the full test suite plus a content-quality check of the generated SDLC docs. Ensures both the code and the documentation output are verified, not just one or the other.
---

# Verification approach

Verification here has two halves — both are required, neither substitutes
for the other.

## 1. Code verification

- Run unit tests and integration tests via `bash` (e.g. `pytest`,
  `npm test`, whichever the project uses).
- Capture pass/fail counts and any stack traces for failures verbatim
  (these go into `docs/verification-report.md` and later into the PR's
  Test Evidence section).
- Re-run after any fix before declaring "ready for PR."

## 2. Documentation content-quality check

This is specific to this project (it's a documentation-sync tool, so its
own docs need to walk the talk):

- Every requirement ID (`R-#`) in `requirements.md` must appear at least
  once in `architecture.md` (a component satisfies it) and `impl-plan.md`
  (a task implements it). Flag orphaned requirement IDs.
- Every task ID (`T-#`) in `impl-plan.md` must be either implemented
  (traceable to a commit/file) or explicitly marked deferred with a
  reason.
- Every `Not Found` / `Open Question` from requirements.md must resurface
  in the Known Limitations of the eventual PR — nothing should silently
  disappear between phases.

## Verdict

State one of: **Ready for PR** or **Not ready** with the specific
blocking reasons, in `docs/verification-report.md`.
