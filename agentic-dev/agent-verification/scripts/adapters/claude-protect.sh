#!/usr/bin/env bash
# claude-protect.sh - Claude Code PreToolUse adapter (matcher Edit|Write).
# Reads the hook JSON on stdin, takes tool_input.file_path, and calls protect-tests.sh.
# Exit 2 blocks the edit; stderr is shown to Claude as the reason.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
INPUT=$(cat)
if ! FILE=$(printf '%s' "$INPUT" | "$HERE/json-field.sh" tool_input file_path); then
  echo "Blocked: can't read hook input" >&2
  exit 2
fi
[ -z "$FILE" ] && exit 0
"$HERE/../protect-tests.sh" "$FILE"
