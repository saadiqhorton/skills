# README and docs structure

## README sections

Order matters: a visitor decides in seconds whether the project is for them, so lead with what it is and how to start.

### Core (every project)
1. **Title** (H1) + one-sentence description of what it does and for whom
2. **Badges** (optional, only ones that are real and working: CI status, package version, license)
3. **Install / Getting started** — copy-pasteable commands, prerequisites with versions
4. **Usage** — the smallest working example first, then common cases
5. **Contributing** — one line linking to CONTRIBUTING.md (if it exists)
6. **License** — one line naming the license and linking to LICENSE

### By project type
| Type | Add |
|---|---|
| Library / package | API overview or link to API docs; supported language/runtime versions; import example |
| App / CLI | Commands and key flags (or `--help` output); configuration (env vars, config file); screenshot or GIF for GUIs |
| Web service / API | How to run locally; env vars; endpoints overview or link to API reference; deployment notes |
| Docs / content-only | What's here and how it's organized; how to suggest additions |
| Template / starter | What you get; how to use the template; what to rename/replace |

### Nice to have (bigger projects)
Features list, FAQ / troubleshooting, roadmap link, acknowledgements, a table of contents when the README is long (> ~5 sections or ~150 lines).

## When to split into /docs
Move content out of the README when it gets long (roughly > 300 lines) or covers distinct audiences. Keep the README as the front door: what, install, quick example, links. A common `docs/` layout:

```
docs/
├── getting-started.md
├── guides/            # task-oriented how-tos
├── reference/         # API, CLI, config — exhaustive and factual
└── explanation/       # concepts, architecture, design decisions
```
(This follows the Diátaxis split: tutorials, how-tos, reference, explanation.) If a docs-site generator is already in use, follow its conventions instead and keep the nav config in sync.

## Style
- Second person, present tense, active voice ("Run `npm install`").
- Code blocks are fenced with a language tag; shell commands without a `$` prompt so they copy cleanly (unless output is shown alongside).
- Every image has alt text. Prefer relative paths to images in the repo.
- Link to files with relative paths so links work on forks and branches.
- Spell product names and commands exactly as the code does.
