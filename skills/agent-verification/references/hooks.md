# Hooks and harness wiring

Two jobs:
1. **Protect tests and the gate:** stop the agent changing protected paths without approval. Protected by default: test and e2e paths (including `spec/` and `*_spec.rb`), `.agent-gate`, `.agent-protect`, the copied `agent-verification/scripts/` folder, every harness hook config listed below, and `CODEOWNERS`. If `.agent-gate` names a script in the repo, that script is protected too.
2. **Run the gate:** when the agent finishes a turn, run the one gate command and send it back to fix failures.

The logic lives in two harness-neutral scripts:
- `scripts/protect-tests.sh PATH...` (or `--patch FILE|-`, or `--staged`): exits 2 if a path is protected, 0 otherwise. Symlinks are resolved before matching, so a source-named symlink that points at a test is caught, and matching ignores case, so `Tests/` is caught. Paths are matched relative to the repo root (`git rev-parse --show-toplevel`, else the harness project-directory variable (`CLAUDE_PROJECT_DIR` in Claude Code, `GEMINI_PROJECT_DIR` in Gemini CLI), else the current directory), so a parent folder named `tests` does not block source files. `--staged` uses `--no-renames`, so moving a test out of `tests/` is caught. It also protects what the gate command runs: a script named in `.agent-gate`, and the file that defines it for `npm`/`pnpm`/`yarn`/`bun` (`package.json`), `make` (`Makefile`), `just`, `task`, `cargo`, and similar. An approved edit to `package.json`, a `Makefile`, or another runner file gets committed with `ALLOW_PROTECTED_TEST_EDITS=1`. Extra patterns come from `PROTECT_TESTS_PATTERNS`, else from `.agent-protect` in the repo root. `ALLOW_PROTECTED_TEST_EDITS=1` allows protected paths.
- `scripts/run-gate.sh [GATE COMMAND]`: runs the gate (argument, else `$GATE_CMD`, else the first line of `.agent-gate` in the repo root). There is no built-in default. If no gate is configured it exits 3 with `No gate configured: write the command to .agent-gate (step 1)`. On failure it exits with the gate's status and prints the last 40 lines to stderr.

`.agent-gate` is the single source of the gate command. Hooks, the pre-commit hook, and CI all read it.

Thin adapters in `scripts/adapters/` read each harness's hook JSON on stdin and call those two scripts. `scripts/adapters/json-field.sh` reads JSON fields with `jq`, or `python3` if `jq` is missing. `scripts/adapters/json-emit.sh` writes the JSON replies.

**Fail closed.** Every protect adapter blocks when it cannot read the hook input, or when the input lacks the field it needs (`tool_input.file_path` for Claude Code and Gemini CLI, `tool_input.command` for Codex). Claude Code and Codex block with exit 2; Gemini CLI and Copilot deny with their JSON reply. One exception: Copilot documents `toolArgs` as unknown, so if the input parses but holds no path and no patch, `copilot-protect.sh` does not block, and the fallback applies. The adapters need `jq` or `python3`. If neither is installed, they cannot read the input, so they block: `copilot-protect.sh` (and the other protect adapters) then deny every edit, including edits to source files, until `jq` or `python3` is installed.

**End of turn with no gate.** When `.agent-gate` is missing, the stop adapters block once with the "No gate configured" message. They exit 0 when `stop_hook_active` is true (Cursor: when `loop_count` is above 0), so they do not loop.

Turn on test protection only after the suite exists. Before that it interrupts every new test.

<!-- harness:start -->
## Status by harness

