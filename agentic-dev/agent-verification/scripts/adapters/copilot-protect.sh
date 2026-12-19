#!/usr/bin/env bash
# copilot-protect.sh - GitHub Copilot preToolUse adapter (camelCase event name).
# Reads toolArgs, which the docs type as unknown. If it arrives as a JSON string,
# parse it. Look for a path in path, filePath, or file_path; if none is found,
# do not block here and rely on the git pre-commit hook, CI, and review.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
INPUT=$(cat)
ARGS=$(printf '%s' "$INPUT" | "$HERE/json-field.sh" toolArgs) || { echo "preToolUse hook: can't read input" >&2; exit 1; }
FILE=$(printf '%s' "$ARGS" | python3 -c '
import json, sys
raw = sys.stdin.read().strip()
try:
    v = json.loads(raw)
except Exception:
    sys.exit(0)
if isinstance(v, str):
    try:
        v = json.loads(v)
    except Exception:
        sys.exit(0)
if isinstance(v, dict):
    for k in ("path", "filePath", "file_path"):
        if isinstance(v.get(k), str):
            print(v[k]); break
' 2>/dev/null || true)
[ -z "$FILE" ] && exit 0
if MSG=$("$HERE/../protect-tests.sh" "$FILE" 2>&1); then exit 0; fi
MSG="$MSG" python3 -c 'import json,os; print(json.dumps({"permissionDecision": "deny", "permissionDecisionReason": os.environ["MSG"].strip()}))'
exit 0
