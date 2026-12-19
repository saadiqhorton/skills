# Plugin manifests

Every skill in this repo can be installed through each harness's own plugin or extension system, as well as with `npx skills add`. The skills live in category folders (`agentic-dev/`, `software-development/`), and each harness finds skills in a different place, so the repo root carries one small manifest per harness. Nothing is copied: the manifests point at the skill folders, and `skills/` holds one symlink per skill.

| File | Harness | What it does |
|---|---|---|
| `.claude-plugin/marketplace.json` | Claude Code | Marketplace `saadiqhorton-skills` with one plugin per skill. Each entry's `source` is the skill folder, which has `SKILL.md` at its root, and its `version` matches the skill's `metadata.version`. |
| `.cursor-plugin/marketplace.json` | Cursor | Same shape as the Claude Code marketplace: one plugin per skill, version in sync. Cursor's plugin reference says a plugin with `SKILL.md` at its root, no `skills/` folder and no manifest `skills` field is treated as a single-skill plugin. |
| `.codex-plugin/plugin.json` | Codex | One plugin, `saadiq-skills`, for the whole repo. `skills` lists the category folders (`./agentic-dev/`, `./software-development/`). |
| `.agents/plugins/marketplace.json` | Codex | Repo marketplace that offers `saadiq-skills` from the repo root (`./`). |
| `.github/plugin/marketplace.json` | GitHub Copilot | Marketplace that offers `saadiq-skills` from the repo root. Copilot loads the skills through the `skills/` symlinks. |
| `gemini-extension.json` | Gemini CLI | Extension `saadiq-skills`. Gemini CLI loads extension skills only from `skills/<name>/SKILL.md`. |
| `skills/<name>` | Gemini CLI, GitHub Copilot | Symlink to `../<category>/<name>`. |

There is deliberately no root `plugin.json` (the portable Agent Plugins manifest). With one present, Codex 0.175.0 ignored `.codex-plugin/plugin.json` and loaded only `skills/`, and Codex drops symlinks when it installs a local plugin ([openai/codex#18863](https://github.com/openai/codex/issues/18863)), so no skills loaded. CI fails if a root `plugin.json` appears.

OpenCode has no plugin format for skills. Its plugins are JavaScript/TypeScript modules. Skills are added with the `skills` array in `opencode.json`, which accepts the category folders directly, so no manifest is needed.

## Adding a skill

Run this after adding a skill folder:

```bash
python3 .github/scripts/sync_plugins.py
```

It adds the skill to both per-skill marketplaces (with its version), adds its `skills/` symlink, and adds a new category folder to `.codex-plugin/plugin.json` if needed. `python3 .github/scripts/check_repo.py` fails when any manifest is out of sync and prints the line to add.

`agent-verification` was registered this way after PR #9 merged. By hand it is three lines: one entry in `.claude-plugin/marketplace.json`, one in `.cursor-plugin/marketplace.json`, and `ln -s ../agentic-dev/agent-verification skills/agent-verification`. Codex needs nothing because `./agentic-dev/` is already listed.

## Checks

`.github/scripts/check_plugins.py`, run by `check_repo.py` in CI, checks that:

- every manifest parses as JSON;
- every skill on disk is listed in each per-skill marketplace, sits in a category listed by `.codex-plugin/plugin.json`, and has a `skills/` symlink;
- every listed path exists, and no entry or symlink points at a missing skill;
- per-skill entry versions match `metadata.version` in `SKILL.md`;
- `claude plugin validate .` passes, when the `claude` CLI is installed.

## Validation, Dec 19 2026

Re-checked after `agent-verification` (PR #9) merged: Claude Code, Codex, Copilot CLI, Gemini CLI, and OpenCode each loaded all 7 skills. Cursor is still docs only.

| Harness | How it was checked | Result |
|---|---|---|
| Claude Code 2.1.346 | Live: `claude plugin validate .`, then marketplace add and install of each skill | Pass. Each of the 6 plugins installed and showed `Skills (1)` with the right skill. |
| Codex 0.175.0 | Live: `codex plugin marketplace add`, `codex plugin add`, then `codex debug prompt-input` | Pass. All 6 skills listed as `saadiq-skills:<name>`, even though the cached `skills/` symlinks were dropped. |
| GitHub Copilot CLI 1.0.129 | Live: `copilot plugin marketplace add`, `copilot plugin install saadiq-skills@saadiqhorton-skills`, `copilot skill list` | Pass. "Installed 6 skills", each listed once. |
| Gemini CLI 0.74.1 | Live: `gemini extensions install`, `gemini extensions list` | Pass. All 6 skills listed under the extension, symlinks kept. |
| OpenCode 1.19.6 | Live: `skills` array pointing at the category folders, `opencode debug skill` | Pass. All 6 skills found. |
| Cursor | Docs only. No Cursor CLI on the test machine. | Manifest follows the documented `.cursor-plugin/marketplace.json` format; not installed in Cursor. |

Windows: `skills/` uses git symlinks. A Windows checkout without symlink support (`core.symlinks=false`, the default without Developer Mode) writes each link as a small text file, so Gemini CLI and Copilot would not find the skills there. Claude Code, Codex, Cursor, OpenCode and `npx skills add` read the category folders and are not affected. This was not tested on Windows.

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
