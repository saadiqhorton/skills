# Optional config: `.repo-docs.yml`

Place at the repo root. Every key is optional; anything missing uses the skill's defaults. If the file is invalid, say so in the report and continue with defaults.

```yaml
# Override the detected project type:
# library | app | cli | service | docs | template | other
project_type: library

# Paths (globs) to skip for all checks — vendored code, generated docs, fixtures
ignore:
  - vendor/**
  - docs/api/generated/**
  - tests/fixtures/**

# Community files not to create (e.g. provided by an org-level .github repo)
skip_community_files:
  - CODE_OF_CONDUCT.md
  - SUPPORT.md

# Changelog
changelog:
  path: CHANGELOG.md          # or docs/changelog.md, etc.
  format: keep-a-changelog    # keep-a-changelog | custom (follow existing file as-is)
  tag_prefix: v               # "v" for v1.2.3, "" for 1.2.3

# Commit messages
commits:
  style: conventional         # conventional | match-repo
  scope: docs                 # optional default scope, e.g. "docs(readme): ..."

# Links
links:
  check_external: true        # check http(s) URLs when network is available
  ignore_urls:                # regexes for URLs that are fine but fail checks (auth walls, rate limits)
    - "^https://example\\.com/private"

# Secret scan
secrets:
  allow:                      # regexes for known-safe matches (documented test keys, etc.)
    - "AKIAIOSFODNN7EXAMPLE"

# Contacts the skill may use instead of placeholders
contacts:
  security: security@example.org
  conduct: conduct@example.org
```

When passing config to the scripts: `check_links.py --ignore <glob> ... --ignore-url <regex> ...` and `scan_secrets.py --ignore <glob> ... --allow <regex> ...`.
