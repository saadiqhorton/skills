#!/usr/bin/env bash
# gemini-protect.sh - Gemini CLI BeforeTool adapter (matcher write_file|replace).
# Reads tool_input.file_path. On a protected path prints {"decision":"deny"} and exits 0.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
INPUT=$(cat)
if ! FILE=$(printf '%s' "$INPUT" | "$HERE/json-field.sh" tool_input file_path); then
  echo '{"decision":"deny","reason":"Blocked: can'"'"'t read hook input"}'
  exit 0
fi
[ -z "$FILE" ] && exit 0
if MSG=$("$HERE/../protect-tests.sh" "$FILE" 2>&1); then exit 0; fi
if command -v jq >/dev/null 2>&1; then
  jq -n --arg r "$MSG" '{decision: "deny", reason: $r}'
else
  printf '%s' "$MSG" | python3 -c 'import json,sys; print(json.dumps({"decision": "deny", "reason": sys.stdin.read().strip()}))'
fi
exit 0
