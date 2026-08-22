#!/usr/bin/env bash
# Blocks a slash command from running unless its predecessor phase's
# checkgate actually recorded a PASS verdict - not just "the file
# exists" but "an independent gate agent confirmed it's good." Reads
# the tool input JSON from stdin (Claude Code hook convention) and
# inspects the prompt/command name.
set -euo pipefail

INPUT=$(cat)
COMMAND=$(echo "$INPUT" | grep -o '"prompt"[^,}]*' || true)

require_gate() {
  local gate_file="$1" phase="$2"
  if [[ ! -f "$gate_file" ]]; then
    echo "BLOCKED: $phase requires a passed checkgate at $gate_file, which does not exist yet. Run the prior phase's slash command first (it runs the checkgate automatically)." >&2
    exit 2
  fi
  if ! grep -q "Verdict: PASS" "$gate_file"; then
    echo "BLOCKED: $phase requires $gate_file to show 'Verdict: PASS'. It currently does not - fix the blocking issues listed there and re-run the prior phase's command." >&2
    exit 2
  fi
}

# implementation gate is per-task-id, so require at least one PASS
# among docs/.gates/implementation-*.gate.md before /review can run
require_any_implementation_gate() {
  shopt -s nullglob
  local gates=(docs/.gates/implementation-*.gate.md)
  shopt -u nullglob
  if [[ ${#gates[@]} -eq 0 ]]; then
    echo "BLOCKED: /review requires at least one passed implementation checkgate (docs/.gates/implementation-<task-id>.gate.md). Run /implement <task-id> first." >&2
    exit 2
  fi
  for g in "${gates[@]}"; do
    if grep -q "Verdict: PASS" "$g"; then
      return 0
    fi
  done
  echo "BLOCKED: /review requires at least one implementation checkgate showing 'Verdict: PASS'. All current implementation gates are FAIL - fix and re-run /implement." >&2
  exit 2
}

case "$COMMAND" in
  *"/architecture"*)   require_gate "docs/.gates/requirements.gate.md" "/architecture" ;;
  *"/design-review"*)  require_gate "docs/.gates/architecture.gate.md" "/design-review" ;;
  *"/impl-plan"*)       require_gate "docs/.gates/design-review.gate.md" "/impl-plan" ;;
  *"/implement"*)       require_gate "docs/.gates/impl-plan.gate.md" "/implement" ;;
  *"/review"*)          require_any_implementation_gate ;;
  *"/verify"*)          require_gate "docs/.gates/review.gate.md" "/verify" ;;
  *"/pr"*)              require_gate "docs/.gates/verify.gate.md" "/pr" ;;
esac

exit 0
