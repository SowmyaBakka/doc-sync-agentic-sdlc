---
description: Step 3 - Structured design review of architecture.md, then checkgate the output
allowed-tools: Task, Read, Write, Edit, Bash
---

1. Use the design-review-agent subagent to review `docs/architecture.md`,
   producing `docs/design-review.md` and updating architecture.md in
   place if needed.

2. Use the sdlc-checkgate subagent with phase = "design-review" to
   independently verify it.

3. Report the verdict. If FAIL, stop and show the blocking issues — do
   not proceed to implementation planning.
