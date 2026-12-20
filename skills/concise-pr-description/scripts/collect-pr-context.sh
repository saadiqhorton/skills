#!/bin/sh
# collect-pr-context.sh - print what an agent needs to write a PR description.
# POSIX sh. Needs git. Uses gh when it is installed and signed in.
#
# Usage: sh scripts/collect-pr-context.sh [BASE_REF]
#   BASE_REF  branch or ref to compare against (default: detected).
# Output: sections that start with "== NAME ==".
#
# The base's remote branch is fetched first (best effort, time limit
# COLLECT_FETCH_TIMEOUT seconds, default 20; COLLECT_NO_FETCH=1 skips it).
# Apart from updating that remote-tracking ref, the script only reads.
# It warns when the fetch fails, when the local base was stale or behind,
# and lists each commit with [unpushed] when it is not on the branch's
# upstream, plus [unrelated?] when it looks like it came from elsewhere.

set -u

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
fi

if ! git rev-parse --git-dir >/dev/null 2>&1; then
  echo "error: not inside a git repository. cd into the repo and run again." >&2
  exit 2
fi

have_gh=0
if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
  have_gh=1
fi

branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo HEAD)

# Pick the base: argument, open PR's base, origin/HEAD, then main/master.
base="${1:-}"
if [ -z "$base" ] && [ "$have_gh" -eq 1 ]; then
  b=$(gh pr view --json baseRefName -q .baseRefName 2>/dev/null || true)
  [ -n "$b" ] && base="origin/$b"
fi
if [ -z "$base" ]; then
  b=$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null || true)
  [ -n "$b" ] && base="$b"
fi
if [ -z "$base" ]; then
  for c in origin/main origin/master main master; do
    if git rev-parse --verify --quiet "$c" >/dev/null; then base="$c"; break; fi
  done
fi
if [ -z "$base" ] || ! git rev-parse --verify --quiet "$base^{commit}" >/dev/null; then
  echo "error: could not find a base branch. Pass one, e.g.: sh $0 origin/main" >&2
  exit 2
fi

short() { git rev-parse --short "$1" 2>/dev/null || echo "$1"; }

# Run a command with a time limit (portable: uses timeout when present).
run_limited() {
  secs=$1; shift
  if command -v timeout >/dev/null 2>&1; then timeout "$secs" "$@"; return $?; fi
  "$@" &
  p=$!
  ( sleep "$secs"; kill "$p" 2>/dev/null ) >/dev/null 2>&1 &
  w=$!
  wait "$p"; rc=$?
  kill "$w" 2>/dev/null; wait "$w" 2>/dev/null
  return $rc
}

# Work out which remote branch the base tracks.
# remote_base is the remote-tracking ref the comparison uses, if any.
remote_base=""
fetch_remote=""
fetch_branch=""
if full=$(git rev-parse --symbolic-full-name "$base" 2>/dev/null) && [ -n "$full" ]; then
  case "$full" in
    refs/remotes/*)
      rest=${full#refs/remotes/}
      fetch_remote=${rest%%/*}
      fetch_branch=${rest#*/}
      remote_base="$full"
      ;;
    refs/heads/*)
      lb=${full#refs/heads/}
      up=$(git rev-parse --symbolic-full-name "$lb@{upstream}" 2>/dev/null || true)
      case "$up" in
        refs/remotes/*)
          rest=${up#refs/remotes/}
          fetch_remote=${rest%%/*}
          fetch_branch=${rest#*/}
          remote_base="$up"
          ;;
        *)
          if git rev-parse --verify --quiet "refs/remotes/origin/$lb" >/dev/null; then
            fetch_remote=origin; fetch_branch=$lb; remote_base="refs/remotes/origin/$lb"
          fi
          ;;
      esac
      ;;
  esac
fi

