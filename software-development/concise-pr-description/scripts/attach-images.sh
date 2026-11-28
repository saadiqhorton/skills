#!/bin/sh
# attach-images.sh - turn before-N.png / after-N.png into a PR's Before/After markdown.
# POSIX sh. Needs git; gh optional.
#
# Usage: sh scripts/attach-images.sh [gh|branch|print] [options]
#   gh      (default when gh >= 2.99) print the tables with local paths plus the
#           `gh pr create/edit --attach` flags; gh uploads the files and rewrites the paths.
#   branch  put the images on an orphan branch (ThePrimeagen's pr-assets pattern) and print
#           tables with https://github.com/OWNER/REPO/blob/BRANCH/FILE?raw=true URLs.
#           Dry run unless --push is given. Pushing makes the images public on public repos.
#   print   print the tables for images already hosted at --url-base URL.
# Options
#   --dir DIR          image folder (default: .pr-assets/<current branch>)
#   --remote NAME      branch mode: remote to push to (default: origin; use your fork)
#   --branch NAME      branch mode: assets branch (default: pr-assets/<current branch>)
#   --url-base URL     override the URL prefix (print mode, or a non-GitHub remote)
#   --push             branch mode: really push (otherwise only show what would happen)
#   --force            branch mode: replace an existing assets branch
# Output: markdown on stdout; notes and commands on stderr.

set -u
mode=""; dir=""; remote=origin; abranch=""; urlbase=""; push=0; force=0
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    gh|branch|print) mode=$1; shift ;;
    --dir) dir=$2; shift 2 ;;
    --remote) remote=$2; shift 2 ;;
    --branch) abranch=$2; shift 2 ;;
    --url-base) urlbase=$2; shift 2 ;;
    --push) push=1; shift ;;
    --force) force=1; shift ;;
    *) echo "attach-images.sh: unknown argument: $1 (try --help)" >&2; exit 2 ;;
  esac
done
note() { printf '%s\n' "$*" >&2; }
die() { printf 'attach-images.sh: error: %s\n' "$*" >&2; exit 1; }

git rev-parse --git-dir >/dev/null 2>&1 || die "run inside the git repository"
slug=$(git rev-parse --abbrev-ref HEAD | tr -c 'A-Za-z0-9._-' '-' | sed 's/-*$//')
[ -n "$dir" ] || dir=".pr-assets/$slug"
[ -d "$dir" ] || die "no image folder $dir (capture first: scripts/capture.sh before-after ...)"
pngs() { for p in "$dir"/*.png; do [ -e "$p" ] && basename "$p"; done; }
[ -n "$(pngs)" ] || die "no PNGs in $dir"

gh_ok() {
  command -v gh >/dev/null 2>&1 || return 1
  v=$(gh --version 2>/dev/null | sed -n 's/^gh version \([0-9]*\)\.\([0-9]*\).*/\1 \2/p')
  maj=${v%% *}; min=${v#* }
  [ -n "$v" ] || return 1
  [ "$maj" -gt 2 ] || { [ "$maj" -eq 2 ] && [ "$min" -ge 99 ]; }
}
if [ -z "$mode" ]; then
  if gh_ok; then mode=gh; else mode=branch; note "gh >= 2.99 not found (it adds --attach); using branch mode"; fi
fi

# ---- build URL for one file ----
url_for() {  # $1 file name
  case "$mode" in
    gh) printf '%s/%s' "$dir" "$1" ;;
    print|branch) printf '%s/%s%s' "$urlbase" "$1" "$rawq" ;;
  esac
}

