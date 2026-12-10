# make-it-better

An [Agent Skills](https://agentskills.io/specification) skill that upgrades frontend UI or backend code quality in one focused pass without bloat. It inspects the target files or recent changes, picks ONE high-impact improvement for the layer (frontend/UI, backend/logic, or full-stack), makes it, runs the existing tests or typechecks, and summarizes the upgrade in 3 bullet points.

It only runs when you ask for it, for example "make it better", "polish this page", "improve this code", or "clean up this component".

## Install

```bash
# Project-local (default) → ./<agent>/skills/
npx skills add saadiqhorton/skills@make-it-better

# Global → ~/<agent>/skills/
npx skills add saadiqhorton/skills@make-it-better -g
```

## Use

Call it explicitly: `/make-it-better` (Claude Code, Cursor), `$make-it-better` (Codex), or `@make-it-better` (OpenCode). Add the layer or target to point it somewhere:

```
/make-it-better
/make-it-better frontend: the settings page
/make-it-better backend: src/api/orders.ts
```

### Explicit invocation only

The skill's description says to use it only when you explicitly ask. For a hard guarantee in Claude Code, add this line to the `SKILL.md` frontmatter after installing:

```yaml
disable-model-invocation: true
```

That field is Claude Code-specific. The open Agent Skills spec doesn't allow it (`skills-ref validate` rejects it), and other harnesses ignore it, so it isn't in the committed file.

## Contents

- `SKILL.md` — the full instructions: the three layers, the strict guardrails, and the 3-bullet summary
- `LICENSE` — MIT
- `README.md` — this file

## License

MIT. Use freely.