| harness | edit guard | end-of-turn gate | status |
|---|---|---|---|
| Claude Code | `PreToolUse` on `Edit\|Write` via `claude-protect.sh` | `Stop` via `stop-gate.sh claude` | live-tested (Claude Code 2.1.346: edit of a test blocked, failing Stop gate sent back, passing gate finished) |
| Codex | `PreToolUse` on `apply_patch` via `codex-protect.sh` | `Stop` via `stop-gate.sh codex` | live-tested (Codex CLI 0.175.0, from a subfolder: test edit blocked, failing gate blocked once, missing `.agent-gate` blocked once with the setup message) |
| Cursor | none shipped; use the fallback | `stop` via `cursor-stop.sh` | docs-only (the `cursor-agent` CLI on the box is a stub that exits 127, so the stop hook was not run; script tested with sample input) |
| Gemini CLI | `BeforeTool` on `write_file\|replace` via `gemini-protect.sh` | `AfterAgent` via `stop-gate.sh gemini` | docs-only (adapters tested with sample input) |
| GitHub Copilot | `preToolUse` via `copilot-protect.sh` | `agentStop` via `stop-gate.sh copilot` | docs-only (adapters tested with sample input) |
| OpenCode | none shipped; use the fallback | none shipped; use the fallback | fallback only |
| Any other agent | git pre-commit | git pre-commit runs the gate | fallback only |
<!-- harness:end -->

## Add package.json and test configs to the guard

`package.json` and runner configs are not protected by default, because agents often need to add scripts or dependencies. To protect them, commit a `.agent-protect` file in the repo root with one extended regex per line:

```
(^|/)package\.json$
(^|/)playwright\.config\.ts$
(^|/)vitest\.config\.[cm]?[jt]s$
```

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

1. **Git pre-commit hook.** Rejects commits that change protected paths (tests, the gate, hook configs, `CODEOWNERS`; renames included) unless `ALLOW_PROTECTED_TEST_EDITS=1`, then runs the gate.
   ```bash
   git config core.hooksPath tools/agent-verification/scripts/adapters
   ```
   `core.hooksPath` is local config, so each clone sets it once. If the repo already uses `.git/hooks/pre-commit` or a hook manager, call `tools/agent-verification/scripts/adapters/pre-commit` from that hook instead.
   The pre-commit hook only slows the agent down: the agent can set `ALLOW_PROTECTED_TEST_EDITS=1` or commit with `--no-verify`, and an agent that never commits never hits it.
2. **CI always runs the gate and the protected-path check** on every pull request, both as required checks. The protected-path check is not optional: the agent can skip the local pre-commit hook with `--no-verify`, by unsetting `core.hooksPath`, or by setting `ALLOW_PROTECTED_TEST_EDITS=1`. In CI, list the files the PR changes against its base, renames split, and pass them to the guard:
   ```bash
   git fetch origin "$BASE_REF"
   # --stdin0 reads NUL-separated paths, so a file named --help or --staged is
   # checked as a path. (`--` before the paths works too.)
   git diff --name-only --no-renames -z "origin/$BASE_REF...HEAD" \
     | tools/agent-verification/scripts/protect-tests.sh --stdin0
   ```
   Exit 2 means a protected path changed. Fail the check unless a maintainer approved the change (for example with a label).
3. **Review of protected-path changes.** Add the test paths, `.agent-gate`, the copied scripts, hook configs, and `CODEOWNERS` itself to `CODEOWNERS`, and require code-owner review on pull requests that touch them. Look for removed, weakened, or skipped assertions.

The real enforcement is the required CI check plus `CODEOWNERS`. A harness hook only sees that harness's own editing tools. A shell command can still change a file, so the fallback applies even where hooks work.

<!-- harness:start -->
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

