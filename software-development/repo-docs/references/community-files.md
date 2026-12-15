# Community health files

GitHub recognizes these in the repo root, `docs/`, or `.github/`. Don't duplicate a file that already exists in another of those locations, and note that an org-level `.github` repository can provide defaults — if the repo's owner has one, a missing file may be intentional (check `.repo-docs.yml` or ask).

## What's necessary by project type

| File | Personal / small | Library / package | App / CLI | Active multi-contributor project | Docs / content |
|---|---|---|---|---|---|
| README.md | ✅ | ✅ | ✅ | ✅ | ✅ |
| LICENSE | recommend* | recommend* | recommend* | recommend* | recommend* |
| CONTRIBUTING.md | – | ✅ | ✅ | ✅ | ✅ |
| CODE_OF_CONDUCT.md | – | ✅ if accepting outside contributions | same | ✅ | ✅ if community-driven |
| SECURITY.md | – | ✅ | ✅ | ✅ | – |
| CHANGELOG.md | – | ✅ | ✅ | ✅ | – |
| .github/ISSUE_TEMPLATE/ | – | ✅ | ✅ | ✅ | optional |
| .github/PULL_REQUEST_TEMPLATE.md | – | optional | optional | ✅ | optional |
| SUPPORT.md | – | – | optional | optional | – |
| CODEOWNERS / FUNDING.yml | only if the owner asks | | | | |

"Active multi-contributor" = several distinct commit authors recently, or open issues/PRs from outsiders.

\* **LICENSE is never added or changed without the owner's explicit choice.** A public repo without a license is "all rights reserved" by default, so flag a missing license prominently under "Needs your input" and suggest common options (MIT — permissive and simple; Apache-2.0 — permissive with a patent grant; GPL-3.0 — copyleft). If the manifest already declares a license (e.g. `"license": "MIT"` in package.json), that counts as the owner's choice: add the matching standard text with the correct year and holder (from git history / manifest author; placeholder if unknown).

## What goes in each

**CONTRIBUTING.md** — how to set up a dev environment, run tests and lint, branch/commit conventions (match what the repo uses), how to submit a PR, where to ask questions. Keep commands accurate to the repo's actual tooling.

**CODE_OF_CONDUCT.md** — use the Contributor Covenant (current version 2.1) verbatim; it's the most widely adopted. The enforcement contact must be real: use a placeholder and flag it if unknown. Never put a guessed email.

**SECURITY.md** — supported versions table; how to report a vulnerability privately (GitHub private vulnerability reporting via the Security tab is a good default if no email is known — say so, and flag that the owner should enable it); expected response time only if the owner states one; ask reporters not to open public issues.

**Issue templates** — prefer issue forms (`.github/ISSUE_TEMPLATE/*.yml`): `bug_report.yml` (steps to reproduce, expected vs actual, version, environment), `feature_request.yml` (problem, proposed solution, alternatives), and `config.yml` (optionally disabling blank issues and linking to discussions/support).

**PULL_REQUEST_TEMPLATE.md** — short: what and why, linked issue, checklist (tests, docs, changelog).

## Fixing existing ones
Check that they're accurate (commands still work, links resolve, contacts aren't placeholder text left in a "real" file, CoC version not ancient), and consistent with each other (CONTRIBUTING's commit style matches what the repo actually does).
