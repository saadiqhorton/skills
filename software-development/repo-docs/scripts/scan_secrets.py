#!/usr/bin/env python3
"""Scan a repo's current files for secrets and content that shouldn't be public.
Standard library only. Prints masked matches; never prints a full secret.

Categories:
  SECRET  - credentials: cloud keys, tokens (GitHub, Slack, Stripe, OpenAI,
            Anthropic, Google, npm, PyPI...), private keys, passwords in URLs,
            and generic `api_key = "..."` style assignments with high entropy.
  LEAK    - things that are often accidental in public repos: private IP
            addresses, local absolute paths (/Users/name, C:\\Users\\name,
            /home/name), internal-looking hostnames (*.internal, *.corp, *.local,
            *.lan), and "do not publish / internal only" notes.

This only checks files as they are now, not git history. If a SECRET is found,
it is likely still in history too: rotate it regardless.
For a full history scan, tools like gitleaks or trufflehog are better if installed.

Usage:
  scan_secrets.py <repo> [--ignore GLOB ...] [--allow REGEX ...] [--json]
Exit code: 0 = nothing found, 1 = SECRET found, 2 = only LEAK findings.
"""
import argparse
import fnmatch
import json
import math
import os
import re
import subprocess
import sys

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build",
             ".tox", ".mypy_cache", ".pytest_cache", "target", ".next"}
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock",
              "Cargo.lock", "go.sum", "composer.lock", "Gemfile.lock", "uv.lock"}
MAX_BYTES = 1_000_000

