#!/usr/bin/env bash
# Regression tests for concise-pr-description scripts.
# Usage: bash scripts/tests/run.sh
# Needs git and a POSIX shell. Playwright checks run when Playwright is
# installed somewhere on this machine (PW_TEST_MODULE can point at it);
# otherwise they are skipped. Browser launch checks use whatever
# Playwright finds, so a missing system library shows up as a failure report.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
S=$(dirname "$HERE")
TMP=$(mktemp -d "${TMPDIR:-/tmp}/cpd-tests.XXXXXX")
trap 'rm -rf "$TMP"' EXIT
pass=0; fail=0; skip=0
ok()   { pass=$((pass + 1)); echo "ok - $1"; }
bad()  { fail=$((fail + 1)); echo "not ok - $1"; [ -n "${2:-}" ] && printf '%s\n' "$2" | sed 's/^/    /'; }
skip() { skip=$((skip + 1)); echo "skip - $1"; }
has()  { printf '%s\n' "$2" | grep -q -- "$3" && ok "$1" || bad "$1" "$2"; }
hasnt() { printf '%s\n' "$2" | grep -q -- "$3" && bad "$1" "$2" || ok "$1"; }
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@e GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@e

echo "# check-pr-body.sh: attribution footer"
body="$TMP/body.md"
cat > "$body" <<'MD'
Doctor now finds Playwright in pnpm workspaces and checks that Chromium launches.

## Before / After

| Before | After |
|---|---|
| `playwright` missing | `playwright: found in client/node_modules` |

## Reproduce

1. Run `capture.sh doctor` from the workspace root.
MD
printf '\n---\n\n\xf0\x9f\xa4\x96 Generated with [Some Agent](https://example.com/agent)\n' >> "$body"
out=$(cd "$TMP" && sh "$S/check-pr-body.sh" body.md); rc=$?
[ $rc -eq 0 ] && ok "robot attribution footer passes" || bad "robot attribution footer passes" "$out"
hasnt "footer emoji is not reported" "$out" "emoji on line"
has "footer words are not counted" "$out" "prose words: 20"

cp "$body" "$TMP/coauth.md"
printf '\nCo-authored-by: Some Bot \xf0\x9f\xa4\x96 <bot@example.com>\n' >> "$TMP/coauth.md"
out=$(cd "$TMP" && sh "$S/check-pr-body.sh" coauth.md); rc=$?
[ $rc -eq 0 ] && ok "Co-authored-by footer with emoji passes" || bad "Co-authored-by footer with emoji passes" "$out"

python3 -c 'import sys;t=open(sys.argv[1],encoding="utf-8").read();open(sys.argv[2],"w",encoding="utf-8").write(t.replace("## Reproduce","## Reproduce \U0001F680",1))' "$body" "$TMP/mid.md"
out=$(cd "$TMP" && sh "$S/check-pr-body.sh" mid.md); rc=$?
[ $rc -ne 0 ] && ok "emoji in the body is still a FAIL" || bad "emoji in the body is still a FAIL" "$out"
has "emoji in the body names its line" "$out" "emoji on line(s) 9"

cp "$body" "$TMP/after.md"; printf '\nText after the footer.\n' >> "$TMP/after.md"
out=$(cd "$TMP" && sh "$S/check-pr-body.sh" after.md); rc=$?
[ $rc -ne 0 ] && ok "attribution line that is not at the end is a FAIL" || bad "attribution line that is not at the end is a FAIL" "$out"

