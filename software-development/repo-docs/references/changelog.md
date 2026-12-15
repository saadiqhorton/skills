# Changelog and release notes

## Format: Keep a Changelog 1.1.0 + Semantic Versioning

Use this unless the repo already has a coherent format of its own (then follow that).

```markdown
# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.4.0] - 2026-12-15

### Added
- `--json` flag for machine-readable output (#42)

### Fixed
- Crash when the config file is empty (#39)

[unreleased]: https://github.com/OWNER/REPO/compare/v1.4.0...HEAD
[1.4.0]: https://github.com/OWNER/REPO/compare/v1.3.2...v1.4.0
```

Section headings, in this order, only when non-empty: **Added, Changed, Deprecated, Removed, Fixed, Security**. Dates are ISO 8601 (YYYY-MM-DD). Newest version first. Keep the compare links at the bottom updated (derive OWNER/REPO from `git remote get-url origin`; match the repo's tag prefix, e.g. `v1.4.0` vs `1.4.0`).

Entries are written for users, not maintainers: what changed from their point of view, not "refactor internals". Skip pure chores, CI tweaks, and doc typo fixes unless they matter to users. Reference PR/issue numbers when known. Mark breaking changes clearly (prefix `**BREAKING:**`).

## Editing an existing changelog
Only touch what's under `[Unreleased]` (and the new version section in release mode). Changelogs often carry extra sections after the version list, such as release notes, migration guides or a horizontal rule followed by older history: leave them exactly where they are. When reordering subsections into the standard order, split off everything from the next `## ` heading or `---` rule first, and afterwards check that no line was lost or moved out of its section.

If the repo states its own versioning policy (for example "PATCH for docs fixes" in the README), follow it when your fixes touch something that's versioned, and bump and log those versions too.

## Picking the version (SemVer)
- Breaking change → MAJOR (for 0.x, bump MINOR)
- New backwards-compatible feature → MINOR
- Bug fixes only → PATCH

If the user gave a version, use it — but if it contradicts the changes (e.g. breaking change in a patch), point it out in the report. If they didn't, propose one, use it, and list it under "Needs your input". Never create the git tag; that's the owner's step.

## Deriving entries
1. Find the last release: latest tag (`git describe --tags --abbrev=0`), or the newest version in CHANGELOG.
2. Read `git log <last-tag>..HEAD` (plus merged PR titles/bodies if `gh` is available and authenticated).
3. If commits use Conventional Commits, map: `feat` → Added, `fix` → Fixed, `perf`/`refactor` with user impact → Changed, `!` or `BREAKING CHANGE:` → breaking, `deprecate` → Deprecated, security fixes → Security. Otherwise read the diffs and classify by hand.
4. Move anything already sitting under `[Unreleased]` into the new version section, merged with the new entries, and leave an empty `[Unreleased]` heading.

## Release notes
For a GitHub Release body, reuse the version's changelog entries and add, above them: a one- or two-sentence summary of the release's highlights, and upgrade notes if anything breaks. Output the release notes in the report (and, if the repo keeps them in files, e.g. `docs/releases/`, write the file). Don't publish the release.

## Missing changelog
For a library, app or CLI without one: create CHANGELOG.md with the header above and an `[Unreleased]` section. Only backfill past versions if tags exist and the user asked for a full audit or release — and keep backfilled entries brief.
