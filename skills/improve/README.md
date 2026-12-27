# improve

An [Agent Skills](https://agentskills.io/specification) skill by [danielwh2](https://github.com/danielwh2/improve). It finds a worthwhile improvement in an existing repository, chooses an evidence-backed lens, and verifies the change. It includes six playbooks for bugs, simplification, speed, cost, tests, and agent instructions.

## Install

```bash
# Project-local (default)
npx skills add saadiqhorton/skills@improve

# Global
npx skills add saadiqhorton/skills@improve -g
```

## Use

Invoke it with a goal, target, optional lens, and optional mode:

```text
improve
improve ./src cost
improve tests audit
improve "checkout flow" speed quick
```

`audit` is read-only. `quick` tries one candidate. A normal pass takes a second look from another angle. See [SKILL.md](SKILL.md) for the workflow and [playbooks](playbooks/) for the individual lenses.

## Harnesses

<!-- harness:start -->
| Harness | Invoke |
|---|---|
| Claude Code | `/improve` |
| Cursor | `/improve` |
| Codex | `$improve` |
| OpenCode | `@improve` |
| Pi | `/skill:improve` |
| Gemini CLI, GitHub Copilot, and other agents | Name `improve` in your request |
<!-- harness:end -->

Install the repository plugin or extension for your harness using the commands in the [main README](../../README.md#install-as-a-plugin). OpenCode and Pi can load the repo's `skills/` directory directly.

## Contents

- `SKILL.md` — when and how to use the skill
- `agents/openai.yaml` — Codex display name and default prompt
- `playbooks/` — focused guidance for each lens
- `scripts/eval.py` — disposable sample project and behavior checks
- `assets/` — diagrams used in the upstream guide

The skill was imported from [danielwh2/improve](https://github.com/danielwh2/improve). The upstream repository does not publish a license file; this folder retains its attribution.
