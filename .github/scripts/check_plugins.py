#!/usr/bin/env python3
"""Check the plugin/marketplace manifests that let each harness install this repo.

Layout (see .github/PLUGIN-MANIFESTS.md):
  skills/<name>/                    every skill, as a real folder
  .claude-plugin/marketplace.json   Claude Code: one entry per skill, source = ./skills/<name>
  .cursor-plugin/marketplace.json   Cursor: same shape, one entry per skill
  .codex-plugin/plugin.json         Codex: one plugin for the repo, "skills" = ./skills/
  .agents/plugins/marketplace.json  Codex repo marketplace, points at the repo root plugin
  .github/plugin/marketplace.json   GitHub Copilot marketplace, points at the repo root plugin
  gemini-extension.json             Gemini CLI extension; it loads skills from skills/<name>/

Checks: every manifest parses; every skill on disk is listed in the per-skill marketplaces;
per-skill entries point at ./skills/<name>; Codex's "skills" points at ./skills/; every listed
path exists; per-skill entry versions match SKILL.md metadata.version; skills/ holds no
symlinks. When `claude` is on PATH, its official `claude plugin validate` runs too.

Imported by check_repo.py.
"""
import json
import shutil
import subprocess
from pathlib import Path

CLAUDE_MKT = Path(".claude-plugin/marketplace.json")
CURSOR_MKT = Path(".cursor-plugin/marketplace.json")
CODEX_PLUGIN = Path(".codex-plugin/plugin.json")
CODEX_MKT = Path(".agents/plugins/marketplace.json")
COPILOT_MKT = Path(".github/plugin/marketplace.json")
GEMINI_EXT = Path("gemini-extension.json")
SKILLS_DIR = Path("skills")
BUNDLE = "saadiq-skills"
DOCS = ".github/PLUGIN-MANIFESTS.md"


def load(path, err):
    if not path.exists():
        err(f"{path}: missing. See {DOCS} for the plugin manifest layout.")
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
        if src != f"skills/{name}":
            err(f"{path}: entry `{name}` points at {src}; skills live at skills/{name}. "
                f"Set \"source\": \"./skills/{name}\".")
        listed[name] = e
        want = versions.get(name)
        if want and e.get("version") != want:
            err(f"{path}: entry `{name}` has version {e.get('version')!r} but SKILL.md metadata.version "
                f"is {want}. Make them match.")
    for name in sorted(set(skills) - set(listed)):
        err(f"{path}: skill `{name}` is not listed. Add "
            f'{{"name": "{name}", "source": "./skills/{name}", "version": "{versions.get(name, "0.0.0")}"}} '
            f"to `plugins`, or run `python3 .github/scripts/sync_plugins.py`.")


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


def check_codex_plugin(data, err):
    path = CODEX_PLUGIN
    if isinstance(data, dict):
        if data.get("name") != BUNDLE:
            err(f"{path}: `name` must be `{BUNDLE}` to match the marketplace entries.")
        declared = data.get("skills", [])
        declared = [declared] if isinstance(declared, str) else declared
        if not isinstance(declared, list):
            err(f"{path}: `skills` must be a path or a list of paths.")
        else:
            got = [rel(str(s)) for s in declared]
            if got != ["skills"]:
                err(f"{path}: `skills` is {declared!r}; set it to \"./skills/\", where every skill lives.")
    if not SKILLS_DIR.is_dir():
        err("skills/: missing. Every skill lives at skills/<name>/.")
    # Codex prefers a root Agent Plugins manifest over .codex-plugin/plugin.json. Keep one
    # manifest per harness so the Codex settings (name, version, interface) stay in charge.
    if Path("plugin.json").exists():
        err("plugin.json: a root Agent Plugins manifest makes Codex ignore .codex-plugin/plugin.json "
            "(tested, codex-cli 0.175.0). Remove the root plugin.json.")


def check_gemini(data, err):
    if isinstance(data, dict):
        for key in ("name", "version"):
            if not data.get(key):
                err(f"{GEMINI_EXT}: missing required field `{key}`.")


def check_no_symlinks(err):
    """skills/ holds real folders only: symlinks break on Windows checkouts without symlink support."""
    if SKILLS_DIR.is_symlink():
        err("skills/: is a symlink. Make it a real folder of skills/<name>/ folders.")
        return
    if not SKILLS_DIR.is_dir():
        return
    for p in sorted(SKILLS_DIR.rglob("*")):
        if p.is_symlink():
            err(f"{p.as_posix()}: symlink. Skills and their files must be real files and folders, "
                f"because symlinks break on Windows checkouts without symlink support.")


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
    """skills: {name: Path(skills/<name>)}; versions: {name: metadata.version}."""
    check_per_skill(CLAUDE_MKT, load(CLAUDE_MKT, err), skills, versions, err)
    check_per_skill(CURSOR_MKT, load(CURSOR_MKT, err), skills, versions, err)
    check_codex_plugin(load(CODEX_PLUGIN, err), err)
    check_bundle_marketplace(CODEX_MKT, load(CODEX_MKT, err),
                             lambda s: s.get("path", "") if isinstance(s, dict) else (s or ""), err)
    check_bundle_marketplace(COPILOT_MKT, load(COPILOT_MKT, err),
                             lambda s: s if isinstance(s, str) else (s or {}).get("path", ""), err)
    check_gemini(load(GEMINI_EXT, err), err)
    check_no_symlinks(err)
    check_claude_cli(err)
