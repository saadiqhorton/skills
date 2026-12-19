#!/usr/bin/env bash
# stop-gate.sh - end-of-turn adapter for Claude Code (Stop), Codex (Stop),
# Gemini CLI (AfterAgent), and GitHub Copilot (agentStop).
#
# Usage: stop-gate.sh HARNESS [GATE COMMAND]
#   HARNESS: claude | codex | gemini | copilot
# Reads the hook JSON on stdin. If its loop flag is true, exits 0 (no loop).
# Otherwise runs run-gate.sh; on failure returns the harness's "keep going"
# decision with the failure output as the reason.
# Project root: $GATE_ROOT, else $CLAUDE_PROJECT_DIR (Claude Code, and Gemini's
# compatibility alias), else $GEMINI_PROJECT_DIR, else the current directory.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
HARNESS=${1:-}
shift || true
case "$HARNESS" in claude|codex|gemini|copilot) ;; *) echo "stop-gate.sh: HARNESS must be claude, codex, gemini, or copilot" >&2; exit 1 ;; esac

INPUT=$(cat)
FLAG=stop_hook_active
ACTIVE=$(printf '%s' "$INPUT" | "$HERE/json-field.sh" "$FLAG" || true)
if [ "$ACTIVE" = "true" ]; then
  exit 0
fi

export GATE_ROOT=${GATE_ROOT:-${CLAUDE_PROJECT_DIR:-${GEMINI_PROJECT_DIR:-.}}}
if ERR=$("$HERE/../run-gate.sh" "$@" 2>&1 >/dev/null); then
  exit 0
fi

emit() {
  # emit JSON via jq or python3
  if command -v jq >/dev/null 2>&1; then
    jq -n --arg r "$ERR" "$1"
  else
    R="$ERR" python3 -c "import json,os; r=os.environ['R']; print(json.dumps($2))"
  fi
}
case "$HARNESS" in
  claude|codex|copilot) emit '{decision: "block", reason: $r}' '{"decision": "block", "reason": r}' ;;
  gemini) emit '{decision: "deny", reason: $r}' '{"decision": "deny", "reason": r}' ;;
esac
exit 0
