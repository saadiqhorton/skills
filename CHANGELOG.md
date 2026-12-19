# Changelog

All notable changes to this repo are documented here. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and each skill is versioned independently with [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- **Plugin manifests** for installing the skills through each harness's own plugin system
  - Claude Code and Cursor: `.claude-plugin/marketplace.json` and `.cursor-plugin/marketplace.json`, one plugin per skill, versions matching each `metadata.version`
  - Codex: `.codex-plugin/plugin.json` (one `saadiq-skills` plugin whose `skills` lists the category folders) and the repo marketplace `.agents/plugins/marketplace.json`
  - GitHub Copilot: `.github/plugin/marketplace.json`; Gemini CLI: `gemini-extension.json`; both read skills through `skills/<name>` symlinks to the category folders
  - OpenCode has no skill plugin format; its `skills` setting takes the category folders directly
  - CI (`check_plugins.py`) checks the manifests parse, list every skill, point at paths that exist, and keep versions in sync; `sync_plugins.py` registers a new skill in one command
  - README gets an "Install as a plugin" section per harness; `PLUGIN-MANIFESTS.md` records the layout, sources, and what was tested live
- **`repo-docs` v1.0.0** — new skill in `software-development/`
  - Audits, fixes and maintains a public GitHub repo's docs: README, `docs/`, CHANGELOG, release notes, and community files picked by project type
  - Four modes: full audit, after a code change, release, single task
  - Edits files directly, makes Conventional Commits locally without pushing, and ends with a detailed report
  - Secrets found are removed from current files and flagged for rotation; never adds a LICENSE or invents contacts on its own
  - Bundles stdlib Python scripts: `check_links.py` (links, images, anchors) and `scan_secrets.py` (masked secrets, internal leaks)
  - Optional per-repo `.repo-docs.yml` config; passes `skills-ref validate`
- **`make-it-better` v1.0.0** — new skill in `software-development/`
  - Makes ONE high-impact improvement to frontend UI or backend code quality per run, without bloat
  - Picks the layer automatically (frontend/UI, backend/logic, full-stack) or uses the layer/target the user named
  - Verifies with the existing tests or typechecks and summarizes the upgrade in 3 bullet points
  - Explicit invocation only; passes `skills-ref validate`
- **`concise-pr-description` v1.1.0** — new skill in `software-development/`
  - Writes short PR descriptions in a before/after shape instead of walls of text
  - Scripts to capture Before/After screenshots (terminal, TUI, web, desktop windows, mobile), draw red boxes, and print the `gh --attach` command
  - Passes `skills-ref validate`; works with Claude Code, Codex, Cursor, OpenCode, and Gemini CLI
- **`clone-multi-million-dollar-app` v1.0.0** — new skill in `agentic-dev/`
  - Rebuilds a $1M+ paid SaaS into a free, self-hostable, open-source (MIT) app with an AI coding agent
  - Agent-agnostic: works with Codex, Claude Code, Cursor, OpenCode, Gemini
  - Encodes the Nate Herk "clone Calendly → SnagTime" playbook, grounded in the full video (four-phase `/goal` seed prompt, ~50-agent testing swarm, research-first, own-the-software-layer, honest economics)
- **`production-python-code` v1.0.0** — new skill in `software-development/`
  - Writes, reviews, and refactors production-grade Python across eight design principles
  - Runnable bad → good examples for every principle
  - Verified against authoritative sources (Real Python, OWASP, Python docs) on 2026-02-03

### Changed
- **`workflow-selector` v0.3.0** — works with any coding agent, not only Claude Code
  - Output prompt is now plain wording (`Run as a multi-agent workflow: ...`, `Stop only when: ...`, `Repeat every ...`); the `ultracode:` form, `/workflows`, and saving with `s` are kept in a marked Claude Code section
  - New `references/harnesses.md`: how Claude Code, Codex, Cursor, Gemini CLI, OpenCode, and GitHub Copilot run several agents, with doc links, plus a step-by-step fallback for any agent
  - Validator path in the README is `<skill-dir>/scripts/validate.py` instead of `.claude/skills/...`; `CLAUDE.md` and `AskUserQuestion` references now name the portable equivalent
  - Adds `compatibility` frontmatter; templates unchanged apart from marked header comments (whole file for `session-rule-miner.js`)
- **`make-it-better` v1.0.1** — README invocation works in any harness: name the skill in your request, with per-harness forms in a marked table; notes that `disable-model-invocation` is also documented by Cursor and OpenCode, and that Codex uses `allow_implicit_invocation`
- **`concise-pr-description` v1.2.2** — README adds naming the skill as the harness-neutral way to call it, fills in GitHub Copilot skill locations, and marks its per-harness tables
- **`clone-multi-million-dollar-app` v1.0.2** — SKILL.md puts the Codex and Claude Code plan comparison on one line (no behavior change)
- **Repo checks (CI)** — `.github/scripts/check_repo.py` now flags Claude-only terms in skill files (`check_harness.py`) unless the line names another harness or a fallback, sits in a section marked `<!-- harness:start -->` / `<!-- harness:end -->` that gives another harness or a fallback, or is listed in `.github/harness-allowlist.txt`
- **`concise-pr-description` v1.2.0** — slim `SKILL.md`; screenshots required only for visual changes
  - Terminal output, log lines, exit codes, API responses, and test output may be fenced code blocks in Before/After
  - Capture, annotate, and attach detail moved into `references/screenshots.md`
  - Shorter skill `description`; ThePrimeagen credit is one line; dropped the 548-image / 101-PR stats notes
  - `check-pr-body.sh` no longer warns that a Before/After with fenced code is missing screenshots
- **Repo checks (CI)** — `.github/workflows/check.yml` runs `skills-ref validate` on every skill, shellcheck on every script, and `.github/scripts/check_repo.py`, which fails when a skill is missing from the README table or install list, CATEGORIES, or CHANGELOG, when the README version differs from `metadata.version`, when a PR adds no `[Unreleased]` entry, or when plan/archive files appear
  - README, CATEGORIES, and CHANGELOG drop the prose those checks now enforce or that made no difference in a 9-run ablation (layout tree, add-a-skill and add-a-category checklists and guidance, install-scope table, duplicate versioning policy, Planned list)
  - Frontmatter fixes found by the new checks: `clone-multi-million-dollar-app` now passes `skills-ref validate` (version/author moved under `metadata`, `platforms` folded into `compatibility`); `workflow-selector` and `production-python-code` gain `metadata.version`; `concise-pr-description` README gains its `npx skills add` line
- **Install method** — switched from custom `install.sh` to the open [`skills`](https://github.com/vercel-labs/skills) CLI
  - `npx skills add saadiqhorton/skills@<skill>` installs a single skill without cloning the repo
  - Documents install scope: project-local is the default (no flag); use `-g` / `--global` for user-level installs
  - Supports agent targeting (`-a`), listing (`-l`), and `--all`

### Removed
- **`install.sh`** — replaced by `npx skills`

### Fixed
- **`production-python-code` v1.0.1** — 35 links in `references/` pointed at `examples/...`; they now point one level up (`../examples/...`), where the examples live; adds `LICENSE` and `license: MIT`
- **`concise-pr-description` v1.2.1** — README lists `scripts/asset-key.sh` and no longer refers to a test report that isn't in the repo
- **`workflow-selector` v0.2.1** — adds `LICENSE` and `license: MIT` (README already said MIT)
- **`clone-multi-million-dollar-app` v1.0.1** — adds the `LICENSE` its frontmatter and README already declared
- **Repo `LICENSE`** — adds the MIT license the README states, so GitHub detects it

---

## Release Notes

### 2026-06-03 — Initial commit

- **`workflow-selector` v0.2.0** — first skill published
  - Classifier for 7 dynamic workflow patterns (classify-and-act, fan-out-synthesize, adversarial-verify, generate-filter, tournament, loop-until-done, model-route)
  - Modifier support: `/goal` and `/loop` (orthogonal to pattern selection)
  - 10 ready-to-customize ESM templates (7 base patterns + 3 composition recipes: `refactor-fleet`, `claim-verifier`, `session-rule-miner`)
  - 3 reference docs: `pattern-rubric.md`, `composition-cheatsheet.md`, `examples.md`
  - Built-in validator (`scripts/validate.py`) — 19 structural + syntax checks
  - Source: [Thariq, "A harness for every task: dynamic workflows in Claude Code"](https://x.com/trq212/status/2061907337154367865) (Jun 2 2026)
  - Provenance: adapted from the official [Claude Code workflows docs](https://code.claude.com/docs/en/workflows)
