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

# Protect what the gate command runs: a script in the repo (bash ./gate.sh,
# ./scripts/check.sh), and the file that defines the command for package
# runners (npm/pnpm/yarn/bun -> package.json), make (-> Makefile), just, task,
# and similar.
if [ -f "$ROOT/.agent-gate" ]; then
  gate_line=""
  while IFS= read -r line || [ -n "$line" ]; do
    line=${line#"${line%%[![:space:]]*}"}
    line=${line%"${line##*[![:space:]]}"}
    case "$line" in ''|'#'*) continue ;; esac
    gate_line=$line
    break
  done < "$ROOT/.agent-gate"
  add_existing() {
    local f
    for f in "$@"; do
      if [ -e "$ROOT/$f" ]; then
        PATTERNS+=("(^|/)$(printf '%s' "$f" | sed 's/[.[*^$]/\\&/g')$")
      fi
    done
  }
  # Look at each command in a chain (a && b; c || d).
  chain=$(printf '%s' "$gate_line" | sed -E 's/(\&\&|\|\||;)/\n/g')
  while IFS= read -r cmd; do
    read -r -a words <<< "$cmd"
    i=0
    while [ "$i" -lt "${#words[@]}" ]; do
      case "${words[$i]}" in [A-Za-z_]*=*) i=$((i+1)) ;; *) break ;; esac
    done
    [ "$i" -lt "${#words[@]}" ] || continue
    case "${words[$i]}" in
      npm|pnpm|yarn|bun) add_existing package.json ;;
      make|gmake) add_existing Makefile makefile GNUmakefile ;;
      just) add_existing justfile Justfile .justfile ;;
      task) add_existing Taskfile.yml Taskfile.yaml Taskfile.dist.yml ;;
      cargo) add_existing Cargo.toml ;;
      tox) add_existing tox.ini ;;
      pytest) add_existing pytest.ini pyproject.toml setup.cfg ;;
      uv) add_existing pyproject.toml ;;
      poetry) add_existing pyproject.toml ;;
      composer) add_existing composer.json ;;
      bundle|rake) add_existing Rakefile rakefile Gemfile ;;
      deno) add_existing deno.json deno.jsonc ;;
      mise) add_existing .mise.toml mise.toml .mise/config.toml ;;
    esac
    for tok in "${words[@]}"; do
      tok=${tok#./}
      case "$tok" in
        *[*?\[]*|'') continue ;;
      esac
      if [ -f "$ROOT/$tok" ]; then
        PATTERNS+=("(^|/)$(printf '%s' "$tok" | sed 's/[.[*^$]/\\&/g')$")
      fi
    done
  done <<< "$chain"
fi

# resolve_path PATH: print PATH with symlinks resolved, even if the last
# components do not exist yet. Uses realpath -m (GNU), else python3, else a
# bash fallback that follows symlinks with readlink (macOS).
resolve_path() {
  local target=$1
  if realpath -m / >/dev/null 2>&1; then
    realpath -m -- "$target" && return 0
  fi
  if command -v python3 >/dev/null 2>&1; then
    python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$target" && return 0
  fi
  local dir base rest="" link hops=0
  while [ ! -e "$target" ] && [ "$target" != / ]; do
    base=${target##*/}
    rest="/$base$rest"
    target=${target%/*}
    [ -n "$target" ] || target=/
  done
  while [ -L "$target" ] && [ "$hops" -lt 40 ]; do
    hops=$((hops+1))
    link=$(readlink "$target")
    case "$link" in
      /*) target=$link ;;
      *) dir=${target%/*}; target="${dir:-/}/$link" ;;
    esac
  done
  if [ -d "$target" ]; then
    target=$(cd "$target" 2>/dev/null && pwd -P) || target=/
  else
    dir=${target%/*}; base=${target##*/}
    dir=$(cd "${dir:-/}" 2>/dev/null && pwd -P) || dir="${target%/*}"
    target="${dir%/}/$base"
  fi
  target="$target$rest"
  # collapse . and ..
  local norm="" part
  local -a parts stack=()
  IFS=/ read -r -a parts <<< "$target"
  for part in "${parts[@]}"; do
    case "$part" in
      ''|.) ;;
      ..) [ "${#stack[@]}" -gt 0 ] && unset 'stack[${#stack[@]}-1]' ;;
      *) stack+=("$part") ;;
    esac
  done
  for part in "${stack[@]}"; do norm="$norm/$part"; done
  printf '%s\n' "${norm:-/}"
}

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
  # Also match where the path really leads: a source-named symlink that points
  # at a test (or at the gate) is protected too.
  resolved=""
  real=$(resolve_path "$ROOT/$p")
  root_real=$(resolve_path "$ROOT")
  case "$real" in
    "$root_real"/*) resolved=${real#"$root_real"/} ;;
  esac
  for pattern in "${PATTERNS[@]}"; do
    if printf '%s' "$p" | grep -Eiq -- "$pattern" ||
       { [ -n "$resolved" ] && [ "$resolved" != "$p" ] && printf '%s' "$resolved" | grep -Eiq -- "$pattern"; }; then
      [ "$resolved" = "$p" ] || [ -z "$resolved" ] || p="$p -> $resolved"
      echo "Protected path: $p (matches '$pattern'). Ask the user before changing tests, the gate, hook configs, or CODEOWNERS." >&2
      blocked=1
      break
    fi
  done
done

[ "$blocked" -eq 1 ] && exit 2
exit 0
