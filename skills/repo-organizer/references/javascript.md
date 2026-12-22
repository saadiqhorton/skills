# JavaScript and TypeScript

## Contents
Fixed by the framework / Choosing a layout / Rules worth keeping / What breaks on a move / Checks / Models to compare against

## Fixed by the framework

- **Next.js**: `app/` and `pages/` folder names are URLs, so moving a route folder changes the public address. To group routes without changing URLs, use `(group)` folders. `_folder` opts a folder out of routing. Helpers may sit beside a route, since only `page` and `route` files are served. Either everything is under `src/` or nothing is: `app` must be in one place. `public/`, `package.json`, `next.config.*`, `tsconfig.json` and `.env*` stay at the project root.
- **SvelteKit, Remix / React Router, Nuxt, Astro, TanStack Router**: also route by file or by a route config. Check the project's version and its docs before touching route folders.
- **Vite, plain Node**: nothing is fixed apart from the entry in config.

## Choosing a layout

**Small (roughly under 30 source files):** by type is fine.
```
src/  components/  hooks/  lib/  main.tsx
```

**Growing, with recognizable features:** by feature.
```
src/
  app/          routes, providers, wiring
  features/
    orders/     its components, hooks, API calls, types, tests
    billing/
  components/   used by several features
  lib/          configured clients, generic helpers
```
Inside a feature, make subfolders only when it has enough files to need them.

**Next.js:** pick one of these and use it throughout: routes thin in `app/` with code in `features/`, or feature code beside its route in `_components` and `_lib`. The second suits apps where each feature belongs to one route.

**Node service:** by domain, with route, logic and data access for a domain side by side. Large top-level `controllers/`, `services/` and `models/` folders make one change touch three places.

## Rules worth keeping

- Imports go shared -> features -> app. Features don't import each other. Combine them in the app layer.
- Avoid adding `index.ts` files that only re-export. They slow dev servers, can defeat tree shaking and cause cycles. A package's public entry point is the exception.
- One alias (`@/`) for the source root. Relative imports within a feature.
- Follow the file-name casing already dominant.
- Tests: follow the repo. If there is no pattern, put unit tests beside the code and end-to-end tests in `e2e/` or `tests/`.

Enforce with ESLint `import/no-restricted-paths` or `no-restricted-imports`, or the project's existing equivalent.

## What breaks on a move

Compilers catch ordinary imports. They don't catch:

- `jest.mock("...")` / `vi.mock("...")` strings, dynamic `import()` with a built path, `require.context`, `import.meta.glob`
- aliases kept in more than one place: tsconfig, bundler config, Jest or Vitest config, Storybook
- globs: Tailwind `content` / `@source`, Storybook `stories`, ESLint overrides, codegen, tsconfig `include`, coverage. A glob that matches nothing usually fails silently, for example as missing styles in production.
- `package.json`: `main`, `exports`, `bin`, `files`, `scripts`, `sideEffects`
- hosting settings outside the repo (root directory, output directory)
- snapshots, whose files must move with their tests
- `components.json` for shadcn/ui, which decides where new components are generated

## Checks

Type check, lint, tests, and a production build. The build matters because globs and route errors only show up there. Compare the list of routes the build prints before and after.

## Models to compare against

- `alan2207/bulletproof-react`: feature folders with one-way imports
- `vercel/commerce`: a small Next.js app that stays simple, by area and not by feature
- `nextjs.org/docs/app/getting-started/project-structure`: official conventions
