# Automated Documentation Sync — Agentic SDLC (Claude Code edition)

Capstone exercise: run a full SDLC (requirements → architecture → design
review → implementation planning → implementation → review → verify → PR)
driven entirely by Claude Code subagents, skills, slash commands, and
hooks, standing in for GitHub Copilot's Agent Mode / Prompts /
Instructions / Skills / Hooks.

Each phase has its own dedicated agent (8 total, no grouping), and every
phase is independently re-checked by a shared `sdlc-checkgate` agent that
writes a `docs/.gates/<phase>.gate.md` PASS/FAIL verdict before the next
phase is allowed to run.

Modeled after [SowmyaBakka/automated-doc-sync](https://github.com/SowmyaBakka/automated-doc-sync)
(the GitHub Copilot version of this same capstone: a GitHub Actions
workflow that syncs `*.md` docs to GitHub Pages on merge to `main`).

See `CLAUDE.md` for the full workflow and phase-by-phase artifact map.

## Setup (VS Code)

1. Unzip this folder and open it in VS Code (`File > Open Folder`).
2. Install the standalone Claude Code CLI (needed for custom commands,
   subagents, and hooks — the graphical VS Code extension panel only
   supports a subset of these): see
   [docs.claude.com/en/docs/claude-code/setup](https://docs.claude.com/en/docs/claude-code/setup).
   Requires Node.js.
3. Open the **integrated terminal** in VS Code: `` Ctrl+` `` (Windows/
   Linux) or `` Cmd+` `` (Mac).
4. `cd` into this folder, then `git init && git add -A && git commit -m "scaffold agentic SDLC pipeline"`.
5. (Optional, needed for real Jira input) Add the Atlassian MCP:
   ```bash
   claude mcp add atlassian --url https://mcp.atlassian.com/v1/mcp
   ```
6. `chmod +x .claude/hooks-scripts/*.sh` (already set, but git/zip may
   reset the bit on some platforms — re-run if hooks silently no-op).
7. Run `claude` in that terminal. Sign in with your Anthropic account
   (Pro/Max/Team/Enterprise — no API key needed) the first time.
8. Sanity-check the project loaded: type `/agents` to see the 9 agents
   listed, and `/` to see the 9 commands (`run-sdlc` + the 8 phase
   commands) in the menu.

## Running the pipeline

**Easiest: let the orchestrator drive.**
```
/run-sdlc PROJ-123
```
(or `/run-sdlc "As a backend developer, I want ..."` to paste a story
directly). This runs the main session — not a subagent, since subagents
can't launch other subagents — through all 8 phases, delegating to each
phase agent and `sdlc-checkgate` in turn, and pausing for your explicit
"continue" after every gate before moving on. It will stop and ask before
implementing each task, and before actually opening a PR.

**Or run phases one at a time** for finer control — each will refuse to
run if the previous phase's checkgate hasn't recorded `Verdict: PASS`
(enforced by a `PreToolUse` hook — not just "does the file exist," but
"did the independent gate agent confirm it's good"):

```
/requirements PROJ-123
/architecture
/design-review
/impl-plan
/implement T-1
/implement T-2                # ...repeat per task
/review
/verify
/pr
```

Each command runs its phase agent, then automatically runs
`sdlc-checkgate` against the result, then reports the verdict. A FAIL
blocks the next command until you fix it and re-run.

## What's in here

```
CLAUDE.md                        overall instructions + phase/artifact/gate map
.claude/agents/                  8 phase agents (one per SDLC step) +
                                  1 shared sdlc-checkgate verifier agent
.claude/commands/                run-sdlc orchestrator + 8 phase commands,
                                  each chaining phase-agent -> checkgate
.claude/skills/                  6 reusable skills (Jira fetch, doc templates,
                                  review checklist, verification, PR writer,
                                  phase-gate-criteria)
.claude/settings.json            hooks: gate-verdict-gating + auto-test-on-edit
.claude/hooks-scripts/           the two hook shell scripts
docs/                            generated SDLC artifacts land here
docs/.gates/                     checkgate verdict files land here
src/, tests/                     the actual tool implementation lands here
```