base_before=$(git rev-parse "$base")
fetch_note=""
warnings=""
add_warning() { warnings="${warnings}warning: $*
"; }

if [ -z "$fetch_remote" ]; then
  fetch_note="not fetched ($base is not a remote-tracking branch and has no upstream)"
elif [ "${COLLECT_NO_FETCH:-0}" = 1 ]; then
  fetch_note="skipped (COLLECT_NO_FETCH=1)"
else
  if run_limited "${COLLECT_FETCH_TIMEOUT:-20}" git fetch --quiet "$fetch_remote" "$fetch_branch" >/dev/null 2>&1; then
    fetch_note="fetched $fetch_remote/$fetch_branch"
  else
    fetch_note="FAILED to fetch $fetch_remote/$fetch_branch (offline, timeout, or no such branch)"
    add_warning "could not fetch $fetch_remote/$fetch_branch; $base may be stale."
  fi
fi

base_after=$(git rev-parse "$base")
compare="$base"
compare_sha=$base_after

# A local base branch: compare against the fresh remote copy when it is ahead.
if [ -n "$remote_base" ] && [ "$remote_base" != "${full:-}" ]; then
  rsha=$(git rev-parse "$remote_base")
  if [ "$rsha" != "$base_after" ]; then
    if git merge-base --is-ancestor "$base_after" "$rsha"; then
      add_warning "local $base ($(short "$base_after")) is behind ${remote_base#refs/remotes/} ($(short "$rsha")); comparing against ${remote_base#refs/remotes/}."
      compare="${remote_base#refs/remotes/}"
      compare_sha=$rsha
    elif ! git merge-base --is-ancestor "$rsha" "$base_after"; then
      add_warning "local $base ($(short "$base_after")) and ${remote_base#refs/remotes/} ($(short "$rsha")) have diverged."
    fi
  fi
fi
if [ "$base_before" != "$base_after" ]; then
  add_warning "local $base was stale: $(short "$base_before") before the fetch, $(short "$base_after") after."
fi

mb=$(git merge-base "$compare_sha" HEAD 2>/dev/null || true)
if [ -z "$mb" ]; then
  echo "error: $compare and HEAD share no history. Pass a different base." >&2
  exit 2
fi
mb_before=$(git merge-base "$base_before" HEAD 2>/dev/null || true)
if [ -n "$mb_before" ] && [ "$mb_before" != "$mb" ]; then
  add_warning "merge-base with the old $base was $(short "$mb_before"); with the fresh base it is $(short "$mb"). The branch started from $(short "$mb")."
fi
if [ "$mb" != "$compare_sha" ]; then
  add_warning "$branch is not up to date with $compare ($(short "$compare_sha")); it branched at $(short "$mb"). Consider rebasing or merging $compare."
fi

# The branch's upstream, to tell pushed commits from unpushed ones.
upstream=$(git rev-parse --symbolic-full-name '@{upstream}' 2>/dev/null || true)
if [ -z "$upstream" ] && [ "$branch" != HEAD ] && git rev-parse --verify --quiet "refs/remotes/origin/$branch" >/dev/null; then
  upstream="refs/remotes/origin/$branch"
fi

# Other local branches that could explain a commit.
# Commits on the branch's own first-parent line are the branch's own work.
# Anything else in the range was brought in by a merge.
first_parent=" $(git rev-list --first-parent "$mb..HEAD" | tr '
' ' ') "

# On a detached HEAD the branch name is "HEAD", so the branch's own local
# branch would count as "another" branch. Skip the other-branch check there.
other_branches=""
if [ "$branch" != HEAD ]; then
  for ob in $(git for-each-ref --format='%(refname:short)' refs/heads); do
    [ "$ob" = "$branch" ] && continue
    # A branch that contains HEAD (a backup or a copy of this branch) holds
    # this PR's commits too, so it says nothing about where they came from.
    git merge-base --is-ancestor HEAD "$ob" && continue
    # So does a branch left at an earlier commit of this branch's own line.
    obtip=$(git rev-parse "$ob")
    case "$first_parent" in *" $obtip "*) continue ;; esac
    [ "$obtip" = "$mb" ] && continue
    other_branches="$other_branches $ob"
  done
fi


