# repo-organizer

An [Agent Skills](https://agentskills.io/specification) skill that organizes a code repository: folder structure, file placement, naming, and how the code itself is divided up. It surveys the repo, proposes a structure with reasons, waits for your approval, then moves files on a branch and fixes the references.

It prefers what the framework requires, then what the repo already does, over any ideal layout. "Leave this alone" is a valid result.

## Install

```bash
# Project-local (default) → ./<agent>/skills/
npx skills add saadiqhorton/skills@repo-organizer

# Global → ~/<agent>/skills/
npx skills add saadiqhorton/skills@repo-organizer -g
```

## Use

| Job | Example |
|---|---|
| Reorganize | "this repo is a mess, clean up the folders" |
| Restructure code | "split this 1,500-line file", "break these circular imports" |
| Keep it organized | "where should this file go?", "write down our layout conventions" |

It doesn't set up new projects, doesn't push unless you ask, and never deploys or applies anything. Detailed guidance covers JavaScript/TypeScript, Python, monorepos, and infrastructure or homelab repos, including moves that can detach Docker volumes or delete live Kubernetes resources.

### Script

Read-only, standard-library Python 3.8+. Git is needed for change history and `--since`.

```bash
python3 -I <skill-dir>/scripts/repo_map.py survey <repo>                  # clutter, cycles, co-change, risky files
python3 -I <skill-dir>/scripts/repo_map.py refs <repo> --moves moves.tsv  # what a planned move would break
python3 -I <skill-dir>/scripts/repo_map.py refs <repo> --since <commit>   # references still pointing at old paths
```

`moves.tsv` has one `old/path<TAB>new/path` per line. The script matches text, so check each hit. It can't see paths built at run time or anything outside the repo.

## Contents

- `SKILL.md` — jobs, workflow (survey → decide → check → plan → carry out → report), plan template
- `references/code-structure.md` — splitting files, merging duplicates, breaking cycles, deleting safely
- `references/javascript.md`, `python.md`, `monorepo.md`, `infrastructure.md` — layouts, what breaks on a move, and checks per stack
- `scripts/repo_map.py` — the survey and reference checker
- `scripts/tests/run.py` — tests for the script
- `LICENSE` — MIT

## License

MIT. Use freely.
