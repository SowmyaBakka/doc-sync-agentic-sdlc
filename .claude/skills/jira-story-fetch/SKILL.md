---
name: jira-story-fetch
description: Use whenever the Requirements phase needs to pull a user story from Jira or Confluence, or when a Jira issue key (e.g. PROJ-123) is mentioned and its content isn't already in context. Requires the Atlassian MCP connector to be configured; falls back to asking the human to paste the story.
---

# Jira / Confluence story fetch

## When the Atlassian MCP is available

1. Resolve the accessible Atlassian site/resource first (list of sites →
   pick the one matching the project, or ask if ambiguous).
2. Fetch the issue by key. Pull: summary, description, acceptance
   criteria (custom field or description sub-section), labels, linked
   Confluence pages, and any linked design docs.
3. If the issue links a Confluence page, fetch that page too and fold
   relevant content in — don't just note the link.
4. Normalize into this structure before handing to the analyst agent:

```
Story ID: <KEY>
Title: <summary>
Description: <full description, cleaned of Jira markup>
Acceptance Criteria: <bulleted list, or "Not Found">
Labels: <list>
Linked docs: <list of URLs/titles>
```

## When no MCP is configured

Do not fabricate a story. Tell the human plainly that no Jira connector
is available and ask them to paste the user story text directly, or
provide a local file path (e.g. `docs/user-story.md`) to read instead.

## Data hygiene

Never fetch or echo Jira comments containing credentials, tokens, or
internal URLs into `docs/requirements.md` verbatim — summarize instead.
