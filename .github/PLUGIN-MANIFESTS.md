# Plugin manifests

Every skill in this repo can be installed through each harness's own plugin or extension system, as well as with `npx skills add`. Every skill is a real folder at `skills/<name>/`, which is where most skill collections and the portable Agent Plugins format put skills, so each harness finds them there. The repo root carries one small manifest per harness. Nothing is copied, nothing is linked, and the repo has no symlinks.

| File | Harness | What it does |
|---|---|---|
| `skills/<name>/` | All | The skill itself, with `SKILL.md` at its root. Gemini CLI and GitHub Copilot load skills from `skills/<name>/`. |
| `.claude-plugin/marketplace.json` | Claude Code | Marketplace `saadiqhorton-skills` with one plugin per skill. Each entry's `source` is `./skills/<name>`, and its `version` matches the skill's `metadata.version`. |
| `.cursor-plugin/marketplace.json` | Cursor | Same shape as the Claude Code marketplace: one plugin per skill, version in sync. Cursor's plugin reference says a plugin with `SKILL.md` at its root, no `skills/` folder and no manifest `skills` field is treated as a single-skill plugin. |
| `.codex-plugin/plugin.json` | Codex | One plugin, `saadiq-skills`, for the whole repo. `skills` is `./skills/`. |
| `.agents/plugins/marketplace.json` | Codex | Repo marketplace that offers `saadiq-skills` from the repo root (`./`). |
| `.github/plugin/marketplace.json` | GitHub Copilot | Marketplace that offers `saadiq-skills` from the repo root. Copilot loads the skills from `skills/`. |
| `gemini-extension.json` | Gemini CLI | Extension `saadiq-skills`. Gemini CLI loads extension skills only from `skills/<name>/SKILL.md`. |
| `skills/<name>/` (no manifest file) | Pi | `pi install git:github.com/saadiqhorton/skills` clones the repo as a Pi package. Without a `package.json` `pi` manifest, Pi loads skills from the conventional `skills/` folder ([Pi packages](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/packages.md)). |

Categories (`agentic-dev`, `software-development`) are groupings in the README and `CATEGORIES.md`, not folders.