python3 -c 'import sys;t=open(sys.argv[1],encoding="utf-8").read();open(sys.argv[2],"w",encoding="utf-8").write(t.replace("Generated with [Some Agent](https://example.com/agent)","Made by RoboHelper",1))' "$body" "$TMP/custom.md"
out=$(cd "$TMP" && sh "$S/check-pr-body.sh" custom.md); rc=$?
[ $rc -ne 0 ] && ok "unknown footer is not exempt by default" || bad "unknown footer is not exempt by default" "$out"
out=$(cd "$TMP" && CHECK_PR_BODY_FOOTER_ALLOWLIST='^Made by RoboHelper' sh "$S/check-pr-body.sh" custom.md); rc=$?
[ $rc -eq 0 ] && ok "env allowlist exempts a custom footer" || bad "env allowlist exempts a custom footer" "$out"
mkdir -p "$TMP/repo/.github"; printf '# comment\n^Made by RoboHelper\n' > "$TMP/repo/.github/pr-body-footer-allowlist"; cp "$TMP/custom.md" "$TMP/repo/"
out=$(cd "$TMP/repo" && sh "$S/check-pr-body.sh" custom.md); rc=$?
[ $rc -eq 0 ] && ok "allowlist file exempts a custom footer" || bad "allowlist file exempts a custom footer" "$out"


# Footer cap: at most 3 trailing footer lines are exempt.
cp "$body" "$TMP/many.md"
python3 - "$TMP/many.md" <<'PY'
import sys
with open(sys.argv[1], "a", encoding="utf-8") as f:
    for i in range(60):
        f.write("Co-authored-by: Bot \U0001F916 <bot@example.com>\n")
PY
out=$(cd "$TMP" && sh "$S/check-pr-body.sh" many.md); rc=$?
[ $rc -ne 0 ] && ok "60 trailing footer lines are not all exempt" || bad "60 trailing footer lines are not all exempt" "$out"
cp "$body" "$TMP/three.md"
printf 'Co-authored-by: A <a@example.com>\nSigned-off-by: B <b@example.com>\n' >> "$TMP/three.md"
out=$(cd "$TMP" && sh "$S/check-pr-body.sh" three.md); rc=$?
[ $rc -eq 0 ] && ok "a 3-line attribution footer is exempt" || bad "a 3-line attribution footer is exempt" "$out"

# Allowlist file with CRLF line endings.
mkdir -p "$TMP/crlf/.github"; printf '# comment\r\n^Made by RoboHelper\r\n' > "$TMP/crlf/.github/pr-body-footer-allowlist"; cp "$TMP/custom.md" "$TMP/crlf/"
out=$(cd "$TMP/crlf" && sh "$S/check-pr-body.sh" custom.md); rc=$?
[ $rc -eq 0 ] && ok "allowlist file with CRLF line endings works" || bad "allowlist file with CRLF line endings works" "$out"

echo "# collect-pr-context.sh: fetch, stale base, unpushed and unrelated commits"
G="$TMP/git"; mkdir -p "$G"
git init -q --bare "$G/origin.git"
git clone -q "$G/origin.git" "$G/seed" 2>/dev/null
(
  cd "$G/seed" || exit 1
  git checkout -q -b main
  echo a > f; git add f; git commit -qm 'base: start'
  git checkout -q -b feature
  echo other > side; git add side; git commit -qm 'side work from old base'
  git checkout -q main
  echo b > f; git commit -qam 'base: second'
  git push -q origin main feature
)
git clone -q "$G/origin.git" "$G/local" 2>/dev/null
( cd "$G/seed" && echo c > f && git commit -qam 'base: third on remote' && git push -q origin main )
(
  cd "$G/local" || exit 1
  git checkout -q -b fix-it origin/feature
  git branch feature origin/feature
  echo z > z; git add z; git commit -qm 'fix: unpushed change'
)
second=$(git -C "$G/seed" rev-parse --short 'main~1')
third=$(git -C "$G/seed" rev-parse --short main)
git -C "$G/local" update-ref refs/remotes/origin/main "$second"
out=$(cd "$G/local" && sh "$S/collect-pr-context.sh" origin/main)
has "fetches the base" "$out" "fetch: fetched origin/main"
has "warns the local base was stale" "$out" "local origin/main was stale: $second before the fetch, $third after"
has "warns the branch is behind the fresh base" "$out" "not up to date with origin/main ($third)"
has "flags the unpushed commit" "$out" "\[unpushed\] fix: unpushed change"
has "warns about unpushed commits" "$out" "not on origin/feature (unpushed)"
hasnt "a local branch left at this branch's own earlier commit does not tag it" "$out" "unrelated"
[ "$(git -C "$G/local" rev-parse --short origin/main)" = "$third" ] && ok "fetch updated origin/main" || bad "fetch updated origin/main"

