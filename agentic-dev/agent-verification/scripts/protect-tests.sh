#!/usr/bin/env bash
# protect-tests.sh - harness-neutral check: do these paths touch protected files?
# Protected by default: test and e2e paths, .agent-gate, the copied
# agent-verification scripts folder, harness hook configs, and CODEOWNERS.
#
# Usage:
#   protect-tests.sh PATH [PATH...]        check the given paths
#   protect-tests.sh --patch FILE|-        check the file headers of an apply_patch-style patch
#   protect-tests.sh --staged              check files staged for commit (git, renames split)
#
# Exit: 0 = nothing protected, 2 = protected path (reason on stderr), 1 = usage/input error.
# Paths are matched relative to the repo root: git rev-parse --show-toplevel,
# else $CLAUDE_PROJECT_DIR, else the current directory.
# Extra patterns: PROTECT_TESTS_PATTERNS=/path/to/file, else .agent-protect in the
# repo root (one extended regex per line, # comments allowed). Use it for
# package.json, test runner configs, and the gate script.
# Set ALLOW_PROTECTED_TEST_EDITS=1 to allow protected paths (for example an approved change).
set -uo pipefail

usage() { sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//'; }

if [ "$#" -eq 0 ]; then usage >&2; exit 1; fi

ROOT=$(git rev-parse --show-toplevel 2>/dev/null || true)
[ -n "$ROOT" ] || ROOT=${CLAUDE_PROJECT_DIR:-$PWD}
ROOT=${ROOT%/}

PATTERNS=(
  # tests
  '(^|/)tests?/'
  '(^|/)e2e/'
  '(^|/)spec/'
  '(^|/)__tests__/'
  '\.(test|spec)\.[cm]?[jt]sx?$'
  '(^|/)test_[^/]*\.py$'
  '_test\.(py|go)$'
  '_spec\.rb$'
  # the gate and its tooling
  '(^|/)\.agent-gate$'
  '(^|/)\.agent-protect$'
  '(^|/)agent-verification/scripts/'
  # harness hook configs
  '(^|/)\.claude/settings[^/]*\.json$'
  '(^|/)\.codex/(hooks\.json|config\.toml)$'
  '(^|/)\.gemini/settings\.json$'
  '(^|/)\.github/hooks/'
  '(^|/)\.cursor/hooks\.json$'
  '(^|/)\.opencode/plugins?/'
  # review enforcement
  '(^|/)CODEOWNERS$'
)

EXTRA=""
if [ -n "${PROTECT_TESTS_PATTERNS:-}" ] && [ -r "${PROTECT_TESTS_PATTERNS:-}" ]; then
  EXTRA=$PROTECT_TESTS_PATTERNS
elif [ -r "$ROOT/.agent-protect" ]; then
  EXTRA="$ROOT/.agent-protect"
fi
if [ -n "$EXTRA" ]; then
  while IFS= read -r line; do PATTERNS+=("$line"); done < <(grep -v '^[[:space:]]*\(#\|$\)' "$EXTRA")
fi

# If .agent-gate runs a script from the repo (bash ./gate.sh, ./scripts/check.sh,
# sh tools/check.sh), protect that script too.
if [ -s "$ROOT/.agent-gate" ]; then
  gate_line=$(head -n 1 "$ROOT/.agent-gate")
  for tok in $gate_line; do
    tok=${tok#./}
    case "$tok" in
      *[*?\[]*) continue ;;
    esac
    if [ -f "$ROOT/$tok" ]; then
      PATTERNS+=("(^|/)$(printf '%s' "$tok" | sed 's/[.[*^$]/\\&/g')$")
    fi
  done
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
    while IFS= read -r -d '' p; do PATHS+=("$p"); done < <(git diff --cached --name-only --no-renames -z)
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
  root_n=${ROOT//\\//}
  # Make relative paths (including ../../x from a subfolder) absolute, then
  # collapse . and .. so matching always sees the path inside the repo.
  case "$p" in
    /*|[A-Za-z]:/*) ;;
    *) p="$PWD/$p" ;;
  esac
  norm=""; IFS=/ read -r -a parts <<< "$p"
  stack=()
  for part in "${parts[@]}"; do
    case "$part" in
      ''|.) ;;
      ..) [ "${#stack[@]}" -gt 0 ] && unset 'stack[${#stack[@]}-1]' ;;
      *) stack+=("$part") ;;
    esac
  done
  for part in "${stack[@]}"; do norm="$norm/$part"; done
  case "$p" in [A-Za-z]:/*) ;; *) p=$norm ;; esac
  case "$p" in
    "$root_n"/*) p=${p#"$root_n"/} ;;
  esac
  for pattern in "${PATTERNS[@]}"; do
    if printf '%s' "$p" | grep -Eq -- "$pattern"; then
      echo "Protected path: $p (matches '$pattern'). Ask the user before changing tests, the gate, hook configs, or CODEOWNERS." >&2
      blocked=1
      break
    fi
  done
done

[ "$blocked" -eq 1 ] && exit 2
exit 0
