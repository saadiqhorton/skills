#!/usr/bin/env python3
"""Read-only facts about a repository's structure. Standard library only.

  repo_map.py survey [REPO]                 what is where, what depends on what
  repo_map.py refs [REPO] --moves FILE      what a planned move would break
  repo_map.py refs [REPO] --since REF       what moves made since REF did break

FILE has one move per line: old/path<TAB>new/path. A line may name a directory.
Nothing here writes to the repository.
"""
import argparse
import ast
import hashlib
import json
import os
import posixpath
import re
import subprocess
import sys
from collections import Counter, defaultdict
from itertools import combinations

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build",
             ".next", ".turbo", ".terraform", "target", "coverage", ".mypy_cache",
             ".pytest_cache", ".ruff_cache", ".tox"}
JS_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts", ".vue", ".svelte")
CODE_EXT = JS_EXT + (".py", ".go", ".rs", ".java", ".kt", ".rb", ".php", ".cs", ".c",
                     ".cpp", ".h", ".swift", ".sh", ".tf")
CONFIG_EXT = (".yml", ".yaml", ".toml", ".json", ".cfg", ".ini", ".conf", ".mk", ".service")
CONFIG_NAMES = ("dockerfile", "makefile", "justfile", "procfile", "codeowners", ".dockerignore")
LOCKFILES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "uv.lock",
             "poetry.lock", "Cargo.lock", "go.sum", "Pipfile.lock", ".terraform.lock.hcl"}
NOT_COUPLING = LOCKFILES | {"package.json", "pyproject.toml", "go.mod", "Cargo.toml"}
JUNK_NAMES = {"utils", "util", "helpers", "helper", "misc", "common", "stuff", "temp", "tmp",
              "lib2", "new", "old", "other"}
STALE = re.compile(r"(?:[_\-. ](?:old|bak|backup|copy|orig|final|deprecated|unused)\d*"
                   r"|\bcopy(?: \d+)?|\(\d+\))(?=\.|$)|\.(?:bak|orig|old)$", re.I)
SHOULD_NOT_TRACK = re.compile(
    r"(?:^|/)(?:node_modules|__pycache__|\.venv|venv|\.next|\.terraform|\.turbo|coverage)/"
    r"|(?:^|/)(?:\.DS_Store|Thumbs\.db)$|\.pyc$|\.tfstate(?:\.backup)?$"
    r"|(?:^|/)\.env(?:\.(?!example|sample|template)[\w.]+)?$|\.(?:pem|key)$")


def git(repo, *args):
    p = subprocess.run(["git", "-C", repo, "-c", "core.quotepath=off", *args],
                       capture_output=True, text=True, errors="replace")
    return p.stdout if p.returncode == 0 else None


def list_files(repo):
    out = git(repo, "ls-files", "-z", "-co", "--exclude-standard")
    if out is not None:
        return sorted({f for f in out.split("\0") if f and os.path.isfile(os.path.join(repo, f))})
    found = []
    for base, dirs, names in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        found += [os.path.relpath(os.path.join(base, n), repo).replace(os.sep, "/") for n in names]
    return sorted(found)


def read(repo, path, limit=1_000_000):
    full = os.path.join(repo, path)
    try:
        if os.path.getsize(full) > limit:
            return None
        with open(full, "rb") as fh:
            data = fh.read()
    except OSError:
        return None
    return None if b"\0" in data[:8000] else data.decode("utf-8", "replace")


def dirs_of(files):
    dirs = set()
    for f in files:
        d = posixpath.dirname(f)
        while d and d not in dirs:
            dirs.add(d)
            d = posixpath.dirname(d)
    return dirs


def join(base, rel):
    p = posixpath.normpath(posixpath.join(base, rel))
    return None if p.startswith("..") else ("" if p == "." else p)


# ---------------------------------------------------------------- imports

