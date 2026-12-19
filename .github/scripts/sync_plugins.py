#!/usr/bin/env python3
"""Register every skill on disk in the plugin manifests. Run from the repo root.

  python3 .github/scripts/sync_plugins.py          # add missing entries/symlinks, fix versions
  python3 .github/scripts/sync_plugins.py --check  # only report; exit 1 if anything is out of sync

Adds one entry per skill to .claude-plugin/marketplace.json and .cursor-plugin/marketplace.json,
one symlink skills/<name> -> ../<category>/<name>, and any new category dir to
.codex-plugin/plugin.json "skills". Existing descriptions are kept; a new entry gets the first
sentence of the skill's description. Entries and symlinks for skills that no longer exist are removed.
"""
import json
import os
import re
import sys
from pathlib import Path

PER_SKILL = [Path(".claude-plugin/marketplace.json"), Path(".cursor-plugin/marketplace.json")]
CODEX_PLUGIN = Path(".codex-plugin/plugin.json")
INDEX = Path("skills")


def frontmatter(p):
    t = p.read_text()
    m = re.match(r"^---\n(.*?)\n---", t, re.S)
    return m.group(1) if m else ""


def field(fm, key):
    m = re.search(r"^%s:\s*(.*)$" % key, fm, re.M)
    if not m:
        return ""
    v = m.group(1).strip()
    if v in (">", "|", ">-", "|-"):
        lines = fm[m.end():].splitlines()
        v = " ".join(l.strip() for l in lines[1:] if l.startswith((" ", "\t")) or not l.strip())
    if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1]
    return v.strip()


def first_sentence(text):
    m = re.match(r"(.+?[.!?])(\s|$)", text)
    return (m.group(1) if m else text).strip()


def discover():
    skills = {}
    for p in sorted(Path(".").glob("*/*/SKILL.md")):
        if p.parts[0].startswith(".") or p.parts[0] == INDEX.name:
            continue
        fm = frontmatter(p)
        ver = ""
        meta = re.search(r"^metadata:\s*\n((?:[ \t]+.*\n?)+)", fm + "\n", re.M)
        if meta:
            ver = field(meta.group(1).replace("\n  ", "\n").lstrip(), "version")
        skills[p.parent.name] = {
            "dir": p.parent.as_posix(),
            "version": ver,
            "description": first_sentence(field(fm, "description")),
        }
    return skills


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def main():
    check = "--check" in sys.argv
    skills = discover()
    changes = []

    for path in PER_SKILL:
        data = json.loads(path.read_text())
        old = {e.get("name"): e for e in data.get("plugins", []) if isinstance(e, dict)}
        new = []
        for name, s in skills.items():
            e = dict(old.get(name) or {})
            want = {"name": name, "source": "./" + s["dir"], "version": s["version"]}
            if not e:
                e = {**want, "description": s["description"]}
                changes.append(f"{path}: add {name}")
            else:
                for k, v in want.items():
                    if e.get(k) != v:
                        changes.append(f"{path}: {name} {k} {e.get(k)!r} -> {v!r}")
                        e[k] = v
            new.append(e)
        for gone in sorted(set(old) - set(skills)):
            changes.append(f"{path}: remove {gone}")
        if new != data.get("plugins"):
            data["plugins"] = new
            if not check:
                dump(path, data)

    codex = json.loads(CODEX_PLUGIN.read_text())
    declared = codex.get("skills", [])
    declared = [declared] if isinstance(declared, str) else list(declared)
    have = {d.removeprefix("./").rstrip("/") for d in declared}
    for cat in sorted({s["dir"].split("/")[0] for s in skills.values()} - have):
        declared.append(f"./{cat}/")
        changes.append(f"{CODEX_PLUGIN}: add ./{cat}/")
    if not check and declared != codex.get("skills"):
        codex["skills"] = declared
        dump(CODEX_PLUGIN, codex)

    INDEX.mkdir(exist_ok=True)
    for name, s in skills.items():
        link = INDEX / name
        target = "../" + s["dir"]
        if not link.is_symlink() or os.readlink(link) != target:
            changes.append(f"{link}: symlink -> {target}")
            if not check:
                if link.is_symlink() or link.exists():
                    link.unlink()
                link.symlink_to(target)
    for link in sorted(INDEX.iterdir()):
        if link.name not in skills:
            changes.append(f"{link}: remove")
            if not check and link.is_symlink():
                link.unlink()

    for c in changes:
        print(("out of sync: " if check else "fixed: ") + c)
    if not changes:
        print("OK: plugin manifests list every skill")
    sys.exit(1 if check and changes else 0)


if __name__ == "__main__":
    main()