If this hook cannot be used, or a shell command changes a file behind it, the [universal fallback](#universal-fallback-works-in-every-harness) (git pre-commit, required CI checks, and `CODEOWNERS` review) still applies.
<!-- harness:end -->

<!-- harness:start -->
## Codex

Docs: https://developers.openai.com/codex/hooks

Codex has hooks with the same three levels (event, matcher group, handlers with `type: "command"`). Project hooks go in `.codex/hooks.json` in trusted projects, or inline under `[hooks]` in `config.toml`. Hooks are on by default.

Codex does not run a new or changed project hook until it is trusted. Open `/hooks` in the Codex CLI to review and trust the hooks in `.codex/hooks.json`; Codex skips untrusted hooks, and it loads project hooks only in trusted projects. For scripted runs, `codex exec --dangerously-bypass-hook-trust` runs enabled hooks for that invocation without saved trust. In the live test, the project hooks did not run until the project was trusted (`codex exec --trust`).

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
- `PreToolUse` is denied with exit 2 plus stderr, or with `permissionDecision: "deny"`. `codex-protect.sh` exits 2 when it cannot read the input.
- Codex runs hooks in the session's working directory and sends that `cwd`. `stop-gate.sh` finds the repo root with `git rev-parse --show-toplevel`, so starting Codex in a subfolder works, and patch paths like `../../tests/a.test.ts` are resolved before matching.
- `Stop` continues the turn on `{"decision": "block", "reason": "..."}` and sends `stop_hook_active`.

If this hook cannot be used, or a shell command changes a file behind it, the [universal fallback](#universal-fallback-works-in-every-harness) (git pre-commit, required CI checks, and `CODEOWNERS` review) still applies.
<!-- harness:end -->

<!-- harness:start -->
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

If this hook cannot be used, or a shell command changes a file behind it, the [universal fallback](#universal-fallback-works-in-every-harness) (git pre-commit, required CI checks, and `CODEOWNERS` review) still applies.
<!-- harness:end -->

<!-- harness:start -->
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
            "command": "$GEMINI_PROJECT_DIR/tools/agent-verification/scripts/adapters/stop-gate.sh gemini",
            "timeout": 600000
          }
        ]
      }
    ]
  }
}
```

- `write_file` and `replace` take `file_path`. `gemini-protect.sh` denies with `{"decision": "deny", "reason": "..."}` and exit 0.
- `AfterAgent` runs when the agent loop ends. `decision: "deny"` rejects the response and forces a retry, and the input includes `stop_hook_active`.
- Gemini's hook `timeout` is in milliseconds, and the default is 60000 (60 s), per the [Gemini CLI hooks reference](https://github.com/google-gemini/gemini-cli/blob/main/docs/hooks/reference.md). The 60 s default kills most end-to-end gates, so set `"timeout": 600000` (10 minutes) on the `AfterAgent` hook.

If this hook cannot be used, or a shell command changes a file behind it, the [universal fallback](#universal-fallback-works-in-every-harness) (git pre-commit, required CI checks, and `CODEOWNERS` review) still applies.
<!-- harness:end -->

## OpenCode

Docs: https://opencode.ai/docs/plugins/ , https://opencode.ai/docs/build/plugins/server , and the V1 plugin docs at https://opencode.ai/v1/docs/plugins/

OpenCode uses JavaScript/TypeScript plugins, not stdin hook scripts. Local plugins load from `.opencode/plugins/`.
- Current server plugins register `await ctx.tool.hook("execute.before", (event) => { ... })`, where `event.tool` names the tool. V1 plugins return a `"tool.execute.before"` hook, and V1's example blocks an action by throwing an error.
- The docs do not show the edit tool's input shape in the current plugin API, so this skill ships no OpenCode plugin. OpenCode is **fallback only**: use the pre-commit hook, CI, and review.

<!-- harness:start -->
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

- `preToolUse` can deny a tool call, including `edit` and `create`. With the camelCase event name, the input has `toolName` and `toolArgs`, and `toolArgs` is typed as unknown. `copilot-protect.sh` reads the input with `json-field.sh` (`jq`, or `python3` if `jq` is missing). It looks for `path`, `filePath`, or `file_path` inside `toolArgs`, including when `toolArgs` is a JSON string, and for an apply_patch-style patch in `toolArgs` itself or in its `command`, `patch`, or `input` field. Unreadable input is denied. If the input parses but holds no path and no patch, it does not block, and the fallback applies. Deny with `{"permissionDecision": "deny", "permissionDecisionReason": "..."}`. Exit 2 also denies `preToolUse`.
- `agentStop` forces another turn on `{"decision": "block", "reason": "..."}`, and its input includes `stop_hook_active`.

If this hook cannot be used, or a shell command changes a file behind it, the [universal fallback](#universal-fallback-works-in-every-harness) (git pre-commit, required CI checks, and `CODEOWNERS` review) still applies.
<!-- harness:end -->