STRINGS_OR_COMMENTS = re.compile(
    r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`|//[^\n]*|/\*.*?\*/', re.S)
TRAILING_COMMA = re.compile(r'("(?:\\.|[^"\\\n])*")|,(?=\s*[}\]])')  # keeps strings whole
JS_IMPORT = re.compile(
    r"""(?:\bfrom\s*|\bimport\s*\(?\s*|\brequire\s*\(\s*)["']([^"'\n]+)["']""")


def strip_comments(text):
    return STRINGS_OR_COMMENTS.sub(
        lambda m: " " if m.group().startswith(("//", "/*")) else m.group(), text)


def js_candidates(p):
    yield p
    stem, ext = posixpath.splitext(p)
    if ext in (".js", ".jsx", ".mjs", ".cjs"):  # TS source imported by its output name
        for e in (".ts", ".tsx", ".mts", ".cts"):
            yield stem + e
    for e in JS_EXT + (".json", ".css", ".d.ts"):
        yield p + e
    for e in JS_EXT:
        yield posixpath.join(p, "index" + e)


class Imports:
    def __init__(self, repo, files):
        self.repo, self.files, self.fileset = repo, files, set(files)
        self.dirs = dirs_of(files)
        self.edges, self.unresolved, self.unparsed = defaultdict(set), [], []
        self.aliases = self._load_aliases()
        self.packages = self._load_packages()
        self.pyroots = self._python_roots()
        for f in files:
            if f.endswith(".py"):
                self._python(f)
            elif f.endswith(JS_EXT):
                self._js(f)

    def _json(self, path):
        text = read(self.repo, path)
        if text is None:
            return {}
        try:
            data = json.loads(TRAILING_COMMA.sub(lambda m: m.group(1) or "", strip_comments(text)))
            return data if isinstance(data, dict) else {}
        except ValueError:
            return {}

    def _load_aliases(self):
        found = {}
        for f in self.files:
            if posixpath.basename(f) in ("tsconfig.json", "jsconfig.json", "tsconfig.app.json",
                                         "tsconfig.base.json"):
                opts = self._json(f).get("compilerOptions") or {}
                paths = opts.get("paths") or {}
                here = posixpath.dirname(f)
                base = join(here, opts.get("baseUrl", ".")) or ""
                rules = [(k, [join(base, t) for t in v]) for k, v in paths.items()]
                if "baseUrl" in opts:  # bare specifiers resolve from baseUrl too
                    rules.append(("*", [posixpath.join(base, "*")]))
                if rules:
                    found.setdefault(here, []).extend(rules)
        return found

    def _load_packages(self):
        return {name: posixpath.dirname(f) for f in self.files
                if posixpath.basename(f) == "package.json"
                and isinstance(name := self._json(f).get("name"), str)}

    def _python_roots(self):
        roots = set()
        for f in self.files:
            if posixpath.basename(f) == "__init__.py":
                parent = posixpath.dirname(posixpath.dirname(f))
                if posixpath.join(parent, "__init__.py") not in self.fileset:
                    roots.add(parent)
        return sorted(roots)

    def _first_js(self, p):
        if p is None:
            return None
        return next((c for c in js_candidates(p) if c in self.fileset), None)

    def _js(self, f):
        text = read(self.repo, f)
        if text is None:
            return
        here = posixpath.dirname(f)
        for spec in JS_IMPORT.findall(strip_comments(text)):
            spec = spec.split("?")[0]
            if spec.startswith("."):
                p = join(here, spec)
                hit = self._first_js(p)
                if hit:
                    self.edges[f].add(hit)
                elif p is None or not os.path.exists(os.path.join(self.repo, p)):
                    self.unresolved.append((f, spec))
                continue
            hit, matched = self._alias(here, spec)
            if hit:
                self.edges[f].add(hit)
            elif matched:
                self.unresolved.append((f, spec))
            else:
                parts = spec.split("/")
                name = "/".join(parts[:2]) if spec.startswith("@") else parts[0]
                if name in self.packages:
                    pkg, rest = self.packages[name], spec[len(name) + 1:]
                    for p in ([join(pkg, rest), join(pkg, "src/" + rest)] if rest
                              else [join(pkg, "src/index"), join(pkg, "index")]):
                        if hit := self._first_js(p):
                            self.edges[f].add(hit)
                            break

    def _alias(self, here, spec):
        d = here
        while True:
            for pattern, targets in self.aliases.get(d, []):
                head, star, tail = pattern.partition("*")
                if star:
                    ok = spec.startswith(head) and spec.endswith(tail)
                    middle = spec[len(head):len(spec) - len(tail)] if ok else ""
                else:
                    ok, middle = spec == pattern, ""
                # A bare "*" pattern also matches every npm package, so a miss only counts
                # when the first segment is a folder of this project.
                if ok:
                    for t in targets:
                        if t is not None and (hit := self._first_js(t.replace("*", middle))):
                            return hit, True
                    first = spec.split("/")[0]
                    if head or "/" in spec and any(
                            t and t.endswith("*") and t[:-1] + first in self.dirs for t in targets):
                        return None, True
            if not d:
                return None, False
            d = posixpath.dirname(d)

    def _py_module(self, root, dotted):
        p = posixpath.join(root, *dotted.split(".")) if dotted else root
        for c in (p + ".py", posixpath.join(p, "__init__.py")):
            if c in self.fileset:
                return c
        return p if p in self.dirs else None  # namespace package

    def _python(self, f):
        text = read(self.repo, f)
        if text is None:
            return
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            self.unparsed.append(f)
            return
        here = posixpath.dirname(f)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                wanted = [(0, a.name, None) for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                wanted = [(node.level, node.module or "", a.name) for a in node.names]
            else:
                continue
            for level, module, name in wanted:
                self._py_import(f, here, level, module, name)

    def _py_import(self, f, here, level, module, name):
        if level:
            base = join(here, "../" * (level - 1) or ".")
            roots = [] if base is None else [base]
        else:
            roots, d = [here], here
            if module.split(".")[0] not in getattr(sys, "stdlib_module_names", ()):
                while d:
                    d = posixpath.dirname(d)
                    roots += [d, posixpath.join(d, "src")]
                roots += self.pyroots
        for root in roots:
            target = self._py_module(root, module)
            if target is None:
                continue
            sub = None
            if name and name != "*":
                sub = self._py_module(root, f"{module}.{name}" if module else name)
            hit = sub if sub in self.fileset else target
            if hit in self.fileset:
                if hit != f:
                    self.edges[f].add(hit)
                return
            if sub or not name:
                return  # namespace package: exists, nothing to point at
        top = module.split(".")[0]
        local = level or ("." in module or name) and any(
            self._py_module(r, top) in self.fileset for r in roots)
        if local:
            self.unresolved.append((f, "." * level + module + (f" ({name})" if name else "")))


def cycles(edges):
    """Strongly connected components with more than one member (iterative Tarjan)."""
    index, low, stack, on, out, n = {}, {}, [], set(), [], 0
    for start in list(edges):
        if start in index:
            continue
        work = [(start, iter(sorted(edges.get(start, ()))))]
        index[start] = low[start] = n
        n += 1
        stack.append(start)
        on.add(start)
        while work:
            v, it = work[-1]
            for w in it:
                if w not in index:
                    index[w] = low[w] = n
                    n += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(sorted(edges.get(w, ())))))
                    break
                if w in on:
                    low[v] = min(low[v], index[w])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[v])
                if low[v] == index[v]:
                    comp = []
                    while True:
                        w = stack.pop()
                        on.discard(w)
                        comp.append(w)
                        if w == v:
                            break
                    if len(comp) > 1:
                        out.append(sorted(comp))
    return sorted(out, key=len, reverse=True)


# ----------------------------------------------------------------- survey

def is_test(f):
    b = posixpath.basename(f)
    return bool(re.search(r"(?:^|/)(?:tests?|__tests__|e2e|spec)/", f)
                or re.search(r"^test_|_test\.|\.(?:test|spec)\.", b) or b == "conftest.py")


def subject(f):
    return re.sub(r"^test_|_test(?=\.)|\.(?:test|spec)(?=\.)", "", posixpath.basename(f)).split(".")[0]


def co_change(repo, fileset):
    log = git(repo, "log", "--no-merges", "-n", "1000", "--name-only", "--format=%x00")
    pairs, solo, commits = Counter(), Counter(), 0
    for block in (log or "").split("\0")[1:]:
        names = sorted({n for n in block.split("\n") if n in fileset
                        and posixpath.basename(n) not in NOT_COUPLING
                        and not n.endswith((".md", ".rst", ".txt"))})
        commits += 1
        if len(names) > 25:  # sweeping commits say nothing about coupling
            continue
        solo.update(names)
        pairs.update(combinations(names, 2))
    rows = [(c, c / min(solo[a], solo[b]), a, b) for (a, b), c in pairs.items()
            if c >= 3 and c / min(solo[a], solo[b]) >= 0.5
            and posixpath.dirname(a) != posixpath.dirname(b) and subject(a) != subject(b)]
    return commits, sorted(rows, key=lambda r: (-r[0], -r[1], r[2], r[3]))


def location_sensitive(repo, files):
    rows = []
    for f in files:
        b = posixpath.basename(f).lower()
        if re.match(r"(?:docker-)?compose[\w.-]*\.ya?ml$", b):
            text = read(repo, f) or ""
            if not re.search(r"^name:", text, re.M):
                rows.append((f, "Compose file with no top-level name: its folder name is the project "
                                "name, so moving it changes container and volume names"))
        elif f.endswith((".tfstate", ".tfstate.backup")):
            rows.append((f, "Terraform local state: must move with its root module"))
        elif f.endswith((".yml", ".yaml")):
            text = read(repo, f) or ""
            if re.search(r"^\s*kind:\s*(?:Kustomization|Application|ApplicationSet)\s*$", text, re.M) \
                    and re.search(r"^\s*path:", text, re.M):
                rows.append((f, "GitOps object that points at a repo path: a move can prune live resources"))
        if b.startswith(("crontab", "cron.")) or b.endswith((".service", ".timer", ".cron")):
            rows.append((f, "host schedule or unit: may hold absolute paths and be installed outside the repo"))
        if os.path.islink(os.path.join(repo, f)):
            rows.append((f, "symlink -> " + os.readlink(os.path.join(repo, f))))
    routes = sorted({m.group(1) for f in files
                     if (m := re.match(r"((?:.*/)?(?:src/)?(?:app|pages))/(?:.*/)?"
                                       r"(?:page|route|index|_app)\.[jt]sx?$", f))})
    rows += [(r + "/", "looks like file-based routing: folder names are URLs") for r in routes]
    return rows


def section(title, rows, fmt, cap, note=""):
    print(f"\n## {title}" + (f"  ({len(rows)})" if rows else ""))
    if note and rows:
        print(f"   {note}")
    for r in rows[:cap]:
        print("  " + fmt(r))
    if len(rows) > cap:
        print(f"  ... {len(rows) - cap} more (raise --top)")
    if not rows:
        print("  none found")


def survey(repo, top):
    files = list_files(repo)
    if not files:
        sys.exit("No files found.")
    fileset = set(files)
    in_git = git(repo, "rev-parse", "--git-dir") is not None
    dirty = (git(repo, "status", "--porcelain") or "").strip()
    print(f"# Survey: {os.path.basename(os.path.abspath(repo))}")
    print(f"{len(files)} files; git: {'no' if not in_git else 'uncommitted changes' if dirty else 'clean'}")
    ext = Counter(posixpath.splitext(f)[1] or posixpath.basename(f) for f in files)
    print("Types: " + ", ".join(f"{e} {n}" for e, n in ext.most_common(10)))

    manifests = [f for f in files if posixpath.basename(f) in
                 {"package.json", "pyproject.toml", "setup.py", "requirements.txt", "go.mod",
                  "Cargo.toml", "pnpm-workspace.yaml", "turbo.json", "nx.json", "ansible.cfg"}]
    section("Project roots and manifests", manifests, str, top)

    root = [f for f in files if "/" not in f]
    print(f"\n## Repository root\n  files: {', '.join(root) or 'none'}")
    print("  folders: " + ", ".join(sorted({f.split('/')[0] + '/' for f in files if '/' in f})))

    per_dir = Counter(posixpath.dirname(f) or "." for f in files)
    section("Folders holding the most files directly", per_dir.most_common(),
            lambda r: f"{r[1]:>4}  {r[0]}", min(top, 12))
    deep = sorted((d for d in dirs_of(files) if d.count("/") >= 5), key=lambda d: -d.count("/"))
    if deep:
        section("Deepest folders (6+ levels)", deep, str, 5)

    sizes, hashes = [], defaultdict(list)
    for f in files:
        text = read(repo, f)
        if text is None:
            continue
        if f.endswith(CODE_EXT):
            sizes.append((text.count("\n") + 1, f))
            if len(text.strip()) > 80:
                hashes[hashlib.sha1(text.encode()).hexdigest()].append(f)
    sizes.sort(reverse=True)
    section("Longest code files", [s for s in sizes if s[0] >= 300],
            lambda r: f"{r[0]:>5} lines  {r[1]}", top, "300+ lines. Length is a prompt to look, not a fault.")

    junk = sorted({p for p in (*dirs_of(files), *(f for f in files if f.endswith(CODE_EXT)))
                   if posixpath.basename(p).split(".")[0].lower() in JUNK_NAMES})
    section("Vague names", junk, str, top)
    section("Names that look like leftovers", [f for f in files if STALE.search(posixpath.basename(f))], str, top)
    section("Identical code files", [g for g in hashes.values() if len(g) > 1], " = ".join, top)
    tracked = set((git(repo, "ls-files", "-z") or "").split("\0"))
    section("Tracked but usually should not be", [f for f in files if f in tracked and SHOULD_NOT_TRACK.search(f)],
            str, top, "Contents not read. A committed secret stays in history after deletion: tell the user to rotate it.")

    imp = Imports(repo, files)
    if imp.edges or imp.unresolved or imp.unparsed:
        inbound = Counter(t for ts in imp.edges.values() for t in ts)
        section("Most imported files", inbound.most_common(),
                lambda r: f"{r[1]:>4}  {r[0]}", min(top, 12))
        section("Import cycles", cycles(imp.edges), " <-> ".join, top,
                "Includes type-only and in-function imports, which may be harmless at run time.")
        section("Local imports that do not resolve", sorted(set(imp.unresolved)),
                lambda r: f"{r[0]}  ->  {r[1]}", top, "Compare before and after a move: new entries are breakage.")
        if imp.unparsed:
            section("Python files that do not parse", imp.unparsed, str, top,
                    f"Read with Python {sys.version_info[0]}.{sys.version_info[1]}; newer syntax lands here too. "
                    "Their imports are missing from every list above and below.")
        entry = re.compile(r"(?:^|/)(?:index|main|__init__|__main__|manage|setup|wsgi|asgi|app|cli|"
                           r"page|layout|route|loading|error|not-found|template|default|proxy|middleware|"
                           r"instrumentation|sitemap|robots|manifest|icon|opengraph-image|twitter-image)\.\w+$|\.config\.|\.d\.ts$|(?:^|/)(?:pages|migrations|alembic)/")
        lonely = [f for f in files if f.endswith(JS_EXT + (".py",)) and not inbound[f]
                  and not is_test(f) and not entry.search(f)]
        section("Code nothing imports", lonely, str, top,
                "Scripts, entry points and dynamically loaded code land here too. Not proof of dead code.")

    commits, pairs = co_change(repo, fileset)
    section(f"Files in different folders that change together (last {commits} commits)", pairs,
            lambda r: f"{r[0]:>3}x {r[1]:>4.0%}  {r[2]}  +  {r[3]}", top)
    groups = defaultdict(list)
    for f, why in location_sensitive(repo, files):
        groups[why].append(f)
    section("Location-sensitive: read before moving", list(groups.items()),
            lambda r: f"{r[0]}\n      {len(r[1])}: " + ", ".join(r[1][:6]) + (" ..." if len(r[1]) > 6 else ""), 40)


# ------------------------------------------------------------------- refs

# (group) and [param] are whole path segments in file-based routers
SEG = r"(?:\([\w.-]+\)|\[[\w.\[\]-]*\]|[\w.@-]*\w)"
TOKEN = re.compile(rf"[@~]?/?(?:\.{{1,2}}/)*{SEG}(?:/{SEG})*/?")
# import, require, and test-runner calls such as jest.mock and vi.importActual
JS_SPEC = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*|(?:\brequire|[mM]ock|Actual)\s*(?:<[^>]*>)?\(\s*)"""
                     r"""["']([^"'\n]+)["']""")
PY_RELATIVE = re.compile(r"^\s*from\s+(\.+)([\w.]*)\s+import\s+([^#]*)")
TRY_EXT = ("",) + JS_EXT + (".py",)


class Tree:
    def __init__(self, files):
        self.files = set(files)
        self.paths = self.files | dirs_of(files)

    def find(self, base, token, code=False):
        """The path a token names. An import (code) needs a file; other text may name a folder."""
        p = join(base, token)
        if p is None or not (p or code):
            return None
        if code:
            return next((c for c in js_candidates(p) if c in self.files), None)
        return next((p + e for e in TRY_EXT if p + e in self.paths), None)

    def find_up(self, base, rest, code=False):
        """Resolve an @/ or ~/ alias, which by convention means the package root or its src/."""
        while True:
            hit = self.find(base, "src/" + rest, code) or self.find(base, rest, code)
            if hit or not base:
                return hit
            base = posixpath.dirname(base)


def broken(old, new, was, will, tok, code=False):
    """(resolved before, path it named if it no longer resolves).

    A path that used to resolve from the file's own folder must still do so. An unrelated file
    of the same name at the repo root doesn't count.
    """
    if tok.startswith(("@/", "~/")):
        hit = old.find_up(was, tok[2:], code)
        return bool(hit), None if hit and new.find_up(will, tok[2:], code) else hit
    beside = old.find(was, tok, code)
    if code and tok.startswith("."):
        hit = beside
    else:
        hit = beside or old.find("", tok, code)
    ok = new.find(will, tok, code) or (not beside and new.find("", tok, code))
    return bool(hit), None if ok else hit


def broken_python_relative(old, new, was, will, line):
    m = PY_RELATIVE.match(line)
    if not m:
        return
    up = "../" * (len(m.group(1)) - 1) or "."
    module = m.group(2).replace(".", "/")
    names = [n.split()[0] for n in m.group(3).strip("() \n").split(",") if n.split()]
    for path in [module] if module else [n for n in names if n != "*"]:
        def find(tree, base):
            p = join(base, posixpath.join(up, path))
            return p and next((c for c in (p + ".py", p + "/__init__.py") if c in tree.files), None)
        hit = find(old, was)
        if hit and not find(new, will):
            yield m.group(1) + path.replace("/", "."), hit


def load_moves(path, files):
    moves, dirs = {}, dirs_of(files)
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip() or line.startswith("#"):
                continue
            parts = [p.strip().strip("/") for p in line.rstrip("\n").split("\t") if p.strip()]
            if len(parts) != 2:
                sys.exit(f"{path}:{n}: expected old<TAB>new")
            old, new = parts
            if old in files:
                moves[old] = new
            elif old in dirs:
                for f in files:
                    if f.startswith(old + "/"):
                        moves.setdefault(f, new + f[len(old):])
            else:
                sys.exit(f"{path}:{n}: {old} does not exist")
    targets = Counter(moves.get(f, f) for f in files)
    clash = [t for t, c in targets.items() if c > 1]
    if clash:
        sys.exit("Two files would land on: " + ", ".join(clash))
    folded = Counter(t.lower() for t in targets)
    for t in sorted(targets):
        if folded[t.lower()] > 1:
            print(f"warning: differs only by case from another file: {t}")
    return moves


def moves_since(repo, ref):
    out = git(repo, "diff", "--name-status", "-M40%", "-z", ref)
    if out is None:
        sys.exit(f"Cannot diff against {ref}")
    parts, moves, i = out.split("\0"), {}, 0
    while i < len(parts) and parts[i]:
        if parts[i][0] in "RC":
            if parts[i][0] == "R":
                moves[parts[i + 1]] = parts[i + 2]
            i += 3
        else:
            i += 2
    return moves


def refs(repo, moves_file, since, top):
    now = list_files(repo)
    if moves_file:
        moves = load_moves(moves_file, now)
        old_files, new_files = now, [moves.get(f, f) for f in now]
        where = {f: (f, moves.get(f, f)) for f in now}
    else:
        listing = git(repo, "ls-tree", "-r", "-z", "--name-only", since)
        if listing is None:
            sys.exit(f"Unknown ref {since}")
        old_files, new_files = [f for f in listing.split("\0") if f], now
        moves = moves_since(repo, since)
        back = {n: o for o, n in moves.items()}
        where = {f: (back.get(f, f), f) for f in now}
    old, new = Tree(old_files), Tree(new_files)
    gone = {p for p in old.paths if p not in new.paths}
    if not gone:
        print("No path disappears, so nothing to check.")
        return
    gone_root_dirs = {p for p in gone if "/" not in p and p in dirs_of(old_files)}

    dotted = {}
    for o in gone:
        if o.endswith(".py"):
            parts = o[:-3].split("/")
            if parts[-1] == "__init__":
                parts.pop()
            for k in range(len(parts)):
                name = ".".join(parts[k:])
                if name.count(".") or k == len(parts) - 1:
                    dotted.setdefault(name, o)
    multi = [d for d in dotted if "." in d]
    single = [d for d in dotted if "." not in d]
    dot_re = re.compile(r"(?<![\w./-])(" + "|".join(map(re.escape, sorted(multi, key=len, reverse=True)))
                        + r")(?![\w/-])") if multi else None
    one_re = re.compile(r"(?:^\s*import\s+|^\s*from\s+|-m\s+|(?<![\w./-]))(" + "|".join(map(re.escape, single))
                        + r")(?=\s+import\b|\s*$|:\w+\b)") if single else None

    def folder_move(folder):
        ends = {n[:-len(o[len(folder):])] for o, n in moves.items()
                if o.startswith(folder + "/") and n.endswith(o[len(folder):])}
        return ends.pop() if len(ends) == 1 else ""

    hits = []
    for f in now:
        if posixpath.basename(f) in LOCKFILES:
            continue
        text = read(repo, f)
        if text is None:
            continue
        was, will = (posixpath.dirname(p) for p in where[f])
        low = posixpath.basename(f).lower()
        config = low.endswith(CONFIG_EXT) or low.startswith(CONFIG_NAMES)
        for n, line in enumerate(text.splitlines(), 1):
            if len(line) > 2000:
                continue
            found = {}
            specs = {s.split("?")[0].rstrip("/") for s in JS_SPEC.findall(line)} if f.endswith(JS_EXT) else set()
            for spec in specs:
                hit = broken(old, new, was, will, spec, code=True)[1]
                if hit:
                    found[spec] = hit
            if f.endswith(".py"):
                found.update(broken_python_relative(old, new, was, will, line))
            for m in TOKEN.finditer(line):
                tok = m.group().rstrip("/")
                if "/" not in tok:
                    tok = tok.strip("()[]")
                if tok in specs:
                    continue
                if "/" not in tok and "." not in tok:
                    if config and tok in gone_root_dirs:
                        found[tok] = tok
                    continue
                if not tok.startswith("/"):
                    known, hit = broken(old, new, was, will, tok)
                    if hit:
                        found[tok] = hit
                    if known or tok.startswith(("@/", "~/")):
                        continue
                parts = [p for p in tok.split("/") if p not in ("", ".", "..")]
                for k in range(len(parts) - 1):  # absolute path or URL ending in a repo path
                    tail = "/".join(parts[k:])
                    if tail in new.paths:
                        break
                    if tail in gone:
                        found[tok] = tail
                        break
            for rx in (dot_re, one_re):
                if rx and (rx is dot_re or f.endswith(".py") or config or low.endswith((".sh", ".md"))):
                    for m in rx.finditer(line):
                        name = m.group(1)
                        path = name.replace(".", "/")
                        if not any(q in new.paths for b in (will, "", "src")
                                   for q in (join(b, path + ".py"), join(b, path))):
                            found.setdefault(name, dotted[name])
            for tok, target in found.items():
                hits.append((f, n, tok, target, moves.get(target) or folder_move(target)))
    verb = "would break" if moves_file else "still point at old locations"
    print(f"{len(moves)} file moves. {len(hits)} references {verb}.")
    print("Text matching: check each one. It cannot see paths built at run time, or anything outside this repo.\n")
    last = None
    for f, n, tok, target, to in hits[:top]:
        if f != last:
            print(f)
            last = f
        print(f"  {n}: {tok}" + (f"   ({target} -> {to})" if to else f"   ({target} is gone)"))
    if len(hits) > top:
        print(f"... {len(hits) - top} more (raise --top)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("survey")
    s.add_argument("repo", nargs="?", default=".")
    s.add_argument("--top", type=int, default=20)
    r = sub.add_parser("refs")
    r.add_argument("repo", nargs="?", default=".")
    g = r.add_mutually_exclusive_group(required=True)
    g.add_argument("--moves")
    g.add_argument("--since")
    r.add_argument("--top", type=int, default=200)
    a = ap.parse_args()
    if not os.path.isdir(a.repo):
        sys.exit(f"Not a directory: {a.repo}")
    repo = (git(a.repo, "rev-parse", "--show-toplevel") or a.repo).strip()
    if a.cmd == "survey":
        survey(repo, a.top)
    else:
        refs(repo, a.moves, a.since, a.top)


if __name__ == "__main__":
    main()
