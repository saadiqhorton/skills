#!/usr/bin/env python3
"""Flag harness-specific terms in skill files.

Skills in this repo must work with any coding agent harness. A line that names one
harness's tools, paths, or commands is flagged unless:
  - it sits between harness-section markers:
        <!-- harness:start -->  ...  <!-- harness:end -->   (Markdown)
        # harness:start         ...  # harness:end          (scripts, comments)
    and that section also names another harness or says "fallback"/"any agent";
  - the line itself also names another harness (a comparison, e.g. "Codex, Claude Code, Cursor");
  - the file:line is listed in .github/harness-allowlist.txt.

Imported by check_repo.py.
"""
import re
from pathlib import Path

# Terms tied to one harness. Extend when a new harness-only term shows up.
TERMS = [
    (re.compile(r"\bClaude(?: Code)?\b"), "Claude"),
    (re.compile(r"(?:^|[^\w.-])(?:~|\$HOME)?(?:[\w.-]+/)*\.claude(?![\w-])"), ".claude path"),
    (re.compile(r"\bCLAUDE\.md\b"), "CLAUDE.md"),
    (re.compile(r"\$\{?CLAUDE_[A-Z_]+"), "CLAUDE_* variable"),
    (re.compile(r"\$ARGUMENTS\b"), "$ARGUMENTS"),
    (re.compile(r"\b(?:AskUserQuestion|TodoWrite|MultiEdit)\b"), "Claude Code tool name"),
    (re.compile(r"\bdisable-model-invocation\b"), "disable-model-invocation"),
    (re.compile(r"\bultracode\b", re.I), "ultracode"),
]
OTHER_HARNESS = re.compile(
    r"\b(?:Codex|Cursor|Gemini|OpenCode|Copilot|Windsurf|Amp|Goose|Junie|Cline)\b|AGENTS\.md|\.agents/",
    re.I)
PORTABLE = re.compile(r"\b(?:fallback|any (?:coding )?agent|other harness(?:es)?|harness-agnostic)\b", re.I)
START = re.compile(r"harness:start\b")
END = re.compile(r"harness:end\b")
TEXT_EXT = {".md", ".txt", ".sh", ".py", ".js", ".ps1", ".yml", ".yaml", ".json", ".toml"}
ALLOWLIST = Path(".github/harness-allowlist.txt")

FIX = ("Fix: use harness-neutral wording (\"your agent\", \"read the file\", \"run the command\", "
       "AGENTS.md alongside CLAUDE.md), or move the line into a per-harness section marked "
       "`<!-- harness:start -->` / `<!-- harness:end -->` that also gives another harness's equivalent "
       "or a fallback that works in any agent. Last resort: add `<path>:<line>  # reason` to "
       ".github/harness-allowlist.txt.")


def load_allowlist():
    allowed = set()
    if ALLOWLIST.exists():
        for raw in ALLOWLIST.read_text().splitlines():
            line = raw.split("#", 1)[0].strip()
            if line:
                allowed.add(line)
    return allowed


def scan_file(path, allowed):
    findings = []
    try:
        lines = Path(path).read_text().splitlines()
    except (UnicodeDecodeError, OSError):
        return findings
    in_section = False
    section = []
    sections = []
    for n, text in enumerate(lines, 1):
        starts, ends = bool(START.search(text)), bool(END.search(text))
        if starts and in_section:
            findings.append((n, "repeated harness:start",
                             "a second harness:start before harness:end; close the first section first"))
            sections.append(section)
            section = []
            continue
        if starts:
            in_section = True
            section = []
            if ends:  # one-line section: start and end on the same line
                sections.append([(n, text)])
                in_section = False
            continue
        if ends:
            if in_section:
                sections.append(section)
            else:
                findings.append((n, "harness:end without harness:start", "end marker with no open section"))
            in_section = False
            continue
        if in_section:
            section.append((n, text))
            continue
        hit = next((label for rx, label in TERMS if rx.search(text)), None)
        if (hit and not OTHER_HARNESS.search(text) and not PORTABLE.search(text)
                and f"{path}:{n}" not in allowed):
            findings.append((n, hit, text.strip()))
    if in_section:
        findings.append((len(lines), "unclosed harness:start",
                         "section opened but never closed with harness:end"))
    for sec in sections:
        body = "\n".join(t for _, t in sec)
        if not (OTHER_HARNESS.search(body) or PORTABLE.search(body)):
            first = sec[0][0] if sec else 0
            findings.append((first, "single-harness section",
                             "marked section names no other harness and no fallback"))
    return findings


def check_harness(files, skill_dirs, err):
    allowed = load_allowlist()
    roots = [str(d) + "/" for d in skill_dirs]
    for f in sorted(files):
        if not any(f.startswith(r) for r in roots) or Path(f).suffix.lower() not in TEXT_EXT:
            continue
        for n, label, text in scan_file(f, allowed):
            snippet = text if len(text) <= 100 else text[:97] + "..."
            err(f"{f}:{n}: harness-specific term ({label}): {snippet}\n    {FIX}")
