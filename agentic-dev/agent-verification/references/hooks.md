# Hooks and harness wiring

Two jobs:
1. **Protect tests:** stop the agent changing protected test paths without approval.
2. **Run the gate:** when the agent finishes a turn, run the one gate command and send it back to fix failures.

The logic lives in two harness-neutral scripts:
- `scripts/protect-tests.sh PATH...` (or `--patch FILE|-`, or `--staged`): exits 2 if a path is a protected test, 0 otherwise. Patterns can be overridden with `PROTECT_TESTS_PATTERNS`; `ALLOW_PROTECTED_TEST_EDITS=1` allows protected paths.
- `scripts/run-gate.sh [GATE COMMAND]`: runs the gate (argument, else `$GATE_CMD`, else the first line of `.agent-gate` in the repo root, else `npm run check`). Exits with the gate's status and prints the last 40 lines of a failure to stderr.

Thin adapters in `scripts/adapters/` read each harness's hook JSON on stdin and call those two scripts. `scripts/adapters/json-field.sh` reads JSON fields with `jq`, or `python3` if `jq` is missing.

Turn on test protection only after the suite exists. Before that it interrupts every new test.

## Install the scripts in a project

From the installed skill folder:

```bash
mkdir -p tools/agent-verification
cp -R <skill-dir>/scripts tools/agent-verification/
chmod +x tools/agent-verification/scripts/*.sh tools/agent-verification/scripts/adapters/*
echo "<your gate command>" > .agent-gate
```

Commit `tools/agent-verification/` and `.agent-gate` so every harness and CI use the same scripts.

## Universal fallback: works in every harness

Use this everywhere, and always where a harness cannot block edits before they happen.

1. **Git pre-commit hook.** Rejects commits that change protected test paths unless `ALLOW_PROTECTED_TEST_EDITS=1`, then runs the gate.
   ```bash
   git config core.hooksPath tools/agent-verification/scripts/adapters
   ```
   `core.hooksPath` is local config, so each clone sets it once. If the repo already uses `.git/hooks/pre-commit` or a hook manager, call `tools/agent-verification/scripts/adapters/pre-commit` from that hook instead.
   Limit: `git commit --no-verify` skips it, and an agent that never commits never hits it. That is why CI and review matter too.
2. **CI runs the gate** on every pull request, as a required check.
3. **Review of test-path changes.** Add the test paths to `CODEOWNERS`, and require code-owner review or manual review on pull requests that touch them. Look for removed, weakened, or skipped assertions.

A harness hook only sees that harness's own editing tools. A shell command can still change a file, so the fallback applies even where hooks work.

## Claude Code

Docs: https://code.claude.com/docs/en/hooks and https://code.claude.com/docs/en/hooks-guide (the guide's "Block edits to protected files" example uses exit 2).

`.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "\"$CLAUDE_PROJECT_DIR\"/tools/agent-verification/scripts/adapters/claude-protect.sh"
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "\"$CLAUDE_PROJECT_DIR\"/tools/agent-verification/scripts/adapters/stop-gate.sh claude",
            "timeout": 600
          }
        ]
      }
    ]
  }
}
```

- `PreToolUse` runs before `Edit` and `Write`, and receives `tool_input.file_path` (always absolute). `MultiEdit` is not a current Claude Code tool; the file-editing tools are `Edit`, `Write`, and `NotebookEdit`.
- `claude-protect.sh` exits 2 on a protected path. Exit 2 blocks the tool call, and stderr is the reason Claude sees.
- `Stop` runs when Claude finishes responding. `stop-gate.sh claude` exits 0 when the gate passes or when `stop_hook_active` is true, so it does not loop. On failure it prints `{"decision": "block", "reason": "..."}`, which keeps Claude working and gives it the failure.
- `"${CLAUDE_PROJECT_DIR}"` is the directory the session started in.

## Codex

Docs: https://developers.openai.com/codex/hooks

