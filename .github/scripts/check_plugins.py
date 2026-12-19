#!/usr/bin/env python3
"""Check the plugin/marketplace manifests that let each harness install this repo.

Layout (see PLUGIN-MANIFESTS.md):
  .claude-plugin/marketplace.json   Claude Code: one entry per skill, source = the skill folder
  .cursor-plugin/marketplace.json   Cursor: same shape, one entry per skill
  .codex-plugin/plugin.json         Codex: one plugin for the repo, "skills" lists the category dirs
  .agents/plugins/marketplace.json  Codex repo marketplace, points at the repo root plugin
  .github/plugin/marketplace.json   GitHub Copilot marketplace, points at the repo root plugin
  gemini-extension.json             Gemini CLI extension; it loads skills from skills/<name>/
  skills/<name>                     symlink to <category>/<name>, read by Gemini CLI (and Copilot)

Checks: every manifest parses; every skill on disk is listed (per-skill entries, category
dirs, or symlinks); every listed path exists; per-skill entry versions match SKILL.md
metadata.version; symlinks point at the right folder. When `claude` is on PATH, its
official `claude plugin validate` runs too.

Imported by check_repo.py.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

CLAUDE_MKT = Path(".claude-plugin/marketplace.json")
CURSOR_MKT = Path(".cursor-plugin/marketplace.json")
CODEX_PLUGIN = Path(".codex-plugin/plugin.json")
CODEX_MKT = Path(".agents/plugins/marketplace.json")
COPILOT_MKT = Path(".github/plugin/marketplace.json")
GEMINI_EXT = Path("gemini-extension.json")
SKILLS_INDEX = Path("skills")
BUNDLE = "saadiq-skills"


def load(path, err):
    if not path.exists():
        err(f"{path}: missing. See PLUGIN-MANIFESTS.md for the plugin manifest layout.")
        return None
    try:
        return json.loads(path.read_text())
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        err(f"{path}: does not parse as JSON ({e}).")
        return None


def rel(p):
    return str(p).removeprefix("./").rstrip("/")


def check_per_skill(path, data, skills, versions, err):
    """Claude Code / Cursor marketplace: one plugin entry per skill folder."""
    if not isinstance(data, dict):
        return
    for key in ("name", "owner", "plugins"):
        if key not in data:
            err(f"{path}: missing required field `{key}`.")
    entries = data.get("plugins")
    if not isinstance(entries, list):
        err(f"{path}: `plugins` must be a list.")
        return
    listed = {}
    for e in entries:
        if not isinstance(e, dict) or "name" not in e or "source" not in e:
            err(f"{path}: every plugin entry needs `name` and `source`.")
            continue
        src = e["source"] if isinstance(e["source"], str) else (e["source"] or {}).get("path", "")
        src = rel(src)
        if not Path(src).is_dir():
            err(f"{path}: entry `{e['name']}` points at {src or '?'}, which does not exist.")
            continue
        name = Path(src).name
        if e["name"] != name:
            err(f"{path}: entry `{e['name']}` points at {src}; name the entry `{name}`.")
        if name not in skills:
            err(f"{path}: entry `{e['name']}` points at {src}, which is not a skill folder. Remove it.")
            continue
        listed[name] = e
        want = versions.get(name)
        if want and e.get("version") != want:
            err(f"{path}: entry `{name}` has version {e.get('version')!r} but SKILL.md metadata.version "
                f"is {want}. Make them match.")
    for name in sorted(set(skills) - set(listed)):
        d = skills[name].as_posix()
        err(f"{path}: skill `{name}` is not listed. Add "
            f'{{"name": "{name}", "source": "./{d}", "version": "{versions.get(name, "0.0.0")}"}} to `plugins`.')


def check_bundle_marketplace(path, data, source_of, err):
    if not isinstance(data, dict):
        return
    entries = data.get("plugins")
    if not isinstance(entries, list):
        err(f"{path}: `plugins` must be a list.")
        return
    hit = [e for e in entries if isinstance(e, dict) and e.get("name") == BUNDLE]
    if not hit:
        err(f"{path}: no plugin entry named `{BUNDLE}`.")
        return
    raw = hit[0].get("source")
    if raw is None or (isinstance(raw, dict) and not raw.get("path")):
        err(f"{path}: `{BUNDLE}` has no `source`; set it to the repo root `./`.")
        return
    src = rel(source_of(raw))
    if src not in ("", "."):
        err(f"{path}: `{BUNDLE}` source is {src!r}; it must be the repo root \"./\" so every skill ships.")


def check_codex_plugin(data, skills, err):
    path = CODEX_PLUGIN
    if not isinstance(data, dict):
        return
    if data.get("name") != BUNDLE:
        err(f"{path}: `name` must be `{BUNDLE}` to match the marketplace entries.")
    declared = data.get("skills", [])
    declared = [declared] if isinstance(declared, str) else declared
    if not isinstance(declared, list):
        err(f"{path}: `skills` must be a path or a list of paths.")
        return
    cats = set()
    for s in declared:
        s = rel(str(s))
        if not Path(s).is_dir():
            err(f"{path}: `skills` lists {s}, which does not exist.")
        cats.add(s)
    for name, d in sorted(skills.items()):
        cat = d.parent.name
        if cat not in cats:
            err(f"{path}: skill `{name}` is in {cat}/, which `skills` does not list. Add \"./{cat}/\".")
    # A root plugin.json turns on the portable Agent Plugins format, which reads only skills/.
    # Codex drops the symlinks there when it installs, so the skills would not load (tested, codex-cli 0.175.0).
    if Path("plugin.json").exists():
        err("plugin.json: a root Agent Plugins manifest makes Codex ignore .codex-plugin/plugin.json and "
            "load only skills/, whose symlinks Codex drops on install. Remove the root plugin.json.")


def check_gemini(data, skills, err):
    if isinstance(data, dict):
        for key in ("name", "version"):
            if not data.get(key):
                err(f"{GEMINI_EXT}: missing required field `{key}`.")
    if not SKILLS_INDEX.is_dir():
        err("skills/: missing. Gemini CLI loads extension skills only from skills/<name>/SKILL.md; "
            "add a symlink skills/<name> -> ../<category>/<name> for each skill.")
        return
    present = {p.name for p in SKILLS_INDEX.iterdir()}
    for name, d in sorted(skills.items()):
        link = SKILLS_INDEX / name
        if name not in present:
            err(f"skills/{name}: missing. Run `ln -s ../{d.as_posix()} skills/{name}`.")
            continue
        if not link.is_symlink():
            err(f"skills/{name}: must be a symlink to ../{d.as_posix()}, not a copy (copies drift).")
            continue
        target = os.readlink(link)
        if target.rstrip("/") != f"../{d.as_posix()}":
            err(f"skills/{name}: points at {target}; it must point at ../{d.as_posix()}.")
        elif not (link / "SKILL.md").is_file():
            err(f"skills/{name}: broken symlink.")
    for extra in sorted(present - set(skills)):
        err(f"skills/{extra}: no skill named {extra} exists. Remove the symlink.")


def check_claude_cli(err):
    claude = shutil.which("claude")
    if not claude:
        print("note: `claude` not on PATH; skipped `claude plugin validate`.")
        return
    r = subprocess.run([claude, "plugin", "validate", ".", "--json"], capture_output=True, text=True)
    try:
        out = json.loads(r.stdout)
    except json.JSONDecodeError:
        err(f"`claude plugin validate .` gave no JSON (exit {r.returncode}): {(r.stdout + r.stderr).strip()[:300]}")
        return
    if not out.get("success"):
        msgs = [e.get("message", str(e)) for e in out.get("manifest", {}).get("errors", [])]
        for c in out.get("contents", []) or []:
            msgs += [e.get("message", str(e)) for e in c.get("errors", [])]
        err("`claude plugin validate .` failed: " + "; ".join(msgs or [f"exit {r.returncode}"]))
    else:
        print("note: `claude plugin validate .` passed.")


def check_plugins(skills, versions, err):
    """skills: {name: Path(<category>/<name>)}; versions: {name: metadata.version}."""
    check_per_skill(CLAUDE_MKT, load(CLAUDE_MKT, err), skills, versions, err)
    check_per_skill(CURSOR_MKT, load(CURSOR_MKT, err), skills, versions, err)
    check_codex_plugin(load(CODEX_PLUGIN, err), skills, err)
    check_bundle_marketplace(CODEX_MKT, load(CODEX_MKT, err),
                             lambda s: s.get("path", "") if isinstance(s, dict) else (s or ""), err)
    check_bundle_marketplace(COPILOT_MKT, load(COPILOT_MKT, err),
                             lambda s: s if isinstance(s, str) else (s or {}).get("path", ""), err)
    check_gemini(load(GEMINI_EXT, err), skills, err)
    check_claude_cli(err)
