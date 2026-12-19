#!/usr/bin/env bash
# protect-tests.sh - harness-neutral check: do these paths touch protected tests?
#
# Usage:
#   protect-tests.sh PATH [PATH...]        check the given paths
#   protect-tests.sh --patch FILE|-        check the file headers of an apply_patch-style patch
#   protect-tests.sh --staged              check files staged for commit (git)
#
# Exit: 0 = no protected path, 2 = protected path (reason on stderr), 1 = usage/input error.
# Override the patterns with PROTECT_TESTS_PATTERNS=/path/to/file (one extended regex per line).
# Set ALLOW_PROTECTED_TEST_EDITS=1 to allow protected paths (for example an approved test change).
set -uo pipefail

usage() { sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; }

if [ "$#" -eq 0 ]; then usage >&2; exit 1; fi

if [ -n "${PROTECT_TESTS_PATTERNS:-}" ] && [ -r "${PROTECT_TESTS_PATTERNS:-}" ]; then
  mapfile -t PATTERNS < <(grep -v '^[[:space:]]*\(#\|$\)' "$PROTECT_TESTS_PATTERNS")
else
  PATTERNS=(
    '(^|/)tests?/'
    '(^|/)e2e/'
    '(^|/)__tests__/'
    '\.(test|spec)\.[cm]?[jt]sx?$'
    '(^|/)test_[^/]*\.py$'
    '_test\.(py|go)$'
  )
fi

PATHS=()
case "$1" in
  --patch)
    src=${2:-}
    [ -n "$src" ] || { echo "protect-tests.sh: --patch needs FILE or -" >&2; exit 1; }
    if [ "$src" = "-" ]; then text=$(cat); else text=$(cat -- "$src") || exit 1; fi
    while IFS= read -r line; do
      PATHS+=("$(printf '%s' "$line" | sed -E 's/^\*\*\* (Add|Update|Delete) File: //; s/^\*\*\* Move to: //')")
    done < <(printf '%s\n' "$text" | grep -E '^\*\*\* (Add|Update|Delete) File: |^\*\*\* Move to: ')
    ;;
  --staged)
    while IFS= read -r -d '' p; do PATHS+=("$p"); done < <(git diff --cached --name-only --diff-filter=ACMRD -z)
    ;;
  -h|--help)
    usage; exit 0 ;;
  *)
    PATHS=("$@") ;;
esac

if [ "${ALLOW_PROTECTED_TEST_EDITS:-}" = "1" ]; then
  exit 0
fi

blocked=0
for p in "${PATHS[@]}"; do
  p=${p//\\//}   # normalize Windows separators
  for pattern in "${PATTERNS[@]}"; do
    if printf '%s' "$p" | grep -Eq -- "$pattern"; then
      echo "Protected test path: $p (matches '$pattern'). Ask the user before changing tests." >&2
      blocked=1
      break
    fi
  done
done

[ "$blocked" -eq 1 ] && exit 2
exit 0
