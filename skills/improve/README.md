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

## Contents

- `SKILL.md` — when and how to use the skill
- `agents/openai.yaml` — Codex display name and default prompt
- `playbooks/` — focused guidance for each lens
- `scripts/eval.py` — disposable sample project and behavior checks
- `assets/` — diagrams used in the upstream guide

The skill was imported from [danielwh2/improve](https://github.com/danielwh2/improve). The upstream repository does not publish a license file; this folder retains its attribution.