rawq=""
if [ "$mode" = branch ]; then
  [ -n "$abranch" ] || abranch="pr-assets/$slug"
  if [ -z "$urlbase" ]; then
    r=$(git remote get-url "$remote" 2>/dev/null) || die "no remote '$remote' (add your fork: git remote add fork <url>)"
    case "$r" in
      https://github.com/*) ownrepo=${r#https://github.com/} ;;
      ssh://git@github.com/*) ownrepo=${r#ssh://git@github.com/} ;;
      git@github.com:*) ownrepo=${r#git@github.com:} ;;
      *) ownrepo="" ;;
    esac
    ownrepo=${ownrepo%.git}; ownrepo=${ownrepo%/}
    [ -n "$ownrepo" ] || die "remote '$remote' is not on github.com; pass --url-base"
    urlbase="https://github.com/$ownrepo/blob/$abranch"
    rawq="?raw=true"
    if command -v gh >/dev/null 2>&1; then
      vis=$(gh repo view "$ownrepo" --json visibility -q .visibility 2>/dev/null || true)
      case "$vis" in
        PUBLIC) note "note: $ownrepo is PUBLIC; anyone can see these images. Crop out or blur secrets, tokens, emails, hostnames." ;;
        PRIVATE|INTERNAL) note "note: $ownrepo is $vis; only people with access can see the images (fine for reviewers)." ;;
      esac
    fi
  fi
elif [ "$mode" = print ]; then
  [ -n "$urlbase" ] || die "print mode needs --url-base"
fi

# ---- push (branch mode) ----
if [ "$mode" = branch ]; then
  files=$(pngs)
  list=""
  for f in $files; do
    blob=$(git hash-object -w "$dir/$f") || die "git hash-object failed for $f"
    list="$list$(printf '100644 blob %s\t%s' "$blob" "$f")
"
  done
  tree=$(printf '%s' "$list" | git mktree) || die "git mktree failed"
  commit=$(git commit-tree "$tree" -m "Screenshots for $slug") || die "git commit-tree failed"
  spec="$commit:refs/heads/$abranch"; [ "$force" = 1 ] && spec="+$spec"
  if [ "$push" = 1 ]; then
    git push -q "$remote" "$spec" || die "push failed (branch exists? add --force to replace it)"
    note "pushed $(echo "$files" | wc -w | tr -d ' ') image(s) to $remote $abranch (orphan commit ${commit%"${commit#???????}"})"
  else
    note "dry run: would run  git push $remote $spec"
    note "         re-run with --push once the user agrees (images become visible to anyone who can see $remote)"
  fi
fi

# ---- markdown ----
pair() {  # $1 n
  b="before-$1.png"; a="after-$1.png"
  bu="_missing_"; au="_missing_"
  [ -e "$dir/$b" ] && bu="![before]($(url_for "$b"))"
  [ -e "$dir/$a" ] && au="![after]($(url_for "$a"))"
  printf '| Before | After |\n|---|---|\n| %s | %s |\n' "$bu" "$au"
}
ns=$(pngs | sed -n -e 's/^before-\([0-9][0-9]*\)\.png$/\1/p' -e 's/^after-\([0-9][0-9]*\)\.png$/\1/p' | sort -n | uniq)
first=1
for n in $ns; do
  if [ "$first" = 1 ]; then printf '## Screenshots\n\n'; pair "$n"; first=0
    more=0; for m in $ns; do [ "$m" != "$n" ] && more=1; done
    [ "$more" = 1 ] && printf '\n## More cases\n'
  else printf '\n**<what case %s shows>**\n\n' "$n"; pair "$n"; fi
done
others=$(pngs | grep -v -E '^(before|after)-[0-9]+\.png$')
for o in $others; do printf '\n![%s](%s)\n' "${o%.png}" "$(url_for "$o")"; done

if [ "$mode" = gh ]; then
  flags=""; for f in $(pngs); do flags="$flags --attach $dir/$f"; done
  note ""
  note "Save the body (with these tables) as pr-body.md in the repo root, then:"
  note "  new PR:      gh pr create --title \"<title>\" --body-file pr-body.md$flags"
  note "  existing PR: gh pr edit <number> --body-file pr-body.md$flags"
  note "gh uploads each file to GitHub and swaps the local paths for the uploaded URLs."
  note "Only run these when the user asked you to open or edit the PR."
fi
