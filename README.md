# skills

A categorized collection of agentic dev, DevOps, and personal productivity skills I've built or adapted for personal use. Each skill is self-contained and ships in its own folder under [`skills/`](./skills), with installation instructions. Categories group the skills in the tables below and in [`CATEGORIES.md`](./CATEGORIES.md); they are not folders.

## Skills

### agentic-dev

| Skill | Version | Source | Purpose |
|---|---|---|---|
| [`workflow-selector/`](./skills/workflow-selector) | v0.3.1 | Thariq (Anthropic), Jun 2 2026 — *"A harness for every task: dynamic workflows in Claude Code"* | Classifies a freeform task into the right **multi-agent workflow** pattern (7 base + 3 compositions) and returns a prompt any agent can run with the right `/goal` and `/loop` modifiers. Includes 10 ready-to-use ESM templates. |
| [`upskill/`](./skills/upskill) | v1.0.0 | Jakub Krehel — [jakubkrehel/skills](https://github.com/jakubkrehel/skills/tree/main/skills/upskill) | Studies a project and its past agent sessions, ranks evidence-backed proposals for skills, hooks, scripts and automations, then builds the ones the user picks. Explicit invocation only. |
| [`clone-multi-million-dollar-app/`](./skills/clone-multi-million-dollar-app) | v1.0.3 | Self-authored; grounded in Nate Herk's video *"I Cloned Calendly and Now It's Free Forever"* (2026-08-28) | Rebuilds a $1M+ paid SaaS into a free, self-hostable, open-source (MIT) app with an AI coding agent. Agent-agnostic. Encodes the four-phase `/goal` seed prompt, the ~50-agent testing swarm loop, research-first scoping, the own-the-software-layer rule (UX/rebrand/performance), and the honest ~$15k-for-$200/mo economics. |
| [`agent-verification/`](./skills/agent-verification) | v1.1.0 | Self-authored | Gives a coding agent checks it can run itself so it fixes its own mistakes: the five rules a check must meet, an audit of existing checks and one command that runs them all, end-to-end tests as a contract the agent cannot rewrite, unit/integration rules that stop the agent agreeing with itself (exact expectations, test-first, reproduction before fix), property-based tests, and TLA+ specs only where timing matters. |

### software-development

| Skill | Version | Source | Purpose |
|---|---|---|---|
| [`production-python-code/`](./skills/production-python-code) | v1.0.1 | Self-authored; verified against authoritative sources (Real Python, OWASP, Python docs) on 2026-02-03 | Writes, reviews, and refactors production-grade Python across eight design principles (cohesion/SRP, encapsulation, loose coupling, extensibility, portability, defensibility, testability, simplicity) with runnable bad→good examples for each. |
| [`concise-pr-description/`](./skills/concise-pr-description) | v1.4.0 | Self-authored; modeled on ThePrimeagen's automated Omarchy PRs (Nov 2026) and his video *"No AI Slop Manifesto"* | Writes short pull request descriptions in a before/after shape (plain title, two-line opening, Before/After screenshots or fenced output, numbered repro steps) instead of walls of text. Bundles scripts that capture visual screenshots, mark them with red boxes, attach them with `gh --attach`, and lint the PR body. |
| [`make-it-better/`](./skills/make-it-better) | v1.0.2 | Self-authored | Makes ONE high-impact improvement to frontend UI or backend code quality in a focused pass without bloat: picks the layer (frontend/UI, backend/logic, full-stack), keeps the change small, verifies with the existing tests or typechecks, and summarizes the upgrade in 3 bullet points. Explicit invocation only. |
| [`repo-docs/`](./skills/repo-docs) | v1.0.0 | Self-authored; follows Keep a Changelog, SemVer, Conventional Commits, and the Contributor Covenant | Audits, fixes and maintains a public GitHub repo's docs: README, `docs/`, CHANGELOG and release notes, and community files picked by project type. Four modes (full audit, after a code change, release, single task). Edits directly, commits locally without pushing, and reports. Bundles stdlib Python scripts that check links/anchors and scan for secrets and internal leaks. Agent-agnostic. |
| [`repo-organizer/`](./skills/repo-organizer) | v1.0.0 | Self-authored; draws on caldoai's `untangle-codebase` skill, bulletproof-react, and official Next.js, Python packaging, Turborepo, Ansible, Terraform and Docker docs | Organizes a repo's folders, file placement and code structure: surveys it, proposes a structure, waits for approval, then moves files on a branch and fixes references. Covers JavaScript/TypeScript, Python, monorepos, and infrastructure or homelab repos. Bundles a read-only stdlib Python script that finds import cycles, files that change together, and references a move would break. |
| [`improve/`](./skills/improve) | v1.0.0 | [danielwh2/improve](https://github.com/danielwh2/improve) | Finds an evidence-backed improvement in an existing repo across bugs, simplification, speed, cost, tests, or agent instructions, then verifies the change. |

## Install

**Moved:** every skill now lives at `skills/<name>/`. If an OpenCode `skills` config path or a `gemini skills install --path <category>` command named the old agentic-dev or software-development category folder, point it at `skills/` instead.

Uses the open [skills](https://github.com/vercel-labs/skills) CLI — no repo clone required:

```bash
# Project-local (default) — installs under ./<agent>/skills/ in the current repo
npx skills add saadiqhorton/skills@workflow-selector
npx skills add saadiqhorton/skills@upskill
npx skills add saadiqhorton/skills@production-python-code
npx skills add saadiqhorton/skills@clone-multi-million-dollar-app
npx skills add saadiqhorton/skills@agent-verification
npx skills add saadiqhorton/skills@concise-pr-description
npx skills add saadiqhorton/skills@make-it-better
npx skills add saadiqhorton/skills@repo-docs
npx skills add saadiqhorton/skills@repo-organizer
npx skills add saadiqhorton/skills@improve

# Global — available across all projects (omit for project-local)
npx skills add saadiqhorton/skills@workflow-selector -g

# Target a specific agent
npx skills add saadiqhorton/skills@workflow-selector -a cursor

# List skills in this repo
npx skills add saadiqhorton/skills -l

# Install everything
npx skills add saadiqhorton/skills --all
```

Requires Node.js (for `npx`). See the [skills CLI docs](https://github.com/vercel-labs/skills) for more options (`--copy`, `--yes`, multi-agent install, etc.).

### Install as a plugin

The repo also ships plugin and marketplace manifests, so each harness can install the skills with its own plugin system. Details and sources: [`.github/PLUGIN-MANIFESTS.md`](./.github/PLUGIN-MANIFESTS.md).

**Any agent (skills CLI)**

```bash
npx skills add saadiqhorton/skills --all
```

<!-- harness:start -->
**Claude Code** — one plugin per skill

```text
/plugin marketplace add saadiqhorton/skills
/plugin install repo-docs@saadiqhorton-skills
```

**Cursor** — one plugin per skill. The manifest follows Cursor's documented marketplace format; it has not been installed in Cursor yet.

In Customize, choose From GitHub Repository and enter `saadiqhorton/skills`, then install the skills you want. On Teams and Enterprise plans, an admin can import the repo as a team marketplace instead.

**Codex** — all skills as one plugin, `saadiq-skills`

```bash
codex plugin marketplace add saadiqhorton/skills
codex plugin add saadiq-skills@saadiqhorton-skills
```

Or add the marketplace, then install from `/plugins` in Codex.

**Gemini CLI** — all skills as one extension

```bash
gemini extensions install https://github.com/saadiqhorton/skills
```

To install without the extension: `gemini skills install https://github.com/saadiqhorton/skills --path skills`.

**OpenCode** (V1 and V2) — no plugin format for skills; point the `skills` setting at the `skills/` folder in a clone of this repo ([OpenCode skills](https://opencode.ai/docs/skills/))

```json
{
  "skills": ["/path/to/clone/skills"]
}
```

**Pi** — all skills as one Pi package, installed from git ([Pi packages](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/packages.md))

```bash
pi install git:github.com/saadiqhorton/skills
```

Pi finds the `skills/` folder in the cloned repo without a manifest. To load a local clone instead, run `pi install /path/to/clone`, or copy skill folders into `~/.pi/agent/skills/` or `.pi/skills/` ([Pi skills](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md)).

**GitHub Copilot** — all skills as one plugin, `saadiq-skills`

```bash
copilot plugin marketplace add saadiqhorton/skills
copilot plugin install saadiq-skills@saadiqhorton-skills
```
<!-- harness:end -->

Any harness can also use the skills CLI above, which works the same everywhere.

## Versioning

Each skill is versioned independently using [semver](https://semver.org/):
- **MAJOR** — breaking changes to the skill's API or contract
- **MINOR** — new patterns, templates, references, or backward-compatible improvements
- **PATCH** — docs fixes, validator improvements, typo corrections

See [`CHANGELOG.md`](./CHANGELOG.md) for the version history of every skill.

## License

MIT. Use freely. Attribution appreciated but not required.
