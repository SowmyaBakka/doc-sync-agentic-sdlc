---
description: Step 7 - Run the full verification suite (tests + doc content quality), then checkgate the output
allowed-tools: Task, Read, Bash
---

1. Use the verify-agent subagent to run the verification suite,
   producing `docs/verification-report.md` with a Verdict: PASS/FAIL line.

2. Use the sdlc-checkgate subagent with phase = "verify" to independently
   confirm the report itself is complete (this checks the report exists
   and is well-formed - it does not override verify-agent's PASS/FAIL
   test verdict).

3. Report both verdicts. If either is FAIL, stop — do not proceed to PR.
