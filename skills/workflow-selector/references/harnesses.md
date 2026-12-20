# Running a workflow in each harness

The patterns in this skill (fan-out, adversarial check, tournament, loop until done, and so on) don't depend on one product. What differs is how each harness runs several agents at once. Pick the row for the harness you're in, and tell the user how to run the chosen pattern there.

Checked against each harness's official docs on Dec 19, 2026.

<!-- harness:start -->
| Harness | How it runs several agents | Custom agents | Docs |
|---|---|---|---|
| Claude Code | Dynamic workflows: a JavaScript script orchestrates many subagents. Start one by putting `ultracode` in the prompt; watch it with `/workflows`. | Subagents and saved workflows | [workflows](https://code.claude.com/docs/en/workflows) |
| Codex | Subagent workflows: Codex spawns specialized agents in parallel and collects their results. Ask it to delegate ("spawn one agent per unit"), or let `AGENTS.md` or skill instructions request it. `/subagents` shows the agent threads in the CLI. | TOML files in `.codex/agents/` or `~/.codex/agents/`, with their own model settings | [subagents](https://developers.openai.com/codex/subagents) |
| Cursor | Subagents, each with its own context window, including in parallel. Built-in ones include `explore` and a verifier-style reviewer. | Markdown files in `.cursor/agents/`; the `model` field picks the model | [subagents](https://cursor.com/docs/agent/subagents) |
| Gemini CLI | Subagents appear to the main agent as tools. Delegate automatically or force one with `@name`. | Markdown files in `.gemini/agents/` or `~/.gemini/agents/`, with a `model` field | [subagents](https://geminicli.com/docs/core/subagents/) |
| OpenCode | Agents with `mode: subagent` run in their own child sessions; ask the primary agent to use one. | Markdown files in `.opencode/agents/`, with a `model` field | [agents](https://opencode.ai/docs/agents/) |
| Pi | No built-in subagents; Pi leaves them to extensions. Use a subagent extension if one is installed, otherwise the fallback below. | Extensions | [Pi](https://github.com/earendil-works/pi) |
| GitHub Copilot | Custom agents tailor Copilot for a task. Parallel subagent support differs by surface, so check the docs for the surface in use. | `*.agent.md` profiles in `.github/agents/` | [custom agents](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/create-custom-agents) |
<!-- harness:end -->

## Fallback for any agent

If the harness can't run subagents, or you don't know whether it can, keep the pattern and run it in one session:

1. **Fan-out:** go through the units one at a time, and write each unit's result to a file (for example `.workflow/<unit>.md`) so earlier results don't blur together.
2. **Adversarial check:** after producing a result, check it again against the rubric as a separate pass, looking for reasons it is wrong. Don't reuse the reasoning that produced it.
3. **Tournament:** compare candidates in pairs and keep a bracket.
4. **Loop until done:** repeat until the stop condition fires, and track what you have already seen in a file.
5. **Model route:** if you can't switch models, spend more effort on the hard parts and less on the easy ones.

The `templates/*.js` files describe each pattern's steps. Read one as a plan even if your harness can't run it: each `spawn_agent` call is one unit of work, done by a subagent or in turn.

## Modifiers

- **Completion bar** ("stop only when ..."): keep going until the bar is met. In Claude Code this is written `/goal: <bar>`, and Codex has a `/goal <objective>` command that sets a persistent target ([docs](https://developers.openai.com/codex/cli/slash-commands)). Any agent can follow the plain wording.
- **Repeat** ("repeat every ..."): re-run on a schedule. In Claude Code this is written `/loop every <interval>`. The fallback in other harnesses is a scheduler outside the agent, such as a cron job or CI schedule that starts the agent with the saved prompt.
