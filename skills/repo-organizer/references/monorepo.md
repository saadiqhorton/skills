# Monorepos and mixed-language repos

## Is it one?

Several things deployed or released separately, or several languages, in one repo. A frontend and a backend side by side is the smallest version and needs no monorepo tooling: two folders and a clear root README will do.

## Layout

```
apps/       deployed things: web, api, worker
packages/   shared code and config, never deployed alone
infra/      deployment and provisioning, if it lives here
docs/  scripts/
```

- `apps/` depends on `packages/`, never the reverse, and apps don't import from each other.
- Keep it to one level below `apps/` and `packages/`. JavaScript workspace tools disagree about nested packages, and Turborepo doesn't support `packages/**`. If you need groups, list `packages/group/*` explicitly.
- Each app or package has its own manifest, tests and a few lines of README. The root holds only what concerns the whole repo.
- With two or three units, plain `web/` and `api/` at the root is clearer than `apps/web` and `apps/api`.
- Mixed languages: group by what a thing does, not by language. `python/` and `js/` folders split features down the middle.
- Different ecosystems keep their own workspace tools (pnpm, uv, Cargo, Go). A root `Makefile` or `justfile` gives everyone the same commands.

## When to make something a package

When two apps really use it today, or it needs its own release. One consumer means it belongs inside that app. Name packages for their content (`ui`, `billing-client`), not `shared` or `common`, which end up depended on by everything and rebuilt by every change.

Import another package by its name, never `../../packages/ui/src/button`. The path version skips its public surface and its declared dependencies.

## What breaks on a move

- workspace globs (`pnpm-workspace.yaml`, root `package.json`, `[tool.uv.workspace]`, `Cargo.toml`, `go.work`), then the lockfile, which needs a reinstall
- relative `extends` in tsconfig and ESLint, and TypeScript project `references`
- CI path filters. A wrong filter doesn't fail, it just stops running that job. Check these by hand.
- CODEOWNERS, Dependabot or Renovate directories, release tooling config
- Docker build contexts and `COPY`, especially builds that run from the repo root
- `replace` lines and module paths in Go
- hosting dashboards that store each project's root directory

Move one app or package at a time and run its checks before the next.

## Checks

Fresh install from the lockfile, then build, test and type check everything, not only what the tool considers affected. Confirm that the number of packages the workspace lists is the same as before, since a missed glob makes a package vanish quietly.

## Models to compare against

- `turborepo.dev`, "Structuring a repository"
- `vercel/turborepo`, `examples/basic`: the smallest complete example
