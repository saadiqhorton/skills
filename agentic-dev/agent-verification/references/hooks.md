# Test-protection hooks

Checked against the Claude Code hooks reference (https://code.claude.com/docs/en/hooks), the Codex hooks docs (https://developers.openai.com/codex/hooks), and the hooks docs served at https://cursor.com/docs/agent/hooks, on 2026-12-19.

Turn on the protect-tests hook only after the suite exists. Before that it interrupts every new test.

## Claude Code

Both snippets go in `.claude/settings.json`. Merge the `hooks` keys if the file already has hooks.

### 1. Protect tests: PreToolUse on Edit|Write

`MultiEdit` does not exist in current Claude Code: the docs and tools reference list no `MultiEdit` tool; the file-editing tools are `Edit`, `Write`, and `NotebookEdit`. So the matcher is `Edit|Write`, which the docs give as an exact-match list. Add `|NotebookEdit` only if the repo keeps tests in notebooks.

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
            "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/protect-tests.sh"
          }
        ]
      }
    ]
  }
}
```

`.claude/hooks/protect-tests.sh` (needs `jq`; `chmod +x` it). Edit the `PROTECTED` pattern to the repo's test and e2e paths:

```bash
#!/usr/bin/env bash
# Ask before the agent edits a protected test path.
PROTECTED='(^|/)(tests?|e2e)/|\.(test|spec)\.[cm]?[jt]sx?$|(^|/)test_[^/]*\.py$|_test\.py$'

FILE=$(jq -r '.tool_input.file_path // ""')
if [ -n "$FILE" ] && printf '%s' "$FILE" | grep -Eq "$PROTECTED"; then
  jq -n '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "ask",
      permissionDecisionReason: "This file is a protected test. Ask the user before changing it."
    }
  }'
fi
exit 0
```

`"ask"` prompts the user, which matches "without asking". Use `"deny"` to block outright. With no match the script prints nothing and exits 0, so the normal permission flow applies.

Limits: the hook sees only `Edit` and `Write`. A shell command (`sed`, a redirect) or another tool can still change the file, so keep CI and required review on pull requests that touch these paths.

### 2. Run the gate: Stop

`.claude/settings.json`:

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/run-gate.sh",
            "timeout": 600
          }
        ]
      }
    ]
  }
}
```

`.claude/hooks/run-gate.sh`. `GATE` is the one gate command, or the key flows if the full suite is too slow for every turn (leave the rest to CI):

```bash
#!/usr/bin/env bash
GATE="npm run check"
INPUT=$(cat)

# Already continuing because of this hook: do not loop.
if [ "$(printf '%s' "$INPUT" | jq -r '.stop_hook_active // false')" = "true" ]; then
  exit 0
fi

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
if OUT=$(bash -c "$GATE" 2>&1); then
  exit 0
fi

jq -n --arg reason "$GATE failed. Fix it before finishing:
$(printf '%s' "$OUT" | tail -n 40)" \
  '{decision: "block", reason: $reason}'
```

Why it is written this way, from the docs:
- `decision: "block"` stops Claude from stopping; `reason` tells it why to continue.
- `stop_hook_active` is `true` when the turn already continued because of a Stop hook. Skipping then avoids looping on a failure the agent cannot fix. Claude Code also caps consecutive continuations at 8.
- A Stop hook that exits 2 with blank stdout is treated as a missing script when stderr says `No such file` or `can't open`. So the script reports failure with JSON and exit 0, not exit 2.

## Codex

Codex has hooks with the same events. `PreToolUse` can block `apply_patch`, which matchers can also name `Edit` or `Write`; for `apply_patch`, the patch text is in `tool_input.command`. Deny with the same `permissionDecision: "deny"` output or exit 2. Its `Stop` hook continues the turn on `{"decision": "block", "reason": "..."}` and sends `stop_hook_active`. Put them in `.codex/hooks.json` (trusted projects) or `[hooks]` in `config.toml`.

One line: reuse both Claude Code scripts from `.codex/hooks.json` with `PreToolUse` matcher `apply_patch`, after changing the protect script to scan `tool_input.command` for protected paths.

## Cursor

Cursor hooks live in `.cursor/hooks.json` with `"version": 1`. `preToolUse` fires before any tool and can return `{"permission": "deny"}`; `stop` can return `followup_message` to continue, and takes `loop_limit`.

One line: a `preToolUse` hook that denies edits whose input path matches the protected paths, plus a `stop` hook that runs the gate and returns a `followup_message` when it fails.

If hooks are unavailable in either agent, rely on CI running the gate command and on required review of pull requests that change test paths.
