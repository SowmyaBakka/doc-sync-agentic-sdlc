---
description: Step 5 - Implement one task from impl-plan.md, then checkgate the output (usage - /implement T-3)
allowed-tools: Task, Read, Write, Edit, Bash
---

1. Use the implementation-agent subagent to implement task ID:
   $ARGUMENTS

   If $ARGUMENTS is empty, read `docs/impl-plan.md` and ask the human
   which task to implement next (suggest the first unblocked,
   not-yet-implemented task).

2. Use the sdlc-checkgate subagent with phase = "implementation" and the
   same task ID to independently verify the code, tests, and test run.

3. Report the verdict. If FAIL, stop and show the blocking issues — do
   not consider the task done.
