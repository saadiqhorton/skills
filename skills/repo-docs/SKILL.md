---
name: repo-docs
description: Audit, fix and maintain the documentation of a public-facing GitHub repository — README, /docs, guides, API docs, CHANGELOG, release notes, and community files (CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, LICENSE, issue/PR templates). Use this whenever the user wants to clean up, update, audit or improve a repo's docs, check for stale or broken documentation, update docs after a code change or PR, write a changelog entry or release notes for a version, add missing community files, or make a repo "ready to go public" — even if they only say "fix the docs", "the README is out of date", "prep the release" or "check this repo before I open-source it".
license: MIT
compatibility: Needs git. Optional - Python 3 (standard library only) for the link and secret-scan scripts; network access for external link checks; gh for PR context in release mode.
metadata:
  author: Saadiq Horton
  version: "1.0.0"
---

# repo-docs

Keep a public repo's documentation accurate, complete, safe to publish, and in line with widely used conventions. Works on any project type and with any coding agent: everything here is plain instructions plus optional standard-library Python scripts.

Public docs are the first thing strangers see. The bar is: a new visitor can understand what the project is, install it, use it, and contribute — and nothing in the repo embarrasses or endangers the owner.

## Modes

Figure out which mode the user wants from their request. If unclear, default to **Full audit**.

| Mode | Trigger examples | Scope |
|---|---|---|
| **Full audit** | "audit the docs", "clean up this repo", "get it ready to open-source" | Everything below, whole repo |
| **After a code change** | "update docs for my last commit", "docs for PR #42", "I renamed the CLI flags" | Only docs affected by the given diff/commits/PR |
| **Release** | "prep release 1.4.0", "write release notes" | CHANGELOG entry + release notes for one version |
| **Single task** | "just fix broken links", "add a CONTRIBUTING file" | Only that task, nothing else |

Stay inside the chosen scope. In single-task mode, if you notice something serious outside it (especially a secret), mention it in the report but don't fix it unless it's a secret (see Safety).

## Workflow

### 1. Orient
- Confirm you're at the repo root and it's a git repo (`git rev-parse --show-toplevel`). Note the current branch and whether the working tree is clean. If it's dirty, don't mix your commits with the user's uncommitted work: tell them and ask whether to proceed (commit only your own files) or stop.
- Read `.repo-docs.yml` at the root if present (see `references/config.md`). It overrides defaults.
- Identify the **project type** (library/package, app/CLI, web service, docs/content-only, template/starter, other) from manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, etc.), the source layout, and the README. Type drives what's "necessary" (see `references/community-files.md`).
- Find the docs: README*, `docs/`, docs-site config (mkdocs.yml, docusaurus.config.*, .vitepress/, etc.), CHANGELOG*, community files in root, `docs/` or `.github/`.
- Detect existing conventions (heading style, changelog format, commit style from `git log --oneline -20`). **Existing conventions in the repo win** over defaults, as long as they're coherent. Only switch formats if the current one is inconsistent or broken, and say so in the report.

### 2. Check
Run the checks that fit the mode. Use the scripts when Python 3 is available; otherwise do the same checks by hand (the scripts' docstrings describe what they look for).

- **Safety** — `python3 <skill-dir>/scripts/scan_secrets.py <repo>` (always run this in every mode; it's cheap and the stakes are high). Also look by eye for internal-only content: private hostnames/IPs, internal tool or ticket links, colleague names/emails that weren't meant to be public, `TODO`/`FIXME`/"don't ship" notes in docs, absolute local paths like `/Users/<name>/...`.
- **Links & images** — `python3 <skill-dir>/scripts/check_links.py <repo>` checks relative links, image paths and in-repo heading anchors. Add `--external` to also check http(s) URLs (needs network). URLs it marks UNVERIFIED were refused or unreachable from where you're running, which is not the same as broken: confirm them another way if you can (for GitHub links, `gh api repos/OWNER/REPO` or `.../pulls/N`), otherwise list them under "Checks run" as unverified, never as broken.
- **Accuracy (stale docs)** — compare docs to the code: install commands vs. the manifest/package name, CLI flags and subcommands vs. the arg parser, function/class names and signatures in examples vs. the source, env vars and config keys vs. where they're read, supported versions vs. CI matrix/engines field, badge URLs vs. actual workflows. Run a short example or `--help` when it's safe and cheap to do so. When you can't verify something, flag it rather than guess.
- **Completeness & structure** — see `references/readme.md` for the expected README sections by project type and docs-structure guidance.
- **Community files** — see `references/community-files.md` for what each project type needs.
- **Changelog** — see `references/changelog.md`.

### 3. Fix
Edit files directly. Principles:
- **Preserve the author's voice and content.** Fix what's wrong, fill what's missing; don't rewrite good prose for taste.
- **Never invent facts.** If you don't know a project's support email, security contact, license choice, or a version number, don't make one up. Use a clearly marked placeholder like `<!-- TODO(repo-docs): add security contact -->` and list it in the report. License choice in particular is the owner's legal decision — never add or change a LICENSE without the user explicitly choosing one; recommend instead.
- Write for a newcomer: concrete commands they can copy, minimal jargon, examples that actually run.
- Keep markdown clean: one H1, sequential heading levels, fenced code blocks with a language tag, relative links for in-repo files, alt text on images.
- For a docs site, edit the source files and update the nav/sidebar config when you add or move a page.

### 4. Commit (don't push)
Make local commits using [Conventional Commits](https://www.conventionalcommits.org/), grouped by concern so each is easy to review or revert, e.g.:
- `docs: fix outdated install instructions in README`
- `docs: repair broken links and image paths`
- `docs: add CONTRIBUTING and SECURITY policy`
- `chore(release): update CHANGELOG for 1.4.0`
- `fix: remove leaked API key from config example` (secrets get their own commit)

Commit only files you changed. Never push, force-push, rewrite history, or create tags — those are the owner's calls. If the repo already uses a different commit style, follow it.

### 5. Report
Give the user a detailed report in your reply using this structure:

```
## repo-docs report — <repo name> (<mode>)

### 🚨 Urgent
<secrets found + required actions; omit section if none>

### Changes made
<per commit: hash, message, and a bullet list of what changed and why>

### Needs your input
<placeholders left, decisions only the owner can make (license, contacts, version numbers), anything you couldn't verify>

### Found but not fixed
<out-of-scope issues, external links that failed, things that need code changes rather than doc changes>

### Checks run
<which checks ran, which were skipped and why (e.g. no network for external links)>
```

## Safety: secrets and leaks

If you find a real credential (API key, token, password, private key, connection string with a password):
1. **Remove it from the current files** — replace with a placeholder (`YOUR_API_KEY`) or an env-var reference — in its own commit.
2. **Put it at the top of the report under 🚨 Urgent**, and tell the user clearly:
   - The secret is still in git history and, if the repo was ever public or pushed, must be treated as compromised. **Rotate/revoke it now** at the provider.
   - Removing it from history requires a rewrite (`git filter-repo` or BFG) plus a force-push, and doesn't undo exposure. You did not do this.
3. Don't repeat the full secret in your report — show only the file, line, type, and a masked fragment (first 4 chars).

Treat obvious examples/placeholders (`sk-xxxx`, `your-token-here`, documented test keys) as false positives, but mention borderline cases under "Needs your input".

## Reference files
- `references/readme.md` — README sections by project type, docs structure, badges
- `references/community-files.md` — which community files each project type needs, and what goes in them
- `references/changelog.md` — Keep a Changelog + SemVer, release notes, deriving entries from commits
- `references/config.md` — the optional `.repo-docs.yml` format
