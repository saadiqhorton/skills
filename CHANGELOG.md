# Changelog

All notable changes to this repo are documented here. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and each skill is versioned independently with [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- **`improve` v1.0.0** — imported from [danielwh2/improve](https://github.com/danielwh2/improve) into the `software-development` category
  - Finds and verifies a worthwhile improvement with six focused playbooks: bugs, simplification, speed, cost, tests, and agent instructions
  - Includes the upstream Codex metadata, playbooks, diagrams, and sample-project evaluation script
  - Adds repo install instructions and registers the skill in the category and plugin manifests
- **`repo-organizer` v1.0.0** — new skill in the `software-development` category
  - Organizes a repo's folders, file placement, naming and code structure; surveys first, proposes a plan, and waits for approval before moving anything
  - Three jobs: reorganize, restructure code, keep it organized (conventions and "where does this file go?")
  - Per-stack references for JavaScript/TypeScript, Python, monorepos, and infrastructure or homelab repos, each listing what breaks on a move
  - Bundles `scripts/repo_map.py` (read-only, stdlib Python): `survey` reports clutter, import cycles, unresolved imports, co-changing files and location-sensitive files; `refs` lists references a move would break or did break; `scripts/tests/run.py` tests it in CI
  - Passes `skills-ref validate`
- **`upskill` v1.0.0** — new skill in the `agentic-dev` category, adapted from Jakub Krehel's [`jakubkrehel/skills`](https://github.com/jakubkrehel/skills/tree/main/skills/upskill) under its MIT license
  - Reviews project records and past agent sessions, counts recurring patterns and their cost, and proposes ranked tooling at the lightest effective mechanism
  - Includes session-source guidance, a reader brief, Codex display metadata, and explicit privacy rules for sensitive session history
- **`concise-pr-description` v1.4.0**: web viewport presets and custom request headers in `capture.sh`
  - `--mobile` (375x812) and `--tablet` (768x1024) for `web`; when combined with `--viewport` or each other, the last one on the command line wins; `--scale` is unchanged (default 2); works through `before-after` and `auto`
  - `--header 'Name: value'` (repeatable) sends extra HTTP request headers through Playwright, for protected preview deployments; the value is passed through the environment and never printed
  - `--header` given to `before-after` reaches both the before and the after capture
  - `references/screenshots.md`: troubleshooting tip for protected preview deployments that return 401 or 403, using Vercel's Protection Bypass for Automation
- **`agent-verification` OpenCode and Pi adapters** (`scripts/adapters/opencode-plugin.js`, `scripts/adapters/pi-extension.ts`)
  - OpenCode: one plugin file for V1 (1.18.29+) and V2, using the documented object export with `server()` and `setup()`. Blocks `edit`, `write`, `apply_patch`/`patch` on protected paths before the tool runs, and sends a failing gate back once when the session finishes
  - Pi: an extension that blocks `edit` and `write` on protected paths in `tool_call`, and continues once with the failure at `agent_before_settle` when the gate fails
  - `scripts/tests/adapters-plugin.mjs` adds sample-input tests for both, run by `scripts/tests/run.sh`
- **Plugin manifests** for installing the skills through each harness's own plugin system
  - Claude Code and Cursor: `.claude-plugin/marketplace.json` and `.cursor-plugin/marketplace.json`, one plugin per skill, versions matching each `metadata.version`
  - Codex: `.codex-plugin/plugin.json` (one `saadiq-skills` plugin whose `skills` is `./skills/`) and the repo marketplace `.agents/plugins/marketplace.json`
  - GitHub Copilot: `.github/plugin/marketplace.json`; Gemini CLI: `gemini-extension.json`; both read skills from `skills/<name>/`
  - OpenCode has no skill plugin format; its `skills` setting takes `skills/` directly
  - CI (`check_plugins.py`) checks the manifests parse, list every skill, point at paths that exist, and keep versions in sync; `sync_plugins.py` registers a new skill in one command
  - README gets an "Install as a plugin" section per harness; `.github/PLUGIN-MANIFESTS.md` records the layout, sources, and what was tested live
- **`agent-verification` v1.0.0** — new skill in the `agentic-dev` category
  - Gives a coding agent automated checks it can run itself so it catches its own mistakes before asking for a review
  - Five rules a usable check must meet (one step, clear pass/fail, useful failure message, deterministic, fast)
  - Workflow: audit existing checks, make one pass command, end-to-end tests as an agent-proof contract, exact-expectation unit and integration rules, property-based tests, TLA+ specs checked with TLC, only where timing matters, protecting tests from the agent with hooks and CI
  - Bundles harness-neutral scripts (`protect-tests.sh`, `run-gate.sh`, per-harness adapters, a git pre-commit hook), `references/hooks.md` (per-harness wiring and the git/CI/review fallback), and `references/examples.md` (gate script, Playwright skeleton, fast-check property); passes `skills-ref validate`
  - Script fixes after review: the guard also protects `.agent-gate`, the copied scripts, harness hook configs, and `CODEOWNERS` (extra patterns in `.agent-protect`); absolute and `../` paths are matched relative to the repo root; staged renames are caught; the stop gate finds the repo root from a subfolder; no built-in `npm run check` default, and a missing `.agent-gate` blocks once with a setup message; `spec/` and `*_spec.rb` patterns; adapters fail closed on unreadable input; `copilot-protect.sh` uses `json-field.sh` and reads apply_patch input. Adds `scripts/tests/run.sh`, run in CI, and a per-harness status table in `references/hooks.md`; round 4: a blank or comment-only `.agent-gate` counts as missing, symlinks are resolved and matching ignores case, the guard auto-protects `package.json`/`Makefile` and similar when the gate runs `npm`/`make`, and CI always runs the protected-path check; round 5: file names that look like mode flags (`--help`, `--staged`, ...) are checked as paths, with a `--stdin0` mode for CI; symlinks, dangling symlinks, `..` after a symlink, and a symlinked repo root are resolved physically; chained gates split portably; CRLF `.agent-protect`/`.agent-gate` work; `python -m pytest` and `uv run pytest` protect the pytest config; regex characters in gate script names are escaped; Copilot read-only tools can read tests
- **`repo-docs` v1.0.0** — new skill in the `software-development` category
  - Audits, fixes and maintains a public GitHub repo's docs: README, `docs/`, CHANGELOG, release notes, and community files picked by project type
  - Four modes: full audit, after a code change, release, single task
  - Edits files directly, makes Conventional Commits locally without pushing, and ends with a detailed report
  - Secrets found are removed from current files and flagged for rotation; never adds a LICENSE or invents contacts on its own
  - Bundles stdlib Python scripts: `check_links.py` (links, images, anchors) and `scan_secrets.py` (masked secrets, internal leaks)
  - Optional per-repo `.repo-docs.yml` config; passes `skills-ref validate`
- **`make-it-better` v1.0.0** — new skill in the `software-development` category
  - Makes ONE high-impact improvement to frontend UI or backend code quality per run, without bloat
  - Picks the layer automatically (frontend/UI, backend/logic, full-stack) or uses the layer/target the user named
  - Verifies with the existing tests or typechecks and summarizes the upgrade in 3 bullet points
  - Explicit invocation only; passes `skills-ref validate`
- **`concise-pr-description` v1.1.0** — new skill in the `software-development` category
  - Writes short PR descriptions in a before/after shape instead of walls of text
  - Scripts to capture Before/After screenshots (terminal, TUI, web, desktop windows, mobile), draw red boxes, and print the `gh --attach` command
  - Passes `skills-ref validate`; works with Claude Code, Codex, Cursor, OpenCode, and Gemini CLI
- **`clone-multi-million-dollar-app` v1.0.0** — new skill in the `agentic-dev` category
  - Rebuilds a $1M+ paid SaaS into a free, self-hostable, open-source (MIT) app with an AI coding agent
  - Agent-agnostic: works with Codex, Claude Code, Cursor, OpenCode, Gemini
  - Encodes the Nate Herk "clone Calendly → SnagTime" playbook, grounded in the full video (four-phase `/goal` seed prompt, ~50-agent testing swarm, research-first, own-the-software-layer, honest economics)
- **`production-python-code` v1.0.0** — new skill in the `software-development` category
  - Writes, reviews, and refactors production-grade Python across eight design principles
  - Runnable bad → good examples for every principle
  - Verified against authoritative sources (Real Python, OWASP, Python docs) on 2026-02-03

### Changed
- **`concise-pr-description` v1.3.0**: fixes four script gaps found while using the skill on a real repo
  - `capture.sh`: Playwright lookup now covers workspace packages (`pnpm-workspace.yaml`, `package.json` `workspaces`, or a bounded two-level search) and pnpm's `node_modules/.pnpm`; `web` and `doctor` share it
  - `capture.sh doctor`: reports where Playwright's Chromium is, launches it headless with a timeout, and on failure lists missing system libraries and suggests `npx playwright install-deps chromium` or `npx playwright install --with-deps chromium`
  - `collect-pr-context.sh`: fetches the base first (best effort, with a timeout) and warns if the fetch fails or the local base was stale; compares against the fresh remote base; marks commits not on the branch's upstream `[unpushed]` and commits that also exist on another local branch or start from an older base `[unrelated?]`
  - `check-pr-body.sh`: a required attribution footer at the end ("Generated with …", `Co-authored-by:`, or a line matching `CHECK_PR_BODY_FOOTER_ALLOWLIST` or `.github/pr-body-footer-allowlist`) no longer counts for the emoji check or word counts; emoji elsewhere is still a FAIL
  - New `scripts/tests/run.sh` regression tests for these fixes
  - `capture.sh doctor`: finds the headless shell that headless launch uses, so `--only-shell` installs are checked instead of reported missing; the timeout fallback used when `timeout` is missing (default macOS) no longer waits for the full limit after a successful launch
  - Review fixes: `[unrelated?]` no longer tags a PR's own commits (backup branches, after merging the base, detached HEAD); the footer exemption covers at most 3 trailing lines; the allowlist file accepts CRLF; with `PLAYWRIGHT_BROWSERS_PATH=0` doctor reports the `.local-browsers` path it launches; CI installs Playwright and Chromium so the Playwright tests run
- **`agent-verification` v1.1.0** — OpenCode and Pi now have their own adapters instead of the fallback only
  - `references/hooks.md`: OpenCode (V1 and V2) and Pi sections with doc links, wiring, and live-test status; status table rows for both
  - The guard also protects `.pi/extensions/` and `.pi/settings.json`
  - `SKILL.md` compatibility line lists OpenCode V1 and V2 and Pi
- **Pi listed alongside the other harnesses**
  - README: Pi install (`pi install git:github.com/saadiqhorton/skills`); `.github/PLUGIN-MANIFESTS.md`: Pi row
  - `workflow-selector` v0.3.1: Pi row in `references/harnesses.md`
  - `concise-pr-description` v1.2.3 and `make-it-better` v1.0.2: Pi rows in the install and invocation tables
  - `clone-multi-million-dollar-app` v1.0.3: Pi added to the list of supported agents
- **Repo layout**: every skill moved from its category folder (the agentic-dev or software-development category) to a real folder at `skills/<name>/`, the layout most skill collections use
  - The `skills/<name>` symlinks are gone, so a Windows checkout without symlink support no longer breaks Gemini CLI or Copilot installs
  - Categories stay as groupings: README section headings and `CATEGORIES.md` rows, not folders
  - **Breaking:** old tree/blob URLs under the old agentic-dev and software-development category folders stop working (GitHub returns 404); use `skills/<name>`. `npx skills add saadiqhorton/skills@<name>` is unaffected.
  - Claude and Cursor marketplace entries point at `./skills/<name>`; Codex's `skills` is `./skills/`
  - `npx skills add saadiqhorton/skills@<skill>` works the same, since the CLI finds skills by name
  - CI checks the flat layout, and `PLUGIN-MANIFESTS.md` moved to `.github/PLUGIN-MANIFESTS.md`

- **`agent-verification` v1.0.1** — hook docs marked as per-harness sections
  - The Claude Code, Codex, Cursor, Gemini CLI, and GitHub Copilot sections and the status table in `references/hooks.md` sit in `harness:start`/`harness:end` sections; each hook section also points to the universal git pre-commit, CI, and review fallback
  - The repo-root note in `hooks.md` names `GEMINI_PROJECT_DIR` next to `CLAUDE_PROJECT_DIR`
  - Script lines that must name `CLAUDE_PROJECT_DIR`, `.claude/settings`, or the Claude Code adapter are listed with reasons in `.github/harness-allowlist.txt`; script behavior is unchanged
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
- **`concise-pr-description` v1.3.1** — `capture.sh doctor` finds the headless shell when `PLAYWRIGHT_BROWSERS_PATH` contains a space and only the headless shell is installed (`headless_shell_path` split the path on the space); adds a regression test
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