SECRETS = [
    ("AWS access key", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("GitHub token", r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b"),
    ("GitHub fine-grained token", r"\bgithub_pat_[A-Za-z0-9_]{50,}\b"),
    ("GitLab token", r"\bglpat-[A-Za-z0-9_\-]{20,}\b"),
    ("Slack token", r"\bxox[abposr]-[A-Za-z0-9-]{10,}\b"),
    ("Slack webhook", r"https://hooks\.slack\.com/services/T[A-Za-z0-9_/]+"),
    ("Discord webhook", r"https://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d+/[\w-]+"),
    ("Stripe key", r"\b(?:sk|rk)_live_[A-Za-z0-9]{20,}\b"),
    ("Anthropic API key", r"\bsk-ant-[A-Za-z0-9_\-]{20,}\b"),
    ("OpenAI API key", r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_\-]{32,}\b"),
    ("Google API key", r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    ("npm token", r"\bnpm_[A-Za-z0-9]{36}\b"),
    ("PyPI token", r"\bpypi-AgE[A-Za-z0-9_\-]{50,}\b"),
    ("SendGrid key", r"\bSG\.[A-Za-z0-9_\-]{22}\.[A-Za-z0-9_\-]{43}\b"),
    ("Twilio key", r"\bSK[0-9a-fA-F]{32}\b"),
    ("Private key", r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY-----"),
    ("Password in URL", r"\b[a-z][a-z0-9+.-]*://[^\s:/@\"']+:([^\s@/\"']{3,})@[^\s\"']+"),
    ("JWT", r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
]
GENERIC = re.compile(
    r"(?i)\b(api[_-]?key|apikey|secret|client[_-]?secret|access[_-]?token|auth[_-]?token|password|passwd|pwd|token)"
    r"[\"']?\s*[:=]\s*[\"']([^\"'\s]{12,})[\"']")  # also "api_key": "..." in JSON/YAML
LEAKS = [
    ("Private IP", r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b"),
    ("Local path", r"(?:/Users/|/home/|[A-Za-z]:\\\\?Users\\\\?)[A-Za-z0-9._-]+[/\\]"),
    ("Internal hostname", r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:internal|corp|intranet|lan)\b"),
    ("Internal-only note", r"(?i)\b(?:do not (?:publish|share|commit)|internal only|confidential|not for public)\b"),
]
# Clear placeholder markers: skip any match that contains one.
PLACEHOLDER = re.compile(
    r"(?i)(x{4,}|\*{4,}|example|placeholder|your[_-]|<[^>]+>|\$\{|\{\{|changeme|redacted|\.\.\.)")
# Weaker hints, only trusted for generic `key = "..."` matches: a real token with a
# known prefix (AKIA..., ghp_...) can contain "1234" or "test" by chance.
WEAK_PLACEHOLDER = re.compile(r"(?i)(sample|dummy|test|fake|0000|1234|abcd)")
DEFAULT_ALLOW = [r"AKIAIOSFODNN7EXAMPLE", r"wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"]
LOCAL_PATH_OK = re.compile(r"(?i)/(?:home|Users)/(?:user|username|me|you|runner|name|example|\$user|<[^>]+>)[/\\]")


def entropy(s):
    if not s:
        return 0.0
    counts = {c: s.count(c) for c in set(s)}
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())


def mask(s):
    s = s.strip()
    return s[:4] + "…" + f"({len(s)} chars)" if len(s) > 4 else "****"


def ignored(rel, globs):
    return any(fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(rel, g.rstrip("*").rstrip("/") + "/*") for g in globs)


def list_files(root):
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "-co", "--exclude-standard", "-z"],
                             capture_output=True, check=True, timeout=60).stdout.decode("utf-8", "replace")
        files = [f for f in out.split("\0") if f]
        if files:
            return files
    except Exception:
        pass
    files = []
    for d, dirs, fns in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for fn in fns:
            files.append(os.path.relpath(os.path.join(d, fn), root).replace(os.sep, "/"))
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo")
    ap.add_argument("--ignore", action="append", default=[], help="glob of files to skip")
    ap.add_argument("--allow", action="append", default=[], help="regex of known-safe matches")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    root = os.path.abspath(a.repo)
    allow = [re.compile(r) for r in DEFAULT_ALLOW + a.allow]
    secret_res = [(n, re.compile(p)) for n, p in SECRETS]
    leak_res = [(n, re.compile(p)) for n, p in LEAKS]
    findings = []
    self_path = os.path.realpath(__file__)  # its own patterns would match themselves

    for rel in list_files(root):
        parts = rel.split("/")
        if any(p in SKIP_DIRS for p in parts[:-1]) or parts[-1] in SKIP_FILES or ignored(rel, a.ignore):
            continue
        path = os.path.join(root, rel)
        if os.path.realpath(path) == self_path:
            continue
        try:
            if not os.path.isfile(path) or os.path.getsize(path) > MAX_BYTES:
                continue
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            continue
        if b"\0" in data[:8000]:
            continue  # binary
        text = data.decode("utf-8", "replace")
        if parts[-1] in (".env.example", ".env.sample", ".env.template"):
            pass  # still scanned; placeholders filtered below
        for lineno, line in enumerate(text.split("\n"), 1):
            if len(line) > 2000:
                line = line[:2000]
            hits = []
            for name, rx in secret_res:
                for m in rx.finditer(line):
                    val = m.group(1) if m.groups() else m.group(0)
                    hits.append(("SECRET", name, m.group(0), val))
            for m in GENERIC.finditer(line):
                val = m.group(2)
                # passwords are shorter/less random than keys, so use a lower bar
                bar = 3.0 if m.group(1).lower() in ("password", "passwd", "pwd") else 3.5
                if entropy(val) >= bar and not re.fullmatch(r"[a-z_.]+", val):
                    hits.append(("SECRET", f"Hard-coded {m.group(1).lower()}", m.group(0), val))
            for name, rx in leak_res:
                for m in rx.finditer(line):
                    if name == "Local path" and LOCAL_PATH_OK.search(m.group(0)):
                        continue
                    hits.append(("LEAK", name, m.group(0), m.group(0)))
            seen = set()
            for cat, name, full, val in hits:
                if any(r.search(full) for r in allow):
                    continue
                if cat == "SECRET" and name != "Private key":
                    if PLACEHOLDER.search(val):
                        continue
                    if name.startswith("Hard-coded") and WEAK_PLACEHOLDER.search(val):
                        continue
                key = (cat, val)
                if key in seen:
                    continue
                seen.add(key)
                shown = mask(val) if cat == "SECRET" else full
                findings.append({"category": cat, "type": name, "file": rel, "line": lineno, "match": shown})

    secrets = [f for f in findings if f["category"] == "SECRET"]
    leaks = [f for f in findings if f["category"] == "LEAK"]
    if a.json:
        print(json.dumps({"secrets": secrets, "leaks": leaks}, indent=2))
    else:
        print(f"SECRET findings: {len(secrets)}")
        for f in secrets:
            print(f"  {f['file']}:{f['line']}  {f['type']}  {f['match']}")
        print(f"LEAK findings (review — may be fine): {len(leaks)}")
        for f in leaks:
            print(f"  {f['file']}:{f['line']}  {f['type']}  {f['match']}")
        if secrets:
            print("\nSecrets found: remove from files, then ROTATE them — they are likely in git history.")
    sys.exit(1 if secrets else (2 if leaks else 0))


if __name__ == "__main__":
    main()