commits=""
unpushed=0
unrelated=0
for c in $(git rev-list --reverse "$mb..HEAD"); do
  flags=""
  if [ -n "$upstream" ]; then
    git merge-base --is-ancestor "$c" "$upstream" || { flags="$flags [unpushed]"; unpushed=$((unpushed + 1)); }
  else
    flags="$flags [unpushed]"; unpushed=$((unpushed + 1))
  fi
  reasons=""
  parents=""
  case "$first_parent" in
    *" $c "*) ;;
    *) parents=$(git rev-list --parents -n 1 "$c" | cut -d' ' -f2-) ;;
  esac
  for pp in $parents; do
    # Only for commits a merge brought in: a parent on the base's history that
    # is older than the merge-base means the merged branch started from an older base.
    if [ "$pp" != "$mb" ] && git merge-base --is-ancestor "$pp" "$compare_sha" && git merge-base --is-ancestor "$pp" "$mb"; then
      reasons="$reasons; starts from $(short "$pp"), older than the merge-base $(short "$mb")"
    fi
  done
  on=""
  for ob in $other_branches; do
    if git merge-base --is-ancestor "$c" "$ob"; then on="$on $ob"; fi
  done
  # Only mention other branches when the commit is not simply shared history
  # that every branch has; list at most three.
  if [ -n "$on" ]; then
    n=0; shown=""
    for ob in $on; do n=$((n + 1)); [ $n -le 3 ] && shown="$shown $ob"; done
    [ $n -gt 3 ] && shown="$shown and $((n - 3)) more"
    reasons="$reasons; also on local branch$([ $n -gt 1 ] && echo es)$shown"
  fi
  if [ -n "$reasons" ]; then flags="$flags [unrelated?${reasons}]"; unrelated=$((unrelated + 1)); fi
  subj=$(git log -1 --format=%s "$c")
  commits="$commits$(short "$c")$flags $subj
"
done

if [ -z "$upstream" ]; then
  add_warning "$branch has no upstream branch; every commit below is marked [unpushed]."
elif [ "$unpushed" -gt 0 ]; then
  add_warning "$unpushed commit(s) are not on ${upstream#refs/remotes/} (unpushed)."
fi
if [ "$unrelated" -gt 0 ]; then
  add_warning "$unrelated commit(s) look unrelated to this PR (marked [unrelated?]). Check they belong before describing them."
fi

echo "== BRANCH =="
echo "$branch"
echo
echo "== BASE =="
echo "$compare (merge-base $(short "$mb"))"; [ "$compare" = "$base" ] || echo "requested base: $base"
echo "fetch: $fetch_note"
[ -n "$upstream" ] && echo "upstream: ${upstream#refs/remotes/} ($(short "$upstream"))"
if [ -n "$warnings" ]; then printf '%s' "$warnings"; fi
echo
echo "== REPO CONVENTIONS =="
for t in .github/pull_request_template.md .github/PULL_REQUEST_TEMPLATE.md docs/pull_request_template.md pull_request_template.md; do
  [ -f "$t" ] && echo "PR template: $t (keep its required headings)"
done
if git log --format=%s -30 "$compare_sha" 2>/dev/null | grep -Eq '^(feat|fix|chore|docs|refactor|perf|test|build|ci)(\(.+\))?!?: '; then
  echo "Conventional Commit titles: yes"
else
  echo "Conventional Commit titles: no"
fi
echo
echo "== COMMITS (oldest first) =="
if [ -n "$commits" ]; then printf '%s' "$commits" | head -n 200; else echo "none"; fi
echo
echo "== COMMIT DETAILS (oldest first) =="
git log --reverse --format='--- %h %s%n%b' "$mb..HEAD" | sed '/^$/d' | head -n 200
echo
echo "== DIFFSTAT =="
git diff --stat "$mb" HEAD | tail -n 40
echo
echo "== FILES =="
git diff --name-status "$mb" HEAD | head -n 100
echo
echo "== UNCOMMITTED =="
if [ -n "$(git status --porcelain 2>/dev/null)" ]; then
  echo "warning: working tree has uncommitted changes (not in the PR):"
  git status --short | head -n 20
else
  echo "none"
fi
echo
echo "== ISSUE REFS =="
refs=$( { echo "$branch"; git log --format='%s %b' "$mb..HEAD"; } \
  | grep -oE '(#[0-9]+|[A-Z][A-Z0-9]+-[0-9]+)' | sort -u | tr '\n' ' ')
echo "${refs:-none found}"
echo
echo "== EXISTING PR =="
if [ "$have_gh" -eq 1 ]; then
  gh pr view --json number,url,title,isDraft -q '"#\(.number) \(.title) draft=\(.isDraft) \(.url)"' 2>/dev/null \
    || echo "none for this branch"
else
  echo "unknown (gh not installed or not signed in)"
fi
