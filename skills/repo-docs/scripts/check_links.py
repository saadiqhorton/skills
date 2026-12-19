#!/usr/bin/env python3
"""Check links and images in a repo's Markdown files. Standard library only.

What it checks (do the same by hand if Python isn't available):
  * Relative links/images point to files or folders that exist.
  * In-repo anchors (#heading, other.md#heading) match a real heading, using
    GitHub's slug rules (lowercase, drop punctuation, spaces -> hyphens,
    duplicate headings get -1, -2, ...), plus explicit <a name/id> anchors.
  * With --external: http(s) URLs respond with a status below 400. 401/403/407/429
    and network errors are reported as UNVERIFIED (blocked here), not broken.
  * Never fetches private, loopback or link-local addresses (or redirects to them).
  * Placeholder targets in templates (URL, URL_BEFORE, <link>) are skipped.
  * Absolute links to the repo's own GitHub blob/tree URLs are reported as
    a suggestion to use relative links (they break on forks and branches).

Links inside fenced or inline code are ignored.

Usage:
  check_links.py <repo> [--external] [--ignore GLOB ...] [--ignore-url REGEX ...] [--json]
Exit code: 0 = no problems, 1 = problems found.
"""
import argparse
import fnmatch
import http.client
import ipaddress
import json
import os
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build",
             ".tox", ".mypy_cache", ".pytest_cache", "site", ".next", "target"}
MD_EXT = (".md", ".markdown", ".mdx")

INLINE = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'(][^)]*[\"')])?\s*\)")
REFDEF = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s+.*)?$", re.M)
HTML = re.compile(r"<(?:a|img|source)\b[^>]*?\s(?:href|src)\s*=\s*[\"']([^\"']+)[\"']", re.I)
HTML_ANCHOR = re.compile(r"<a\b[^>]*?\s(?:name|id)\s*=\s*[\"']([^\"']+)[\"']", re.I)
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
SETEXT = re.compile(r"^\s{0,3}(=+|-+)\s*$")
FENCE = re.compile(r"^\s{0,3}(```|~~~)")
PLACEHOLDER_TARGET = re.compile(r"^(?:[A-Z][A-Z0-9_]*|<[^>]*>)$")
# Statuses that usually mean "this client was refused", not "the page is gone":
# auth walls, bot blocks, rate limits, proxies. Reported as unverified, not broken.
UNVERIFIABLE = {401, 403, 407, 429}


def strip_code(text, inline=True):
    """Blank out fenced code blocks (and inline code unless inline=False), keeping line numbers."""
    out, in_fence, marker = [], False, None
    for line in text.split("\n"):
        m = FENCE.match(line)
        if m:
            if not in_fence:
                in_fence, marker = True, m.group(1)
            elif m.group(1) == marker:
                in_fence = False
            out.append("")
            continue
        if in_fence:
            out.append("")
        else:
            out.append(re.sub(r"`[^`]*`", "", line) if inline else line)
    return "\n".join(out)


def slugify(text):
    text = re.sub(r"<[^>]+>", "", text)                 # html tags
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links -> text
    text = text.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def anchors_for(path, cache):
    if path in cache:
        return cache[path]
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            raw = f.read()
    except OSError:
        cache[path] = set()
        return cache[path]
    # Headings keep their inline code: GitHub slugs "# Using `foo`" as "using-foo".
    text = strip_code(raw, inline=False)
    seen, anchors = {}, set()
    lines = text.split("\n")
    for i, line in enumerate(lines):
        title = None
        m = HEADING.match(line)
        if m:
            title = m.group(2)
        elif i > 0 and SETEXT.match(line) and lines[i - 1].strip() and not HEADING.match(lines[i - 1]):
            title = lines[i - 1].strip()
        if title is None:
            continue
        base = slugify(title)
        n = seen.get(base, 0)
        anchors.add(base if n == 0 else f"{base}-{n}")
        seen[base] = n + 1
    # <a id> tags only count outside code; ones shown inside code samples aren't real anchors.
    anchors.update(a.lower() for a in HTML_ANCHOR.findall(strip_code(raw)))
    cache[path] = anchors
    return anchors


