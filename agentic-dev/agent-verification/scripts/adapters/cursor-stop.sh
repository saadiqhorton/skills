#!/usr/bin/env bash
# cursor-stop.sh - Cursor stop hook adapter.
# Usage: cursor-stop.sh [GATE COMMAND]
# Cursor sends loop_count (auto follow-ups so far). If it is above 0, exit 0 so
# the hook does not loop. On a failing gate, return {"followup_message": ...}.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
INPUT=$(cat)
COUNT=$(printf '%s' "$INPUT" | "$HERE/json-field.sh" loop_count || true)
if [ -n "$COUNT" ] && [ "$COUNT" != "0" ]; then
  exit 0
fi
export GATE_ROOT=${GATE_ROOT:-${CURSOR_PROJECT_DIR:-.}}
if ERR=$("$HERE/../run-gate.sh" "$@" 2>&1 >/dev/null); then
  exit 0
fi
if command -v jq >/dev/null 2>&1; then
  jq -n --arg r "$ERR" '{followup_message: $r}'
else
  R="$ERR" python3 -c 'import json,os; print(json.dumps({"followup_message": os.environ["R"]}))'
fi
exit 0
