---
description: Step 4 - Break architecture into a dependency-ordered task list, then checkgate the output
allowed-tools: Task, Read, Write, Bash
---

1. Use the impl-planning-agent subagent to read `docs/architecture.md`
   and `docs/design-review.md`, producing `docs/impl-plan.md`.

2. Use the sdlc-checkgate subagent with phase = "impl-plan" to
   independently verify it.

3. Report the verdict. If FAIL, stop and show the blocking issues — do
   not proceed to implementation.
