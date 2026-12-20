# workflow-selector

An [Agent Skills](https://agentskills.io/specification) skill that classifies a freeform task into the right **dynamic workflow** pattern and hands back a copy-paste prompt + JS template.

Source: Thariq's "A harness for every task" article (Jun 2 2026) + the official [dynamic workflows docs](https://code.claude.com/docs/en/workflows).

## Install

```bash
# Project-local (default) → ./<agent>/skills/
npx skills add saadiqhorton/skills@workflow-selector

# Global → ~/<agent>/skills/
npx skills add saadiqhorton/skills@workflow-selector -g

# optional: verify structure (adjust path for agent + scope)
python3 <skill-dir>/scripts/validate.py
```

## Use

In any coding agent session, describe your task. When the agent detects the trigger conditions (N>=10 units, ranking needed, adversarial rigor, "use a workflow", or Claude Code's "ultracode" keyword), it loads this skill, classifies the task, and returns:

```
🎯 Pattern: <name> (<one-line why>)

📋 Paste this into your agent:
Run as a multi-agent workflow: <single-sentence task>

🛠 How to run it here: <see references/harnesses.md>

📜 Workflow script: templates/<name>.js (plug in your values at the top)

```

<!-- harness:start -->
In Claude Code the prompt starts with the `ultracode` keyword, and the output adds `Watch: /workflows` and `Save: press s`. Other harnesses run the same pattern with subagents or step by step; see [`references/harnesses.md`](./references/harnesses.md).
<!-- harness:end -->

## What's inside

```
workflow-selector/
├── SKILL.md                          # entry point: classifier + when-to-use
├── LICENSE                           # MIT
├── references/
│   ├── pattern-rubric.md            # the 7 patterns, signals, anti-patterns
│   ├── composition-cheatsheet.md    # real tasks → pattern stacks
│   └── examples.md                  # 8 worked examples from the article
├── templates/
│   ├── classify-and-act.js          # 7 base pattern templates
│   ├── fan-out-synthesize.js
│   ├── adversarial-verify.js
│   ├── generate-filter.js
│   ├── tournament.js
│   ├── loop-until-done.js
│   ├── model-route.js
│   ├── refactor-fleet.js            # 3 composition templates
│   ├── claim-verifier.js
│   └── session-rule-miner.js
└── scripts/
    └── validate.py                  # structural + syntax checks
```

## The 7 patterns

| # | Pattern | When to use |
|---|---------|-------------|
| 1 | **classify-and-act** | Task starts with "what kind of X is this?" |
| 2 | **fan-out-synthesize** | N independent units, one synthesis at the end |
| 3 | **adversarial-verify** | Each output needs checking by a separate agent |
| 4 | **generate-filter** | Brainstorm many, filter to top K |
| 5 | **tournament** | Rank by pairwise judgment (better than absolute scoring) |
| 6 | **loop-until-done** | Unknown work amount, stop on a signal |
| 7 | **model-route** | Different parts want different model sizes |

Read `references/pattern-rubric.md` for the full classifier.

## Running it in each harness

[`references/harnesses.md`](./references/harnesses.md) lists how each harness runs several agents at once, with links to its docs, and a fallback for any agent: one subagent per unit if the harness has subagents, otherwise work through the units one at a time and keep the pattern's checks.

<!-- harness:start -->
### Claude Code limits and saving

Other harnesses have their own limits; see `references/harnesses.md` for the fallback.

- Trigger keyword: `ultracode` (v2.1.160+) or `workflow` (older)
- Requires Claude Code v2.1.154+ and dynamic workflows enabled in `/config`
- Article limits: 100 agents per run, 25 tool calls per agent, 50 min max runtime
- Press `s` in the `/workflows` view after a successful run. The script becomes a slash command in `~/.claude/workflows/` or `.claude/workflows/`. The whole point of dynamic workflows is repeatability — if a one-off didn't get saved, it was probably the wrong tool.
<!-- harness:end -->

## Modifiers — completion bar and repeat

These are **orthogonal to pattern selection** — they compose onto any pattern. See `SKILL.md` for the full guide.

| Modifier | Use when | Example |
|---|---|---|
| Stop only when `<bar>` | Hard completion requirement (don't stop until X) | `Stop only when: at least 5 verified patterns` |
| Repeat every `<interval>` | Recurring task, run on a schedule | `Repeat every 1h` |
| Both | Both — burns tokens, only when explicitly needed | `Repeat every 30m. Stop only when: process all open tickets` |
| None | One-shot, bounded task | (default) |

In Claude Code these are written `/goal "<bar>"` and `/loop every <interval>`; other harnesses get the plain wording (any agent can follow it).

## License

MIT. Use freely.