git -C "$G/local" remote set-url origin "$G/missing.git"
out=$(cd "$G/local" && sh "$S/collect-pr-context.sh" origin/main); rc=$?
[ $rc -eq 0 ] && ok "failed fetch does not stop the script" || bad "failed fetch does not stop the script" "$out"
has "warns when the fetch fails" "$out" "could not fetch origin/main"
git -C "$G/local" remote set-url origin "$G/origin.git"

(
  cd "$G/local" || exit 1
  git checkout -q -b old-work "$(git rev-list --max-parents=0 HEAD)"
  echo o > o; git add o; git commit -qm 'old: unrelated from first base'
  git checkout -q fix-it
  git merge -q --no-edit old-work >/dev/null 2>&1
)
out=$(cd "$G/local" && sh "$S/collect-pr-context.sh" origin/main)
has "flags a merged commit from another local branch" "$out" "\[unrelated?; also on local branch old-work\] old: unrelated"
out=$(cd "$G/local" && COLLECT_NO_FETCH=1 sh "$S/collect-pr-context.sh" origin/main)
has "COLLECT_NO_FETCH=1 skips the fetch" "$out" "fetch: skipped"


# Poteto's review cases: normal PR commits must not be tagged [unrelated?].
P="$TMP/poteto"; mkdir -p "$P"
git init -q --bare "$P/origin.git"
git clone -q "$P/origin.git" "$P/repo" 2>/dev/null
(
  cd "$P/repo" || exit 1
  git checkout -q -b main
  echo a > f; git add f; git commit -qm 'base 1'
  git push -q origin main
  git checkout -q -b pr
  echo p > p; git add p; git commit -qm 'pr: own work'
  git branch backup
)
out=$(cd "$P/repo" && sh "$S/collect-pr-context.sh" origin/main)
hasnt "a local backup branch at the PR head does not tag the PR commit" "$out" "unrelated"
( cd "$P/repo" && git branch -D backup -q && git checkout -q main && echo b > f && git commit -qam 'base 2' && git push -q origin main && git checkout -q pr && git merge -q --no-edit origin/main )
out=$(cd "$P/repo" && sh "$S/collect-pr-context.sh" origin/main)
hasnt "after merging origin/main, the PR commit is not tagged" "$out" "unrelated"
( cd "$P/repo" && git checkout -q --detach )
out=$(cd "$P/repo" && sh "$S/collect-pr-context.sh" origin/main)
hasnt "on a detached HEAD, commits are not tagged unrelated" "$out" "unrelated"
( cd "$P/repo" && git checkout -q pr )

echo "# capture.sh: Playwright lookup and launch check"
pwmod=${PW_TEST_MODULE:-}
if [ -z "$pwmod" ]; then
  for c in "$PWD/node_modules/playwright" "$(npm root -g 2>/dev/null)/playwright" /workspace/cpd-gaps/pw-ws/node_modules/.pnpm/playwright@*/node_modules/playwright; do
    [ -d "$c" ] && { pwmod=$c; break; }
  done
fi
if [ -z "$pwmod" ] || ! command -v node >/dev/null 2>&1; then
  skip "Playwright not installed; lookup and launch checks skipped"
