# Restructuring the code itself

Moving files changes where code lives. This changes how it is divided, so it carries more risk and needs better evidence.

## Find problems before designing fixes

List them all first, with file and line, and change nothing yet. Fixing problems one at a time as you meet them tends to add a special case per problem, while a full list often shows that several share one cause. Look for:

- **Hidden links**: code that must change together but doesn't show it. The same rule, constant or shape written in two places. Two files that keep appearing in the same commits.
- **Needless links**: code tied together that changes for different reasons. A module everyone imports for one function. Shared code that knows about a particular feature.
- **Excess**: wrappers that only forward, options nobody passes, interfaces with one implementation and no second in sight, dead code.
- **Special cases**: a branch for one customer or ID, a swallowed exception, a sleep, a retry, a skipped test. Each marks a place where the design didn't fit.

Then look for the few changes that remove the most items, and present those, each with the problems it resolves.

## Splitting a long file

Length is a reason to look, not a reason to split. Split when the file holds groups of functions that don't call each other, or that change for unrelated reasons.

1. List its definitions and which ones use which.
2. Find the clusters. Name each for its subject. If the only honest name is `part2` or `helpers`, it isn't a real cluster.
3. Move the cluster with the fewest ties to the rest first.
4. Decide whether the old path keeps working. For a published package, keep it re-exporting. For internal code, update the callers and delete it.

Leave together: generated files, long lists of data, one long but linear process, a class whose methods share state.

## Merging duplicates

Merge only when the copies must always agree. Two pieces of code that look alike today but belong to different features will diverge, and the merged version then grows flags. Diff the copies first. A small difference is either a bug in one of them or a real requirement, and the user needs to know which before you pick.

## Breaking a cycle

From most to least preferable:

1. Move the piece both sides need into a third module that depends on neither.
2. Pass the value or function in, instead of importing it.
3. Merge the modules, if they are really one thing.

Moving an import inside a function hides a cycle and doesn't remove it. Type-only imports (`import type`, `if TYPE_CHECKING`) are harmless at run time, so rank those low.

## Before deleting

Search for the name as text as well as by import. Check entry points, package scripts, CI, cron, framework auto-discovery, dynamic imports, and whether outside users can import it. Check the last commit that touched it. If any doubt remains, list it for the user instead of deleting.

## Tests

Structure changes should leave behavior alone, so tests that check behavior should pass unedited apart from import paths. If one needs its assertions changed, stop and look, because either behavior changed or the test was checking internals. If the code being split has no tests, propose adding a few around its public behavior first.
