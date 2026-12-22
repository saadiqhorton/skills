---
name: repo-organizer
description: Organize a code repository - its folder structure, file placement, naming and the way the code itself is divided up. Surveys the repo, proposes a structure with reasons, waits for approval, then moves files and fixes every reference without breaking builds, deploys or running services. Use this whenever the user says a project or repo is messy, cluttered, disorganized or hard to navigate; asks how to structure or restructure folders; wants to split a huge file, merge duplicated code, break circular imports or get rid of a dumping-ground utils folder; asks where a new file should go; or wants layout conventions written down so the repo stays tidy. Covers JavaScript/TypeScript, Python, monorepos, and infrastructure or homelab repos (Docker Compose, Ansible, Terraform, Kubernetes). Not for writing docs content, fixing a single bug, or formatting and linting.
license: MIT
compatibility: Needs git. Optional - Python 3.8+ (standard library only) for the survey and reference-check script.
metadata:
  author: Saadiq Horton
  version: "1.0.0"
---

# Repo Organizer

A well-organized repo lets someone who has never seen it guess where a thing lives, and lets a typical change land in one place. Everything below serves those two tests. A tidy-looking tree that fails them is not an improvement.

## Pick the job

- **Reorganize**: folders, file placement, names, clutter. Follow the whole workflow.
- **Restructure code**: split files, merge duplicates, untangle dependencies. Same workflow, and read `references/code-structure.md` before planning.
- **Keep it organized**: write conventions down, or decide where a new file goes. Skip to "Keep it organized".

If the user asked only for an opinion or a review, stop after the plan.

## Workflow

### 1. Survey, changing nothing

Read the README, any CLAUDE.md / AGENTS.md / CONTRIBUTING / ARCHITECTURE file, the build and CI config, and the deploy config. Then run, with this skill's own path:

```bash
python3 -I <skill>/scripts/repo_map.py survey <repo>
```

It reports clutter, long files, import cycles, unresolved imports, files in different folders that change together in git history, and files whose location matters to something outside the code. These are leads. Open the files before drawing a conclusion: a long file can be one coherent thing, and "nothing imports this" is often a script someone runs by hand.

Then read the reference for each stack present:

| Present | Read |
|---|---|
| package.json | `references/javascript.md` |
| .py files | `references/python.md` |
| several apps or packages, or several languages | `references/monorepo.md` |
| Compose, Ansible, Terraform, Kubernetes, host config | `references/infrastructure.md` |

Finally, find out how the repo proves it works (tests, type check, build, `docker compose config`, `terraform validate`) and run it now. Without a baseline you can't tell breakage you caused from breakage that was already there. If there is no check at all, say so in the plan, because it raises the risk of every move.

### 2. Decide the structure

Work down this list. An earlier item beats a later one.

1. **What the framework or tool requires.** Routing folders, Ansible roles and Go's `internal/` are not style choices.
2. **What the repo already does.** If most of it follows a pattern, extend that pattern to the rest. One consistent, imperfect convention beats two good ones.
3. **What changes together lives together.** Use the co-change list. Prefer grouping by feature or domain over grouping by file type once there is more than a handful of features.
4. **Dependencies point one way**, from specific code toward general code. Shared code never imports from a feature.
5. **The root is a table of contents.** Keep what tools or readers expect there, and move the rest.

Match the structure to the size. A dozen files can sit flat. Folders holding one file, empty folders "for later" and layers that only pass calls through all cost navigation and give nothing back. When a folder is fine, leave it alone. "This is already well organized, here are two small fixes" is a good result.

Names should say what something is for. `utils`, `helpers`, `common` and `misc` attract unrelated code because nothing is ever out of place in them. Move each function next to its only caller, or into a module named for its subject (`dates`, `currency`). A small, truly generic `lib/utils` that a framework or generator expects can stay.

### 3. Check what the moves would break

Write the moves to a file outside the repo, one `old/path<TAB>new/path` per line (folders allowed), and run:

```bash
python3 -I <skill>/scripts/repo_map.py refs <repo> --moves <moves.tsv>
```

It lists references in code, CI, Dockerfiles, config, docs and scripts that would stop resolving. It cannot see outside the repo, so also ask what else knows these paths: a hosting dashboard's root directory, cron jobs or systemd units on a server, a git checkout that something pulls, bookmarks to docs, or people who import this as a package. Put the ones you can't check in the plan as questions.

### 4. Present the plan and wait

Use this shape, and drop sections that would be empty:

```markdown
## What's in the way
Up to 5 problems, worst first, each with the file paths that show it.

## Proposed structure
A tree of the result, one short comment per folder. Only the folders that matter.

## Changes
| Step | From | To | Why |
Grouped into steps that each leave the repo working.

## Risks and questions
Anything location-sensitive, anything outside the repo you couldn't check.

## Leaving alone
Things that look odd but should stay, and why.

## Baseline
Which checks you ran and their result.
```

Offer the smallest version that fixes the main problems. If a larger one is worth considering, name it in a sentence instead of folding it in. Deletions get their own list with the evidence for each, since they are the hardest to notice later.

Then ask for approval and stop. Reorganizing touches everyone's open branches and habits, so it is the user's decision even when the right answer looks obvious. Approval covers what the plan listed. If something new comes up midway, ask again.

### 5. Carry it out

- Start from a clean working tree. If there are uncommitted changes, ask what to do with them. Never stash or discard them yourself.
- Work on a new branch. Include commits in the plan so that approving it approves them. Don't push or open a pull request unless asked.
- Use `git mv`. Commit pure moves separately from content edits, because git recognizes a rename by similarity and loses the file's history when both happen in one commit. A move commit may not build on its own. If every commit must build, include only the path fixes with the moves.
- A rename that changes only letter case needs two steps on macOS and Windows (`git mv Foo tmp && git mv tmp foo`).
- One step at a time, in plan order. After each, fix references, then run the checks.
- Change structure only. If you find a bug, note it for the user. Mixing a behavior change into a large move makes it nearly impossible to review.
- Don't deploy, apply, restart or migrate anything as part of a reorganization.

After moving, look for what was missed:

```bash
python3 -I <skill>/scripts/repo_map.py refs <repo> --since <starting-commit>
python3 -I <skill>/scripts/repo_map.py survey <repo>    # "Local imports that do not resolve" should be no worse than before
```

Both match text, so judge each hit. Changelogs and historical notes should usually keep the old path.

### 6. Report

Say what changed, the check results before and after, anything the user must do outside the repo, and what you deliberately left. If a check couldn't run, say that plainly. Offer to record the conventions (below) if the repo has none.

## Keep it organized

**Where does this file go?** Look for its closest siblings and follow them. Then ask who uses it: one feature means inside that feature, several mean the shared area, and tooling means `scripts/`. Answer with one path and a one-line reason. If no location is a natural fit, say so, because that is the sign the structure needs a small change.

**Writing conventions down.** Add a short section to the file contributors and agents already read (CLAUDE.md or AGENTS.md if present, otherwise CONTRIBUTING or the README). Don't create a new document when one of those exists. Aim for under 30 lines:

- a map of the top-level folders, one line each
- rules for where new things go, phrased as "new X goes in Y"
- boundaries, meaning what must not import what
- anything that must not move, and why

Describe folders and rules rather than listing files, because file lists go stale within weeks.

**Enforcing.** A written rule drifts and a failing check doesn't. If the repo already has a linter, propose turning the one or two most important boundaries into lint rules (each stack reference names the tool). Adding a new tool is the user's call.