def ignored(rel, globs):
    return any(fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(rel, g.rstrip("*").rstrip("/") + "/*") for g in globs)


def md_files(root, globs):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for fn in files:
            if fn.lower().endswith(MD_EXT):
                p = os.path.join(d, fn)
                rel = os.path.relpath(p, root).replace(os.sep, "/")
                if not ignored(rel, globs):
                    yield p, rel


def repo_slug(root):
    try:
        with open(os.path.join(root, ".git", "config"), encoding="utf-8") as f:
            cfg = f.read()
    except OSError:
        return None
    m = re.search(r"url\s*=\s*\S*github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?\s*$", cfg, re.M)
    return m.group(1).lower() if m else None


def private_host(url):
    """True if the URL's host is, or resolves to, a non-public address.

    Docs can come from outside contributors, and this may run on a cloud machine,
    so never fetch loopback, private, link-local (e.g. cloud metadata at
    169.254.169.254) or other non-global addresses, directly or via redirect.
    """
    host = (urllib.parse.urlsplit(url).hostname or "").rstrip(".").lower()
    if not host or host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        return True
    try:
        addrs = {ai[4][0] for ai in socket.getaddrinfo(host, None)}
    except OSError:
        return False  # unresolvable: let the request fail normally
    return any(_non_global(a) for a in addrs)


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if private_host(newurl):
            raise urllib.error.URLError("redirect to a private address, not followed")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _non_global(ip):
    try:
        return not ipaddress.ip_address(ip.split("%")[0]).is_global
    except ValueError:
        return True


class _PeerCheck:
    """Refuse the connection if the address actually connected to isn't public.

    private_host() runs before the request, but urllib resolves the name again
    when it connects, so a domain could answer differently the second time (DNS
    rebinding). Checking the connected socket's peer closes that gap. Behind a
    proxy the peer is the proxy itself, so only the pre-check applies there.
    """
    def connect(self):
        super().connect()
        if getattr(self, "_tunnel_host", None) or self._via_proxy:
            return
        if _non_global(self.sock.getpeername()[0]):
            self.sock.close()
            raise OSError("connected to a private address, aborted")


class _GuardedHTTP(_PeerCheck, http.client.HTTPConnection):
    _via_proxy = False  # set per request in _HTTPHandler.http_open


class _GuardedHTTPS(_PeerCheck, http.client.HTTPSConnection):
    _via_proxy = False  # https through a proxy is a CONNECT tunnel (_tunnel_host)


class _HTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        # Plain http through a proxy connects to the proxy, not the target. Ask the
        # request itself rather than re-reading proxy env vars, so the flag always
        # matches how this request is actually routed.
        via_proxy = req.has_proxy()

        def connection(*args, **kwargs):
            conn = _GuardedHTTP(*args, **kwargs)
            conn._via_proxy = via_proxy
            return conn
        return self.do_open(connection, req)


class _HTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_GuardedHTTPS, req, context=self._context)


_OPENER = urllib.request.build_opener(_SafeRedirect, _HTTPHandler, _HTTPSHandler)


