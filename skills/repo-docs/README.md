# repo-docs

An [Agent Skills](https://agentskills.io/specification) skill that audits, fixes and maintains the docs of a public-facing GitHub repo: README, `docs/`, API docs, CHANGELOG, release notes, and community files (CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, issue and PR templates). It edits files directly, makes local commits (never pushes), and ends with a detailed report.

It follows popular conventions: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), [SemVer](https://semver.org/), [Conventional Commits](https://www.conventionalcommits.org/), the [Contributor Covenant](https://www.contributor-covenant.org/), and GitHub issue forms. A repo's own existing conventions win when they're coherent.

## Install

```bash
# Project-local (default) → ./<agent>/skills/
npx skills add saadiqhorton/skills@repo-docs

# Global → ~/<agent>/skills/
npx skills add saadiqhorton/skills@repo-docs -g
```

## Use

| Mode | Example |
|---|---|
| Full audit | "audit the docs in this repo", "get this repo ready to open-source" |
| After a code change | "update the docs for my last commit", "docs for PR #42" |
| Release | "prep release 1.4.0", "write release notes" |
| Single task | "just fix the broken links", "add a CONTRIBUTING file" |

Every mode runs the secret scan. If it finds a real credential, it removes it from the current files in its own commit and puts a 🚨 rotate-this-key warning at the top of the report. It does not rewrite git history.

It never adds or changes a LICENSE on its own (that's the owner's legal call), and never invents contacts or version numbers; it leaves a marked `TODO(repo-docs)` placeholder and lists it in the report.

### Optional config

Drop a `.repo-docs.yml` in the target repo to override the project type, ignore paths, skip community files, set the changelog path and tag prefix, or allow known-safe secret matches. See [`references/config.md`](./references/config.md).

### Scripts

Standard-library Python 3, so they run anywhere. If Python isn't available, the agent does the same checks by hand.

```bash
python3 <skill-dir>/scripts/check_links.py <repo> [--external]   # broken links, images, anchors
python3 <skill-dir>/scripts/scan_secrets.py <repo>               # secrets + internal leaks (masked)
```

## Contents

- `SKILL.md` — modes, workflow (orient → check → fix → commit → report), secret handling, report template
- `references/readme.md` — README sections by project type, docs structure, style
- `references/community-files.md` — which community files each project type needs and what goes in them
- `references/changelog.md` — Keep a Changelog + SemVer, deriving entries from commits, release notes
- `references/config.md` — the `.repo-docs.yml` format
- `scripts/check_links.py` — link, image and anchor checker
- `scripts/scan_secrets.py` — secret and leak scanner
- `LICENSE` — MIT

## License

MIT. Use freely.
