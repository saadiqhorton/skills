# upskill

An [Agent Skills](https://agentskills.io/) skill by [Jakub Krehel](https://github.com/jakubkrehel), adapted from [`jakubkrehel/skills`](https://github.com/jakubkrehel/skills/tree/main/skills/upskill) and licensed under MIT.

## Install

```bash
# Project-local (default) → ./<agent>/skills/
npx skills add saadiqhorton/skills@upskill

# Global → ~/<agent>/skills/
npx skills add saadiqhorton/skills@upskill -g
```

## Use

Invoke `upskill` explicitly when you want an evidence-based review of project history and past agent sessions, followed by ranked proposals for tools and workflows to build.

The skill keeps working files in `.upskill/` and asks that directory be excluded from Git. Read [SKILL.md](./SKILL.md) before use; it includes handling rules for private session history.

## Included files

- `SKILL.md` — workflow and privacy requirements
- `sources.md` — common session history locations and matching guidance
- `reader-brief.md` — brief for reading session logs
- `agents/openai.yaml` — Codex display metadata

## License

MIT. See [LICENSE](./LICENSE) and retain the upstream copyright notice.