def check_external(url, timeout=12):
    if private_host(url):
        return None, "private/internal address, not fetched"
    headers = {"User-Agent": "Mozilla/5.0 (repo-docs link checker)"}
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers=headers)
            with _OPENER.open(req, timeout=timeout) as r:
                return r.status, None
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (403, 404, 405, 429, 501):
                continue  # many servers reject HEAD; retry with GET
            return e.code, None
        except Exception as e:  # network errors, timeouts, TLS
            if method == "HEAD":
                continue
            return None, type(e).__name__ + ": " + str(e)[:120]
    return None, "unreachable"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo")
    ap.add_argument("--external", action="store_true", help="also check http(s) URLs")
    ap.add_argument("--ignore", action="append", default=[], help="glob of files to skip")
    ap.add_argument("--ignore-url", action="append", default=[], help="regex of URLs to skip")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    a = ap.parse_args()

    root = os.path.abspath(a.repo)
    url_skip = [re.compile(r) for r in a.ignore_url]
    slug = repo_slug(root)
    cache, problems, suggestions, external = {}, [], [], {}

    for path, rel in md_files(root, a.ignore):
        with open(path, encoding="utf-8", errors="replace") as f:
            text = strip_code(f.read())
        for lineno, line in enumerate(text.split("\n"), 1):
            targets = INLINE.findall(line) + HTML.findall(line)
            m = REFDEF.match(line)
            if m:
                targets.append(m.group(1))
            for t in targets:
                t = t.strip()
                if not t or t.startswith(("mailto:", "tel:", "data:", "javascript:", "{{", "{%")):
                    continue
                if PLACEHOLDER_TARGET.match(t):
                    continue  # template placeholders like URL or URL_BEFORE
                where = f"{rel}:{lineno}"
                if re.match(r"^[a-z][a-z0-9+.-]*://", t, re.I) or t.startswith("//"):
                    if any(r.search(t) for r in url_skip):
                        continue
                    if slug and re.search(rf"github\.com/{re.escape(slug)}/(blob|tree)/", t, re.I):
                        suggestions.append({"where": where, "link": t, "issue": "absolute link to this repo; a relative link survives forks/branches"})
                    if t.lower().startswith(("http://", "https://")):
                        external.setdefault(t, []).append(where)
                    continue
                url_part, _, frag = t.partition("#")
                url_part = urllib.parse.unquote(url_part.split("?")[0])
                if url_part:
                    if url_part.startswith("/"):
                        target = os.path.join(root, url_part.lstrip("/"))
                    else:
                        target = os.path.normpath(os.path.join(os.path.dirname(path), url_part))
                    if not os.path.exists(target):
                        problems.append({"where": where, "link": t, "issue": "target not found"})
                        continue
                else:
                    target = path
                if frag and target.lower().endswith(MD_EXT) and os.path.isfile(target):
                    if frag.lower() not in anchors_for(target, cache) and not re.match(r"^L\d+(-L\d+)?$", frag):
                        problems.append({"where": where, "link": t, "issue": "anchor not found"})

    ext_results, unverified = [], []
    if a.external and external:
        with ThreadPoolExecutor(max_workers=8) as ex:
            for url, (status, err) in zip(external, ex.map(check_external, external)):
                entry = {"where": external[url], "link": url, "issue": err or f"HTTP {status}"}
                if err or status in UNVERIFIABLE:
                    unverified.append(entry)  # network blocked, refused or rate-limited
                elif status and status >= 400:
                    ext_results.append(entry)

    if a.json:
        print(json.dumps({"broken": problems, "external_failures": ext_results,
                          "external_unverified": unverified,
                          "suggestions": suggestions,
                          "external_checked": bool(a.external), "external_count": len(external)}, indent=2))
    else:
        print(f"Broken in-repo links/images/anchors: {len(problems)}")
        for p in problems:
            print(f"  {p['where']}: {p['link']}  ({p['issue']})")
        if a.external:
            print(f"External URLs checked: {len(external)}, broken: {len(ext_results)}, "
                  f"could not verify: {len(unverified)}")
            for p in ext_results:
                print(f"  BROKEN {', '.join(p['where'][:3])}: {p['link']}  ({p['issue']})")
            for p in unverified:
                print(f"  UNVERIFIED {', '.join(p['where'][:3])}: {p['link']}  ({p['issue']})")
            if unverified:
                print("  (Unverified = refused, rate-limited or unreachable from here. Check by hand or with an API; don't call them broken.)")
        else:
            print(f"External URLs found (not checked; use --external): {len(external)}")
        if suggestions:
            print(f"Suggestions: {len(suggestions)}")
            for p in suggestions:
                print(f"  {p['where']}: {p['link']}  ({p['issue']})")
    sys.exit(1 if problems or ext_results else 0)


if __name__ == "__main__":
    main()
