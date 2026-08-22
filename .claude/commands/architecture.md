---
description: Step 2 - Design architecture from requirements.md, then checkgate the output
allowed-tools: Task, Read, Write, Bash
---

1. Use the architecture-agent subagent to read `docs/requirements.md`
   (the PreToolUse hook already confirmed its checkgate passed) and
   produce `docs/architecture.md`.

2. Use the sdlc-checkgate subagent with phase = "architecture" to
   independently verify it.

3. Report the verdict. If FAIL, stop and show the blocking issues — do
   not proceed to design review.
