---
description: Step 1 - Gather requirements from a user story, then checkgate the output
allowed-tools: Task, Read, Write, Bash
---

1. Use the requirements-agent subagent for this user story input:
   $ARGUMENTS

   If $ARGUMENTS matches a Jira key pattern (`[A-Z]+-[0-9]+`), first use
   the jira-story-fetch skill to pull it via the Atlassian MCP. Otherwise
   treat $ARGUMENTS as pasted story text. If $ARGUMENTS is empty, ask the
   human for the story before doing anything else.

2. Once requirements-agent finishes and `docs/requirements.md` is
   written, use the sdlc-checkgate subagent with phase = "requirements"
   to independently verify it.

3. Report the checkgate verdict to the human. If FAIL, stop and show the
   blocking issues — do not proceed to architecture.