else
  W="$TMP/ws"; mkdir -p "$W/client/node_modules" "$W/server"
  git init -q "$W"
  printf 'packages:\n  - client\n  - server\n' > "$W/pnpm-workspace.yaml"
  echo '{"name":"root","private":true}' > "$W/package.json"
  pwreal=$(cd "$pwmod" && pwd -P)
  cp -rL "$pwreal" "$W/client/node_modules/playwright"
  pwc=$(dirname "$pwreal")/playwright-core
  # pnpm keeps the real package under .pnpm and links it; copy the dependency too when present.
  [ -e "$pwc" ] && cp -rL "$pwc" "$W/client/node_modules/playwright-core"
  out=$(cd "$W" && bash "$S/capture.sh" doctor 2>&1)
  has "doctor finds Playwright in a workspace package" "$out" "playwright: found in $W/client/node_modules"
  echo '{"name":"root","private":true,"workspaces":["client","server"]}' > "$W/package.json"; rm "$W/pnpm-workspace.yaml"
  out=$(cd "$W" && bash "$S/capture.sh" doctor 2>&1)
  has "doctor reads package.json workspaces" "$out" "playwright: found in $W/client/node_modules"
  rm "$W/package.json"
  out=$(cd "$W" && bash "$S/capture.sh" doctor 2>&1)
  has "doctor finds a workspace package by bounded search" "$out" "playwright: found in $W/client/node_modules"
  printf '<h1>t</h1>' > "$TMP/t.html"
  out=$(cd "$W" && bash "$S/capture.sh" web "file://$TMP/t.html" --name t 2>&1)
  hasnt "web capture uses the workspace Playwright (no fallback warning)" "$out" "Playwright failed"
  out=$(cd "$W" && bash "$S/capture.sh" doctor 2>&1)
  if printf '%s\n' "$out" | grep -q 'playwright chromium launch: ok'; then
    ok "doctor reports a successful Chromium launch"
  elif printf '%s\n' "$out" | grep -q 'playwright chromium: missing'; then
    skip "Playwright Chromium is not installed; launch checks skipped"
  else
    has "failed launch lists missing system libraries" "$out" "missing system libraries:"
    has "failed launch gives the install-deps hint" "$out" "npx playwright install-deps chromium"
  fi
  # --only-shell install: only chromium_headless_shell is present.
  if [ -d "$HOME/.cache/ms-playwright" ] || [ -n "${PLAYWRIGHT_BROWSERS_PATH:-}" ]; then
    src_cache=${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}
    mkdir -p "$TMP/shell-cache"
    for d in "$src_cache"/chromium_headless_shell-* "$src_cache"/ffmpeg-*; do [ -d "$d" ] && cp -R "$d" "$TMP/shell-cache/"; done
    if ls "$TMP/shell-cache"/chromium_headless_shell-* >/dev/null 2>&1; then
      out=$(cd "$W" && PLAYWRIGHT_BROWSERS_PATH="$TMP/shell-cache" bash "$S/capture.sh" doctor 2>&1)
      hasnt "--only-shell install is not reported missing" "$out" "playwright chromium: missing"
      has "--only-shell install reports the headless shell" "$out" "playwright chromium: $TMP/shell-cache/chromium_headless_shell-"
      # Same cache under a path with a space.
      mkdir -p "$TMP/shell cache" && cp -R "$TMP/shell-cache/." "$TMP/shell cache/"
      out=$(cd "$W" && PLAYWRIGHT_BROWSERS_PATH="$TMP/shell cache" bash "$S/capture.sh" doctor 2>&1)
      hasnt "--only-shell install in a path with a space is not reported missing" "$out" "playwright chromium: missing"
      has "--only-shell install in a path with a space reports the headless shell" "$out" "playwright chromium: $TMP/shell cache/chromium_headless_shell-"
    else
      skip "no headless shell in the browser cache; --only-shell check skipped"
    fi
  fi
  # Without timeout(1) or gtimeout (default macOS), doctor must not wait for the full limit.
  NB="$TMP/nobin"; mkdir -p "$NB"
  for c in bash sh env node git dirname basename sed grep awk cat ls tr head cut mkdir rm mktemp uname id readlink pwd sort uniq wc find cp mv ln touch chmod sleep kill expr printf true false npm npx ldd stat date tail od locale which; do
    pp=$(command -v "$c" 2>/dev/null) && case "$pp" in /*) ln -sf "$pp" "$NB/$c" ;; esac
  done
  t0=$(date +%s)
  out=$(cd "$W" && PATH="$NB" bash "$S/capture.sh" doctor 2>&1)
  t1=$(date +%s)
  if printf '%s\n' "$out" | grep -q 'playwright chromium launch: ok'; then
    [ $((t1 - t0)) -lt 15 ] && ok "doctor without timeout(1) returns promptly ($((t1 - t0))s)" || bad "doctor without timeout(1) returns promptly ($((t1 - t0))s)" "$out"
  else
    skip "Chromium does not launch here; no-timeout timing check skipped"
  fi

  # PLAYWRIGHT_BROWSERS_PATH=0: browsers live in playwright-core/.local-browsers.
  L="$TMP/localpw"; mkdir -p "$L"; git init -q "$L"
  core=$(dirname "$(cd "$pwmod" && pwd -P)")/playwright-core
  mkdir -p "$L/node_modules"
  cp -rL "$(cd "$pwmod" && pwd -P)" "$L/node_modules/playwright"
  [ -d "$core" ] && cp -rL "$core" "$L/node_modules/playwright-core"
  lb="$L/node_modules/playwright-core/.local-browsers"
  src_cache=${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}
  mkdir -p "$lb"
  for d in "$src_cache"/chromium*-1260 "$src_cache"/chromium_headless_shell-* "$src_cache"/ffmpeg-*; do [ -d "$d" ] && cp -R "$d" "$lb/"; done
  if ls "$lb"/chromium* >/dev/null 2>&1; then
    out=$(cd "$L" && PLAYWRIGHT_BROWSERS_PATH=0 bash "$S/capture.sh" doctor 2>&1)
    has "PLAYWRIGHT_BROWSERS_PATH=0 reports .local-browsers as the cache" "$out" "playwright browser cache: $lb"
    reported=$(printf '%s\n' "$out" | sed -n 's/^playwright chromium: //p')
    case "$reported" in "$lb"/*) ok "PLAYWRIGHT_BROWSERS_PATH=0 reports the binary it launches" ;; *) bad "PLAYWRIGHT_BROWSERS_PATH=0 reports the binary it launches" "$out" ;; esac
  else
    skip "no Playwright browsers to copy; PLAYWRIGHT_BROWSERS_PATH=0 check skipped"
  fi
  out=$(cd "$W" && PLAYWRIGHT_BROWSERS_PATH="$TMP/empty-cache" bash "$S/capture.sh" doctor 2>&1)
  has "doctor reports a missing Playwright browser" "$out" "playwright chromium: missing"
  has "missing browser gives the install hint" "$out" "npx playwright install chromium"
fi


echo "# capture.sh: viewport presets and request headers"
W2="$TMP/vp"; mkdir -p "$W2"; git init -q "$W2"
if [ -n "${pwmod:-}" ] && [ -d "$pwmod" ] && command -v node >/dev/null 2>&1 && command -v python3 >/dev/null 2>&1; then
  mkdir -p "$W2/node_modules"
  pwreal=$(cd "$pwmod" && pwd -P)
  cp -rL "$pwreal" "$W2/node_modules/playwright"
  pwc=$(dirname "$pwreal")/playwright-core
  [ -d "$pwc" ] && cp -rL "$pwc" "$W2/node_modules/playwright-core"
  printf '<!doctype html><body style="margin:0"><h1>viewport</h1>' > "$W2/page.html"
  png_size() { python3 -c 'import struct,sys;d=open(sys.argv[1],"rb").read(24);w,h=struct.unpack(">II",d[16:24]);print(f"{w}x{h}")' "$1"; }
  shot_size() { # shot_size NAME.png
    f=$(ls "$W2"/.pr-assets/*/"$1" 2>/dev/null | head -n 1)
    if [ -n "$f" ]; then png_size "$f"; else echo none; fi
  }
  size_of() { # size_of NAME OPTS...
    n=$1; shift
    (cd "$W2" && bash "$S/capture.sh" web "file://$W2/page.html" "$@" --name "$n" >/dev/null 2>&1)
    shot_size "$n.png"
  }
  got=$(size_of default); [ "$got" = 2560x1600 ] && ok "default viewport is 1280x800 at scale 2 ($got)" || bad "default viewport is 1280x800 at scale 2" "$got"
  got=$(size_of mobile --mobile); [ "$got" = 750x1624 ] && ok "--mobile captures 375x812 at scale 2 ($got)" || bad "--mobile captures 375x812 at scale 2" "$got"
  got=$(size_of tablet --tablet); [ "$got" = 1536x2048 ] && ok "--tablet captures 768x1024 at scale 2 ($got)" || bad "--tablet captures 768x1024 at scale 2" "$got"
  got=$(size_of preset_then_vp --mobile --viewport 500x600); [ "$got" = 1000x1200 ] && ok "--viewport after --mobile wins ($got)" || bad "--viewport after --mobile wins" "$got"
  got=$(size_of vp_then_preset --viewport 500x600 --tablet); [ "$got" = 1536x2048 ] && ok "--tablet after --viewport wins ($got)" || bad "--tablet after --viewport wins" "$got"
  (cd "$W2" && bash "$S/capture.sh" auto "file://$W2/page.html" --mobile --name autom >/dev/null 2>&1)
  got=$(shot_size autom.png)
  [ "$got" = 750x1624 ] && ok "auto passes --mobile to web ($got)" || bad "auto passes --mobile to web" "$got"
  (cd "$W2" && git add page.html >/dev/null 2>&1 && git -c user.name=t -c user.email=t@e commit -qm page >/dev/null 2>&1 && bash "$S/capture.sh" before-after --base HEAD --tablet -- web "file://$W2/page.html" >/dev/null 2>&1)
  f=$(ls "$W2"/.pr-assets/*/after-*.png 2>/dev/null | head -n 1); got=$([ -n "$f" ] && png_size "$f" || echo none)
  [ "$got" = 1536x2048 ] && ok "before-after passes --tablet through ($got)" || bad "before-after passes --tablet through" "$got"

  # Header: a local server answers with the header it received.
  cat > "$W2/server.py" <<'PY'
import http.server, sys
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        got = self.headers.get("x-test-bypass") == "s3cret-value-42"
        body = ("<h1>" + ("header-ok" if got else "header-missing") + "</h1>").encode()
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
PY
  port=$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
  python3 "$W2/server.py" "$port" >/dev/null 2>&1 &
  srv=$!
  sleep 1
  out=$(cd "$W2" && bash "$S/capture.sh" web "http://127.0.0.1:$port/" --header 'x-test-bypass: s3cret-value-42' --name hdr 2>&1)
  f=$(ls "$W2"/.pr-assets/*/hdr.png 2>/dev/null | head -n 1)
  if command -v tesseract >/dev/null 2>&1 && [ -n "$f" ]; then
    txt=$(tesseract "$f" - 2>/dev/null | tr -d ' \n')
    case "$txt" in *header-ok*) ok "--header reaches the server" ;; *) bad "--header reaches the server" "$txt" ;; esac
  else
    skip "tesseract not installed; header delivery check skipped"
  fi
  hasnt "--header value is not printed" "$out" "s3cret-value-42"
  out=$(cd "$W2" && CAPTURE_PLAYWRIGHT_DIR="$W2" bash "$S/capture.sh" before-after --base HEAD --header 'x-test-bypass: s3cret-value-42' -- web "http://127.0.0.1:$port/" 2>&1)
  if command -v tesseract >/dev/null 2>&1; then
    for side in before after; do
      f=$(ls "$W2"/.pr-assets/*/"$side"-*.png 2>/dev/null | tail -n 1)
      txt=$([ -n "$f" ] && tesseract "$f" - 2>/dev/null | tr -d ' \n')
      case "$txt" in *header-ok*) ok "before-after passes --header to the $side capture" ;; *) bad "before-after passes --header to the $side capture" "$txt" ;; esac
    done
  else
    skip "tesseract not installed; before-after header check skipped"
  fi
  hasnt "before-after does not print the --header value" "$out" "s3cret-value-42"
  out=$(cd "$W2" && bash "$S/capture.sh" web "http://127.0.0.1:$port/" --header 'bad-header' --name badh 2>&1); rc=$?
  [ $rc -ne 0 ] && ok "--header without a colon is rejected" || bad "--header without a colon is rejected" "$out"
  kill "$srv" 2>/dev/null; wait "$srv" 2>/dev/null
else
  skip "Playwright, node, or python3 missing; viewport preset and header checks skipped"
fi

echo
echo "$pass passed, $fail failed, $skip skipped"
[ "$fail" -eq 0 ]
