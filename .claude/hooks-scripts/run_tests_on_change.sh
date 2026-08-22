#!/usr/bin/env bash
# PostToolUse hook: after any Write/Edit under src/ or tests/, run the
# test suite so failures surface immediately during Implementation,
# instead of only being caught later in the Verify phase.
set -uo pipefail

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | grep -o '"file_path"[^,}]*' | sed -E 's/.*:\s*"([^"]+)".*/\1/' || true)

if [[ "$FILE_PATH" == src/* || "$FILE_PATH" == tests/* ]]; then
  echo "Change detected in $FILE_PATH — running test suite..." >&2
  if [[ -f pytest.ini || -f pyproject.toml ]]; then
    pytest -q || echo "TESTS FAILED — fix before moving on." >&2
  elif [[ -f package.json ]]; then
    npm test --silent || echo "TESTS FAILED — fix before moving on." >&2
  fi
fi

exit 0
