---
name: phase-gate-criteria
description: Use by sdlc-checkgate (and by phase agents wanting to self-check before finishing) to know exactly what "done" means for each SDLC phase artifact - the minimum required sections/content for a PASS verdict.
---

# Gate criteria per phase

A PASS requires every item below to be genuinely present, not just a
section header with empty content underneath.

## requirements → docs/requirements.md
- [ ] "Original User Story" section, verbatim story present
- [ ] Functional Requirements table with at least 1 row, IDs `FR-1...`
- [ ] Non-Functional Requirements table with at least 1 row, IDs `NFR-1...`
- [ ] Out of Scope section with at least 1 item
- [ ] Open Questions section present (even if "None")

## architecture → docs/architecture.md
- [ ] At least one alternative considered, or explicit note why not
- [ ] Recommended architecture clearly stated
- [ ] Components table with Responsibility + Satisfies (FR/NFR ID) columns,
      every FR/NFR from requirements.md appears in at least one row
- [ ] Data flow described
- [ ] Technology choices with rationale

## design-review → docs/design-review.md
- [ ] Findings table with at least 1 row (a review that finds literally
      nothing on a first pass fails the gate — re-review more critically)
- [ ] Each finding has severity, risk, and resolution filled in
- [ ] If architecture.md was changed, the change is marked
      `(revised after design review)`

## impl-plan → docs/impl-plan.md
- [ ] Task table with at least 1 row, IDs `T-1...`
- [ ] Depends-on column filled (or explicitly "none") for every task
- [ ] Every FR/NFR from requirements.md is covered by at least one task
- [ ] Table order respects dependencies (no task before its dependency)

## implementation → src/, tests/ (per task)
- [ ] Files claimed in the agent's summary actually exist on disk
- [ ] At least one test file added/modified for the task
- [ ] Test suite passes (`bash` run, not assumed)
- [ ] At least one non-happy-path test case present for new code

## review → docs/review-notes.md
- [ ] All 7 checklist categories addressed (Correctness, Security, Error
      Handling, Test Coverage, Code Clarity, DRY, Dependency Safety)
- [ ] Each has Pass/Fail/N/A + a specific note, not a blank rating
- [ ] Findings split into Blocking / Nice to have

## verify → docs/verification-report.md
- [ ] Test run output/summary present (real numbers, not a placeholder)
- [ ] Content-quality check results present (orphaned ID check, deferred
      task check)
- [ ] Explicit `Verdict: PASS` or `Verdict: FAIL` line present

## pr → docs/pr-description.md
- [ ] All 5 required sections present: Summary, Changes Made, Test
      Evidence, Known Limitations, Reviewer Checklist
- [ ] Changes Made list matches an actual `git diff --stat` (spot-check
      one or two entries)
- [ ] Reviewer Checklist has one line per code-review-checklist category
