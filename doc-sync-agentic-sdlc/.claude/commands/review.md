---
description: Step 6 - Structured self-review of the implementation, then checkgate the output
allowed-tools: Task, Read, Grep, Glob, Bash
---

1. Use the review-agent subagent to review the current `src/`/`tests/`
   against the checklist, producing `docs/review-notes.md`.

2. Use the sdlc-checkgate subagent with phase = "review" to independently
   verify it.

3. Report the verdict. If FAIL, stop and show the blocking issues — do
   not proceed to verify.
