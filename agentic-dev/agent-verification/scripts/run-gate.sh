#!/usr/bin/env bash
# run-gate.sh - harness-neutral: run the one gate command and report pass or fail.
#
# Usage: run-gate.sh [GATE COMMAND]
#   The command comes from the argument, else $GATE_CMD, else the first line of
#   .agent-gate in $GATE_ROOT (or the current directory), else "npm run check".
#   Runs in $GATE_ROOT if set, else the current directory.
#
# Exit: the gate's own exit status (0 = pass). On failure, prints the last 40
# output lines to stderr so the caller can feed them back to the agent.
set -uo pipefail

cd "${GATE_ROOT:-.}" || { echo "run-gate.sh: cannot cd to $GATE_ROOT" >&2; exit 1; }

if [ "$#" -gt 0 ]; then
  GATE="$*"
elif [ -n "${GATE_CMD:-}" ]; then
  GATE=$GATE_CMD
elif [ -s .agent-gate ]; then
  GATE=$(head -n 1 .agent-gate)
else
  GATE="npm run check"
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