Codex has hooks with the same three levels (event, matcher group, handlers with `type: "command"`). Project hooks go in `.codex/hooks.json` in trusted projects, or inline under `[hooks]` in `config.toml`. Hooks are on by default.

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "apply_patch",
        "hooks": [
          {
            "type": "command",
            "command": "\"$(git rev-parse --show-toplevel)\"/tools/agent-verification/scripts/adapters/codex-protect.sh"
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "\"$(git rev-parse --show-toplevel)\"/tools/agent-verification/scripts/adapters/stop-gate.sh codex",
            "timeout": 600
          }
        ]
      }
    ]
  }
}
```

- File edits go through `apply_patch`; matchers can also name it `Edit` or `Write`. The patch text is in `tool_input.command`, so `codex-protect.sh` checks the paths in its `*** Update File:`-style headers.
- `PreToolUse` is denied with exit 2 plus stderr, or with `permissionDecision: "deny"`.
- `Stop` continues the turn on `{"decision": "block", "reason": "..."}` and sends `stop_hook_active`.

## Cursor

Docs: https://cursor.com/docs/agent/hooks (redirects to the Cursor hooks page at docs.grok.com).

Config: `.cursor/hooks.json` with `"version": 1`.

- **Protect tests:** `preToolUse` runs before any tool, including Write, and can block with `{"permission": "deny"}` or exit 2. But the documented `preToolUse` input example is a Shell call, and the docs do not show where a file edit's path appears. `afterFileEdit` does carry `file_path`, but it runs after the edit, so it cannot block it. Because the path field is not documented, this skill ships no Cursor protect adapter. Use the pre-commit hook, CI, and review.
- **Run the gate:** `stop` runs when the agent loop ends and can return `{"followup_message": "..."}` to continue. Its input has `loop_count`.

```json
{
  "version": 1,
  "hooks": {
    "stop": [
      {
        "command": "./tools/agent-verification/scripts/adapters/cursor-stop.sh",
        "loop_limit": 3
      }
    ]
  }
}
```

`cursor-stop.sh` exits 0 when `loop_count` is above 0, so it asks for at most one retry per turn.

## Gemini CLI

Docs: https://geminicli.com/docs/hooks/ and https://github.com/google-gemini/gemini-cli/blob/main/docs/hooks/reference.md ; tool argument keys: https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/tools.md

`.gemini/settings.json`:

```json
{
  "hooks": {
    "BeforeTool": [
      {
        "matcher": "write_file|replace",
        "hooks": [
          {
            "type": "command",
            "command": "$GEMINI_PROJECT_DIR/tools/agent-verification/scripts/adapters/gemini-protect.sh"
          }
        ]
      }
    ],
    "AfterAgent": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "$GEMINI_PROJECT_DIR/tools/agent-verification/scripts/adapters/stop-gate.sh gemini"
          }
        ]
      }
    ]
  }
}
```

- `write_file` and `replace` take `file_path`. `gemini-protect.sh` denies with `{"decision": "deny", "reason": "..."}` and exit 0.
- `AfterAgent` runs when the agent loop ends. `decision: "deny"` rejects the response and forces a retry, and the input includes `stop_hook_active`.
- Gemini's hook `timeout` is in milliseconds.

## OpenCode

Docs: https://opencode.ai/docs/plugins/ , https://opencode.ai/docs/build/plugins/server , and the V1 plugin docs at https://opencode.ai/v1/docs/plugins/

OpenCode uses JavaScript/TypeScript plugins, not stdin hook scripts. Local plugins load from `.opencode/plugins/`.
- Current server plugins register `await ctx.tool.hook("execute.before", (event) => { ... })`, where `event.tool` names the tool. V1 plugins return a `"tool.execute.before"` hook, and V1's example blocks an action by throwing an error.
- The docs do not show the edit tool's input shape in the current plugin API, so this skill ships no OpenCode plugin. Use the pre-commit hook, CI, and review.

## GitHub Copilot (CLI and cloud agent)

Docs: https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-hooks and https://docs.github.com/en/copilot/reference/hooks-reference

Repository hooks go in `.github/hooks/*.json`, with `"version": 1`.

```json
{
  "version": 1,
  "hooks": {
    "preToolUse": [
      {
        "type": "command",
        "bash": "./tools/agent-verification/scripts/adapters/copilot-protect.sh",
        "timeoutSec": 15
      }
    ],
    "agentStop": [
      {
        "type": "command",
        "bash": "./tools/agent-verification/scripts/adapters/stop-gate.sh copilot",
        "timeoutSec": 600
      }
    ]
  }
}
```

- `preToolUse` can deny a tool call, including `edit` and `create`. With the camelCase event name, the input has `toolName` and `toolArgs`, and `toolArgs` is typed as unknown. `copilot-protect.sh` looks for `path`, `filePath`, or `file_path` inside `toolArgs`; if none is present it does not block, and the fallback applies. Deny with `{"permissionDecision": "deny", "permissionDecisionReason": "..."}`. Exit 2 also denies `preToolUse`.
- `agentStop` forces another turn on `{"decision": "block", "reason": "..."}`, and its input includes `stop_hook_active`.
