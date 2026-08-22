---
description: Step 8 - Generate the PR description, checkgate it, then open the PR (with confirmation)
allowed-tools: Task, Read, Bash
---

1. Use the pr-agent subagent to assemble `docs/pr-description.md`.
   Requires `docs/verification-report.md` to show `Verdict: PASS` -
   pr-agent will stop and explain if it doesn't.

2. Use the sdlc-checkgate subagent with phase = "pr" to independently
   verify the description has all 5 required sections and the Changes
   Made list matches the real git diff.

3. Report the verdict. Only if PASS, ask the human to confirm before
   opening the actual PR.