There is deliberately no root `plugin.json` (the portable Agent Plugins manifest). With one present, Codex 0.175.0 ignored `.codex-plugin/plugin.json` and loaded only `skills/` (tested while `skills/` held symlinks, which Codex drops when it installs a local plugin, [openai/codex#18863](https://github.com/openai/codex/issues/18863)). CI fails if a root `plugin.json` appears.

OpenCode (V1 and V2) has no plugin format for skills. Its plugins are JavaScript/TypeScript modules. Skills are added with the `skills` array in `opencode.json`, which accepts `skills/` directly, so no manifest is needed.

## Adding a skill

Create the folder at `skills/<name>/`, then run:

```bash
python3 .github/scripts/sync_plugins.py
```

It adds the skill to both per-skill marketplaces, with source `./skills/<name>` and its version, and keeps Codex's `skills` set to `./skills/`. `python3 .github/scripts/check_repo.py` fails when any manifest is out of sync and prints the line to add.

By hand it is two lines: one entry in `.claude-plugin/marketplace.json` and one in `.cursor-plugin/marketplace.json`. Codex, Copilot and Gemini CLI need nothing, because they read `skills/`.

## Checks

`.github/scripts/check_plugins.py`, run by `check_repo.py` in CI, checks that:

- every manifest parses as JSON;
- every skill on disk is listed in each per-skill marketplace, with `source` set to `./skills/<name>`;
- `.codex-plugin/plugin.json` sets `skills` to `./skills/`;
- every listed path exists, and no entry points at a missing skill;
- per-skill entry versions match `metadata.version` in `SKILL.md`;
- `skills/` and everything in it are real files and folders, not symlinks;
- there is no root `plugin.json`;
- `claude plugin validate .` passes, when the `claude` CLI is installed.

`check_repo.py` also checks that every skill is at `skills/<name>/SKILL.md`, that no other top-level folder holds skills, and that each skill sits under the same category heading in the README as in `CATEGORIES.md`.

## Validation

The dated results below are kept as recorded, each under the layout it was tested on.

### Flat layout, Dec 19 2026

Checked on the `flat-skills-layout` branch: Claude Code, Codex, Copilot CLI, Gemini CLI, and OpenCode each loaded all 7 skills. Cursor is still docs only.

| Harness | How it was checked | Result |
|---|---|---|
| Claude Code 2.1.346 | Live: `claude plugin validate .`, then marketplace add and install of each skill | Pass. All 7 plugins installed, each showing `Skills (1)` with the right skill. |
| Codex 0.175.0 | Live: `codex plugin marketplace add`, `codex plugin add`, then `codex debug prompt-input` | Pass. All 7 skills listed as `saadiq-skills:<name>`. |
| GitHub Copilot CLI 1.0.129 | Live: `copilot plugin marketplace add`, `copilot plugin install saadiq-skills@saadiqhorton-skills`, `copilot skill list` | Pass. "Installed 7 skills". |
| Gemini CLI 0.74.1 | Live: `gemini extensions install`, `gemini extensions list`; also `gemini skills install <clone> --path skills` | Pass. All 7 skills listed under the extension, and all 7 installed with `--path skills`. |
| OpenCode 1.19.6 | Live: `skills` array pointing at `skills/` in a clone, `opencode debug skill` | Pass. All 7 skills found. |
| skills CLI (`npx skills`) | `npx skills add <branch> -l`, locally and from the remote branch; `--skill concise-pr-description` | Pass. "Found 7 skills" both ways; the skill installed to `.claude/skills/concise-pr-description/`. |
| Cursor | Docs only. No Cursor CLI on the test machine. | Manifest follows the documented `.cursor-plugin/marketplace.json` format; not installed in Cursor. |

### Category layout with `skills/` symlinks, Dec 19 2026

Re-checked after `agent-verification` (PR #9) merged: Claude Code, Codex, Copilot CLI, Gemini CLI, and OpenCode each loaded all 7 skills. Cursor is still docs only.

| Harness | How it was checked | Result |
|---|---|---|
| Claude Code 2.1.346 | Live: `claude plugin validate .`, then marketplace add and install of each skill | Pass. Each of the 6 plugins installed and showed `Skills (1)` with the right skill. |
| Codex 0.175.0 | Live: `codex plugin marketplace add`, `codex plugin add`, then `codex debug prompt-input` | Pass. All 6 skills listed as `saadiq-skills:<name>`, even though the cached `skills/` symlinks were dropped. |
| GitHub Copilot CLI 1.0.129 | Live: `copilot plugin marketplace add`, `copilot plugin install saadiq-skills@saadiqhorton-skills`, `copilot skill list` | Pass. "Installed 6 skills", each listed once. |
| Gemini CLI 0.74.1 | Live: `gemini extensions install`, `gemini extensions list` | Pass. All 6 skills listed under the extension, symlinks kept. |
| OpenCode 1.19.6 | Live: `skills` array pointing at the category folders, `opencode debug skill` | Pass. All 6 skills found. |
| Cursor | Docs only. No Cursor CLI on the test machine. | Manifest follows the documented `.cursor-plugin/marketplace.json` format; not installed in Cursor. |

Windows, category layout: `skills/` used git symlinks. A Windows checkout without symlink support (`core.symlinks=false`, the default without Developer Mode) writes each link as a small text file, so Gemini CLI and Copilot would not find the skills there. The flat layout has no symlinks, so this no longer applies.

## Sources

- Claude Code plugins reference: https://code.claude.com/docs/en/plugins-reference
- Claude Code marketplaces: https://code.claude.com/docs/en/plugin-marketplaces
- Cursor plugins: https://cursor.com/docs/plugins
- Cursor plugins reference (marketplace format): https://cursor.com/docs/reference/plugins
- Codex plugins: https://developers.openai.com/codex/plugins
- Codex, package your plugin (manifests and repo marketplace): https://developers.openai.com/codex/plugins/build
- Codex skills: https://developers.openai.com/codex/skills
- Gemini CLI extensions: https://geminicli.com/docs/extensions/
- Gemini CLI extension reference (`gemini-extension.json`, `skills/`): https://geminicli.com/docs/extensions/reference/
- Gemini CLI agent skills: https://geminicli.com/docs/cli/skills/
- OpenCode skills: https://opencode.ai/docs/skills/
- OpenCode plugins: https://opencode.ai/docs/plugins/
- GitHub Copilot plugins: https://docs.github.com/en/copilot/concepts/agents/about-plugins
- GitHub Copilot CLI plugin reference: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference
- GitHub Copilot agent skills: https://docs.github.com/en/copilot/concepts/agents/about-agent-skills
- Agent Skills specification: https://agentskills.io/specification
