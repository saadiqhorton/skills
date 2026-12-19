#!/usr/bin/env bash
# run-gate.sh - harness-neutral: run the one gate command and report pass or fail.
#
# Usage: run-gate.sh [GATE COMMAND]
#   The command comes from the argument, else $GATE_CMD, else the first line of
#   .agent-gate in the repo root. There is no built-in default.
#   Repo root: $GATE_ROOT, else git rev-parse --show-toplevel, else the cwd.
#
# Exit: the gate's own exit status (0 = pass); 3 = no gate configured.
# On failure, prints the last 40 output lines to stderr so the caller can feed
# them back to the agent.
set -uo pipefail

if [ -n "${GATE_ROOT:-}" ]; then
  ROOT=$GATE_ROOT
else
  ROOT=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
fi
cd "$ROOT" || { echo "run-gate.sh: cannot cd to $ROOT" >&2; exit 1; }

if [ "$#" -gt 0 ]; then
  GATE="$*"
elif [ -n "${GATE_CMD:-}" ]; then
  GATE=$GATE_CMD
elif [ -s .agent-gate ]; then
  GATE=$(head -n 1 .agent-gate)
else
  echo "No gate configured: write the command to .agent-gate (step 1)" >&2
  exit 3
fi

if OUT=$(bash -c "$GATE" 2>&1); then
  printf '%s\n' "$OUT"
  exit 0
else
  status=$?
fi
echo "Gate failed: $GATE (exit $status)" >&2
printf '%s\n' "$OUT" | tail -n 40 >&2
exit "$status"
