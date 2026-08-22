# Automated Documentation Sync — Agentic SDLC Project

## What this project is

A tool that takes a user story from Jira (via the Atlassian MCP connector) and
keeps a codebase's documentation in sync with it automatically: requirements,
architecture, and implementation docs are generated and updated as the story
moves through development, and the source code itself is written/updated to
match.

This repo is also the **capstone exercise itself**: it is driven end-to-end
by Claude Code agents, skills, and slash commands standing in for GitHub
Copilot's Agent Mode / Prompts / Instructions / Skills / Hooks. Every phase
below produces the exact same artifact the original capstone brief asks for.

## SDLC phases, agents, and checkgates

Every phase has its **own dedicated agent** — nothing is grouped. After
that agent produces its artifact, the shared **`sdlc-checkgate`** agent
independently re-checks it against `phase-gate-criteria` and writes a
`docs/.gates/<phase>.gate.md` verdict. The next phase is blocked by a
hook until that gate file says `Verdict: PASS`.

| # | Phase | Command | Phase Agent | Output | Gate File |
|---|-------|---------|-------------|--------|-----------|
| 1 | Requirements | `/requirements <JIRA-KEY or pasted story>` | requirements-agent | `docs/requirements.md` | `docs/.gates/requirements.gate.md` |
| 2 | Architecture | `/architecture` | architecture-agent | `docs/architecture.md` | `docs/.gates/architecture.gate.md` |
| 3 | Design Review | `/design-review` | design-review-agent | `docs/design-review.md` (+ updates to architecture.md) | `docs/.gates/design-review.gate.md` |
| 4 | Implementation Planning | `/impl-plan` | impl-planning-agent | `docs/impl-plan.md` | `docs/.gates/impl-plan.gate.md` |
| 5 | Implementation | `/implement <task-id>` | implementation-agent | source code + tests (not a `.md`) | `docs/.gates/implementation-<task-id>.gate.md` |
| 6 | Review | `/review` | review-agent | `docs/review-notes.md` | `docs/.gates/review.gate.md` |
| 7 | Verify | `/verify` | verify-agent | `docs/verification-report.md` | `docs/.gates/verify.gate.md` |
| 8 | PR | `/pr` | pr-agent | `docs/pr-description.md` + actual PR if `gh` is available | `docs/.gates/pr.gate.md` |

`sdlc-checkgate` is deliberately a separate agent from whoever wrote the
artifact — it only checks, never fixes. A `FAIL` gate reports exactly
what's missing so the phase agent (re-run) or the human can address it,
then the phase command is re-run to regenerate the gate.

## Ground rules for every agent

1. **Human-in-the-loop.** After producing or updating any `docs/*.md` file,
   stop and summarize what changed. Do not silently proceed to the next
   phase — the human runs the next slash command when ready.
2. **Traceability.** Every requirement in `requirements.md` gets an ID
   (`R-1`, `R-2`, ...). Architecture components, review findings, and impl
   tasks must reference those IDs so we can trace a line of code back to a
   requirement.
3. **"Not Found" is a valid answer.** If Jira/Confluence data is incomplete,
   write `Not Found` for that field rather than inventing details. This
   propagates through to the PR's "Known Limitations" section.
4. **No secrets in output.** Never write API tokens, credentials, or
   `.env` contents into any `docs/*.md` file or commit.
5. **Small, reviewable diffs.** Implementation tasks should be scoped so a
   single task = one reviewable commit.

## Directory layout

```
.claude/
  agents/          subagents (role-based, reused across phases)
  commands/        slash commands, one per SDLC phase
  skills/          reusable capability packages (Jira fetch, doc templates, checklists)
  settings.json    hooks that gate phase progression + auto-run tests
docs/              generated SDLC artifacts (requirements.md, architecture.md, ...)
src/               the actual Automated Documentation Sync tool implementation
tests/             unit + integration tests
```

## Orchestrator

`/run-sdlc <Jira key or story>` runs the main session (not a subagent —
subagents can't launch other subagents) through all 8 phases in order,
delegating to each phase agent and `sdlc-checkgate` in turn, and pausing
for your explicit go-ahead after every gate before starting the next
phase. Use this instead of typing all 8 commands by hand; you can still
run the individual `/requirements`, `/architecture`, etc. commands
directly at any point if you want finer control over one phase.

## MCP setup required (not included in this repo)

The Requirements phase needs a Jira/Confluence source. Add the Atlassian
MCP server to your local Claude Code config:

```bash
claude mcp add atlassian --url https://mcp.atlassian.com/v1/mcp
```

If no MCP is configured, `/requirements` falls back to asking you to paste
the user story text directly.
