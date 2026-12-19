#!/usr/bin/env python3
"""Repo structure checks for saadiqhorton/skills. Run from the repo root.

  python3 .github/scripts/check_repo.py                 # structure checks
  python3 .github/scripts/check_repo.py --base origin/main   # + CHANGELOG diff check

Every error message names the fix. Needs skills-ref (`pip install skills-ref`) on PATH.
"""
import json
import shutil
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_harness import check_harness  # noqa: E402
from check_plugins import check_plugins, SKILLS_INDEX  # noqa: E402

REPO = "saadiqhorton/skills"
ROOT = Path(".")
FORBIDDEN_DIRS = {"plan", "plans", ".plans", "archive", "archives"}
FORBIDDEN_FILE = re.compile(r"(^|[-_.])plans?\.md$", re.I)
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
errors = []
# PyPI skills-ref installs the CLI as `agentskills`; a source install names it `skills-ref`.
SKILLS_REF = shutil.which("skills-ref") or shutil.which("agentskills")


def err(msg):
    errors.append(msg)


def git_files():
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                         capture_output=True, text=True, check=True).stdout
    return [p for p in out.splitlines() if Path(p).exists()]


def section(text, heading_re):
    """Text from a heading matching heading_re to the next heading of the same or higher level."""
    m = re.search(heading_re, text, re.M)
    if not m:
        return None
    level = len(re.match(r"#+", m.group(0)).group(0))
    rest = text[m.end():]
    nxt = re.search(r"^#{1,%d} " % level, rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def check_no_plans(files):
    for f in files:
        parts = Path(f).parts
        if any(p.lower() in FORBIDDEN_DIRS for p in parts[:-1]) or FORBIDDEN_FILE.search(parts[-1]):
            err(f"{f}: plan/archive files are not allowed. Track unfinished work in a GitHub issue "
                f"and delete the file; git history is the archive.")


def skill_dirs(files):
    skills, categories = {}, set()
    for f in files:
        p = Path(f)
        if p.parts[0].startswith(".") or len(p.parts) < 2:
            continue
        if p.parts[0] == SKILLS_INDEX.name:  # plugin index of symlinks, checked by check_plugins
            continue
        categories.add(p.parts[0])
        if p.name == "SKILL.md":
            if len(p.parts) != 3:
                err(f"{f}: SKILL.md must live at <category>/<skill>/SKILL.md.")
                continue
            skills[p.parent.name] = p.parent
    for f in files:
        p = Path(f)
        if (len(p.parts) >= 3 and not p.parts[0].startswith(".") and p.parts[0] != SKILLS_INDEX.name
                and p.parts[1] not in skills):
            err(f"{p.parts[0]}/{p.parts[1]}/: every folder under a category must be a skill with a SKILL.md.")
            skills[p.parts[1]] = None  # report once
    return {k: v for k, v in skills.items() if v}, categories


def props(skill_dir):
    r = subprocess.run([SKILLS_REF, "validate", str(skill_dir)], capture_output=True, text=True)
    if r.returncode != 0:
        err(f"{skill_dir}: fails `skills-ref validate` (Agent Skills spec, https://agentskills.io/specification). "
            f"Allowed frontmatter: name, description, license, compatibility, metadata, allowed-tools.\n"
            + (r.stdout + r.stderr).strip())
        return None
    return json.loads(subprocess.run([SKILLS_REF, "read-properties", str(skill_dir)],
                                     capture_output=True, text=True, check=True).stdout)


def skill_versions(skills):
    versions = {}
    for name, d in skills.items():
        try:
            p = json.loads(subprocess.run([SKILLS_REF, "read-properties", str(d)],
                                          capture_output=True, text=True, check=True).stdout)
            versions[name] = (p.get("metadata") or {}).get("version")
        except (subprocess.CalledProcessError, json.JSONDecodeError):
            pass
    return versions


def check_skills(skills, categories):
    readme = Path("README.md").read_text()
    cats_md = Path("CATEGORIES.md").read_text()
    changelog = Path("CHANGELOG.md").read_text()

    if not re.search(r"^## \[Unreleased\]", changelog, re.M):
        err("CHANGELOG.md: missing a `## [Unreleased]` section.")

    cat_rows = {m.group(1): m.group(0) for m in re.finditer(r"^\|\s*`([^`/]+)/`\s*\|.*$", cats_md, re.M)}
    for c in sorted(categories):
        if c not in cat_rows:
            err(f"{c}/: top-level folder is not a category in CATEGORIES.md. Add a row `| `{c}/` | ... |` or move it.")

    readme_skills = set()
    for d in sorted(skills.values()):
        name, cat = d.name, d.parent.name
        p = props(d)
        if p is None:
            continue
        version = (p.get("metadata") or {}).get("version")
        if not version or not SEMVER.match(version):
            err(f"{d}/SKILL.md: set frontmatter `metadata.version` to a quoted semver string, e.g. version: \"1.0.0\".")
        if not (d / "README.md").exists():
            err(f"{d}/README.md: missing. Every skill ships a human-facing README.md with its install line.")
        elif f"npx skills add {REPO}@{name}" not in (d / "README.md").read_text():
            err(f"{d}/README.md: add the install line `npx skills add {REPO}@{name}`.")

        table = section(readme, r"^### `%s/`" % re.escape(cat))
        row = None
        if table is None:
            err(f"README.md: add a `### `{cat}/`` heading with a skills table (Skill | Version | Source | Purpose).")
        else:
            row = re.search(r"^\|\s*\[`%s/`\]\(\./%s/%s/?\)\s*\|\s*([^|]*)\|([^|]*)\|([^|]*)\|\s*$"
                            % (re.escape(name), re.escape(cat), re.escape(name)), table, re.M)
            if not row:
                err(f"README.md: add a row for {name} under `### `{cat}/``: "
                    f"| [`{name}/`](./{cat}/{name}) | v{version} | <source> | <purpose> |")
            else:
                readme_skills.add(name)
                if version and row.group(1).strip() != f"v{version}":
                    err(f"README.md: {name} shows {row.group(1).strip()} but SKILL.md metadata.version is {version}. Make them match.")
                if not row.group(2).strip() or not row.group(3).strip():
                    err(f"README.md: {name} row needs non-empty Source and Purpose cells.")
        if f"npx skills add {REPO}@{name}\n" not in readme:
            err(f"README.md: add `npx skills add {REPO}@{name}` to the Install block.")
        if cat in cat_rows and f"`{name}/`" not in cat_rows[cat]:
            err(f"CATEGORIES.md: list `{name}/` in the Examples cell of the `{cat}/` row.")
        if version and f"`{name}` v{version}" not in changelog:
            err(f"CHANGELOG.md: add an entry for **`{name}` v{version}** under [Unreleased] (Added/Changed/Removed).")

    for m in re.finditer(r"^\|\s*\[`([^`/]+)/`\]\(\./([^)]+)\)", readme, re.M):
        if m.group(1) not in skills:
            err(f"README.md: table row for {m.group(1)} points at ./{m.group(2)}, which has no SKILL.md. Remove the row.")
    for m in re.finditer(rf"npx skills add {REPO}@([\w.-]+)", readme):
        if m.group(1) not in skills:
            err(f"README.md: install line for {m.group(1)} but no such skill exists. Remove it.")


def check_changelog_diff(base):
    changed = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"],
                             capture_output=True, text=True, check=True).stdout.split()
    if not changed:
        return
    old = subprocess.run(["git", "show", f"{base}:CHANGELOG.md"], capture_output=True, text=True).stdout
    new = Path("CHANGELOG.md").read_text()
    pat = r"^## \[Unreleased\]"
    if (section(old, pat) or "") == (section(new, pat) or ""):
        err(f"CHANGELOG.md: this change touches {len(changed)} file(s) but adds nothing under `## [Unreleased]`. "
            f"Add a line under Added/Changed/Removed.")


def main():
    if not SKILLS_REF:
        sys.exit("ERROR: skills-ref not found. Install it with `pip install skills-ref`.")
    files = git_files()
    check_no_plans(files)
    skills, categories = skill_dirs(files)
    check_skills(skills, categories)
    check_harness(files, skills.values(), err)
    check_plugins(skills, skill_versions(skills), err)
    if "--base" in sys.argv:
        check_changelog_diff(sys.argv[sys.argv.index("--base") + 1])
    for e in errors:
        print(f"::error::{e}" if "GITHUB_ACTIONS" in __import__("os").environ else f"ERROR: {e}")
    if errors:
        sys.exit(1)
    print(f"OK: {len(skills)} skills in {len(categories)} categories")


if __name__ == "__main__":
    main()
