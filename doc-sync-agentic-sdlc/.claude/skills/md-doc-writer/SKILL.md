---
name: md-doc-writer
description: Use whenever writing or updating any docs/*.md SDLC artifact (requirements.md, architecture.md, design-review.md, impl-plan.md) to keep structure and requirement-ID traceability consistent across the whole pipeline.
---

# SDLC markdown doc conventions

## Shared rules

- Requirement IDs (`R-1`, `R-2`...) and task IDs (`T-1`, `T-2`...) are
  assigned once, in requirements.md and impl-plan.md respectively, and
  referenced (not re-numbered) everywhere else.
- Every doc starts with a one-line status line:
  `Status: draft | reviewed | approved` and a `Last updated:` date.
- Use `Assumption:` and `Open Question:` inline call-outs rather than
  burying uncertainty in prose.
- Keep tables for anything enumerable (requirements, tasks, findings) —
  easier to scan and to check completeness against programmatically in
  the Verify phase.

## requirements.md skeleton

```markdown
# Requirements: <Story Title>
Status: draft
Last updated: <date>
Source: <Jira key or "pasted by human">

## Summary
...

## Functional Requirements
| ID | Requirement | Acceptance Criteria |
|----|-------------|----------------------|

## Non-Functional Requirements
...

## Out of Scope
...

## Open Questions
...
```

## architecture.md skeleton

```markdown
# Architecture: <Story Title>
Status: draft
Last updated: <date>

## Options Considered
...

## Recommended Architecture
...

## Components
| Component | Responsibility | Satisfies |
|-----------|-----------------|-----------|

## Data Flow
...

## Technology Choices
| Choice | Rationale |
|--------|-----------|
```

## design-review.md skeleton

```markdown
# Design Review: <Story Title>
Status: draft
Last updated: <date>
Reviewed artifact: architecture.md (version/commit)

## Findings
| Severity | Area | Finding | Resolution |
|----------|------|---------|------------|

## Architecture Changes Made
...
```

## impl-plan.md skeleton

```markdown
# Implementation Plan: <Story Title>
Status: draft
Last updated: <date>

| Task ID | Description | Depends on | Size | Requirement(s) |
|---------|-------------|------------|------|-----------------|
```
