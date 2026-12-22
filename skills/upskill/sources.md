# Where sessions live

Check each path and use what exists. Formats change between versions, so read the first line of a file before parsing it.

| Harness | Prompts | Full sessions |
| --- | --- | --- |
<!-- harness:start -->
| Claude Code | `~/.claude/history.jsonl`, one JSON object per line with `display`, `timestamp` in milliseconds, `project`, `sessionId` and `pastedContents` | `~/.claude/projects/<project path with slashes as dashes>/*.jsonl` |
| Codex | `~/.codex/history.jsonl`, with `text`, `ts` in seconds and `session_id` | `~/.codex/sessions/<year>/<month>/<day>/` and `~/.codex/archived_sessions/`. The first line of each session holds the working directory at `payload.cwd` |
| Cursor | none in one file | `~/.cursor/projects/<project path with slashes as dashes>/agent-transcripts/<id>/<id>.jsonl`. Entries carry no date field, so use the file's modified time |
| opencode | none in one file | `~/.local/share/opencode/` |

A harness missing from this table still keeps its history somewhere under the home directory. Look for it before reporting the source as missing.
<!-- harness:end -->

## Matching prompts to the project

Use the project's folder name as a whole path segment to find candidate paths, not as proof that they belong to this project. Before collecting any prompts, verify each candidate's repository identity: linked worktrees share a Git common directory, and separate clones should have the same repository remote. Keep only paths that match the current project. If a candidate has no Git identity or the identity is ambiguous, ask the person before including it. List the verified paths in the notes.

Where the prompt file carries no path, as with Codex, read each session's working directory and keep the sessions that ran inside the project.

Prompts about this project typed inside another project's session are left out. Say so in the report when a search shows there are some.

## Pastes and images

<!-- harness:start -->
Claude Code stores a prompt's `display` with placeholders: `[Image #1]` for a screenshot and `[Pasted text #1 +37 lines]` for a paste. A short paste keeps its text in `pastedContents`. A long one is stored elsewhere by hash. Other harnesses use their own session formats; inspect the matching records. Count the pastes you could not recover.
<!-- harness:end -->

## What the prompt file leaves out

The prompt file holds what the person typed. The full sessions also hold what the agent did, which answers two questions the prompts cannot. One is which commands and skills the agent ran most. The other is what it was doing just before a correction.

Open a session to read it only for a pattern you intend to act on.
