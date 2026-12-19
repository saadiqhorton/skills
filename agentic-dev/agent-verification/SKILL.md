---
name: agent-verification
description: Give a coding agent automated checks it can run itself so it catches its own mistakes — typecheck, lint, build, unit, integration, end-to-end, property-based tests, and formal specs for concurrency. Use when setting up a repo for agent-driven work, when an agent stops as soon as code "looks correct", when you cannot review every diff, when the agent wrote both the code and the test, or when tests pass but the bug still ships.
license: MIT
compatibility: Any coding agent (Claude Code, Codex, Cursor, OpenCode, Gemini). Node.js for the fast-check and Playwright examples, Python 3 for Hypothesis.
metadata:
  author: Saadiq Horton
  version: "1.0.0"
  tags: "testing, verification, agents, tdd, e2e, property-based-testing, tla-plus"
---

# Agent verification

The single most effective way to improve an agent's work is to give it a way to check that work. Without a check, the agent stops when the code looks right and you become the loop: find the bug, describe the bug, wait for another try. With a check, the agent reads the failure and retries before you are involved.

This decides how much you can hand off. One person can carefully review one diff at a time, not ten. With checks an agent can run, you can run many agents in parallel; without them, one or two.

## What a check must be

A check only helps when the agent can run and trust it on its own:

1. **One step** — no manual login, no starting a service by hand.
2. **Clear pass or fail** — the agent should not have to interpret the output.
3. **Useful failure** — says what was expected and what happened ("expected total $40, got $45"), not just "test failed".
4. **Deterministic** — a re-run does not turn red into green.
5. **Fast enough to run often** — a one-hour suite will only run once at the end.

Turn on type checkers, linters, and builds first: they already meet all five. They catch small mistakes, not whether the app works. That is what the rest of this skill is for.

## Workflow

### 1. Audit the checks the repo already has

Read `AGENTS.md` / `CLAUDE.md`, manifests (`package.json`, `pyproject.toml`, `Makefile`, ...), CI config, and test folders. For each check (typecheck, lint, format, build, unit, integration, e2e):

- Give the exact command and whether it currently passes.
- Score it against the five rules; name which rule it breaks.
- Note anything missing: no type check, no test script, flaky tests, tests skipped in CI.

Then make **one** command run everything an agent must pass (`npm test`, `make check`, `./scripts/check.sh`). If none exists, add one and record it in `AGENTS.md` with one line: "Before you finish, run `<command>`."

### 2. Fix the cheapest checks first

Enable typecheck, lint, and build in the one command. Do not ask the agent to "make the tests pass" while these are noisy — fix or disable each category deliberately, and record what is still missing.

### 3. End-to-end tests: the contract an agent cannot rewrite

An end-to-end test drives the app the way a user does (find product → add to cart → pay). Hand the agent this contract: **do not change the test; make it pass.** The agent can restructure the whole implementation and still has to satisfy the test, which makes it much harder to cheat on than unit tests written by the same agent.

1. List the critical user journeys and **have the user check the list**. Ask what they would want to be woken up for at night; those make the list. "Change avatar" does not. Add the ways each journey fails (payment declined, item out of stock).
2. Confirm the expected behaviour for each journey is right, not a bug.
3. Set up Playwright (or the repo's existing e2e tool). Make the **most complex journey first** (checkout), so login, seeded data, and third-party services are solved once; it becomes the pattern for the rest. Read that first test carefully.
4. Every test gets its own user and seeded data, starts from a known state, finds controls by their visible label (not CSS classes), waits for things to appear (never a fixed sleep), and runs against a local app, database and fakes.
5. Add the remaining journeys one at a time, one test per run.
6. After a test passes, break the feature on purpose and confirm the test fails. A test that has never failed proves nothing.
7. Keep multiple checkpoints (the total on the confirmation page **and** the order in history) so hardcoding one screen does not pass.
8. Treat flaky tests as bugs: fix the cause or delete the test. Agents cannot tell a flake from a real bug, and a suite people ignore is worse than none.

### 4. Unit and integration tests: stop the agent agreeing with itself

When the same agent writes the code and the test, it can get both wrong the same way. Example: "10% off orders over $100" becomes `total >= 100` plus a test that an order of exactly $100 gets the discount. The test passes and proves only what the agent assumed.

- **Give exact inputs and outputs**: "a $100 order costs $100; a $101 order costs $90.90". Nothing left to guess.
- **Test first, watch it fail.** If a new test never failed, it is not checking anything.
- **Reproduction before fix.** For every bug, first add a test that reproduces it and see it fail, then fix it; the test passing afterwards proves the fix did it.
- **Integration tests use real services** where possible — a real database in a container catches bad queries and missing constraints that a mock hides. Mock only what you cannot control (a payment provider), and prefer its test mode.
- **Never weaken a test to make it pass.** Deleting assertions, loosening an equality check, skipping a test, or editing an expected value is a change to the contract; ask the user.

### 5. Property-based tests: rules that must always hold

Instead of listing cases, write the rule and let the tool generate cases (fast-check for JS/TS, Hypothesis for Python). The agent cannot fit code to inputs it cannot see, and a failure is shrunk to the smallest example ("no items, 1-cent coupon").

Usual properties:

- **Round trip** — saving then loading returns the same thing.
- **Boundary** — a total is never negative; inventory is never negative.
- **Idempotence** — doing it twice equals doing it once (a webhook delivered twice has the same effect as once).
- **Consistency** — the fast implementation matches a simple, known-correct one.

A single property is easy to satisfy wrongly: a total that always returns 0 is never negative. Pair properties with a concrete expectation. Areas that pay off: pricing, permissions, parsing, dates.

### 6. Formal specs: only where timing matters

If several things touch the same state and getting it wrong is expensive — payments, locking, retries, queues, device sync — write the design as a TLA+ spec (or in TypeScript with TLA-ts: `npx tla <file>.ts`) and model-check it before building. A model checker tries every order of events; for example, a job whose claim expires while the first worker is still running, so the customer is billed twice. Regular tests rarely hit that.

- Translate the spec's rules back into property tests or assertions for the real code; the checker checks the design, not the implementation.
- Have the agent explain the spec in plain language for the user to confirm, then have it break the design on purpose and check the checker complains.

For most apps this is not worth it. Skip it when one process owns the state.

### 7. Protect the checks from the agent

Instructions in `AGENTS.md` can be skipped; make the protections mechanical where the harness allows:

- A hook or rule that stops the agent editing test files without asking, plus required human review on pull requests that touch the e2e folder. A hook only covers file-editing tools; a shell command can still edit a file, so the pull-request rule matters.
- Run the fast checks on every turn or commit, the full e2e suite in CI. Put the one command in CI as well.
- When reviewing test changes, check whether any assertion was removed, weakened, or skipped.

### 8. Record and report

Write down: the one command, what it runs, what passes, what is missing, which journeys are covered, and which tests the agent is forbidden to edit. Convert every "I tested this by hand" into a test case, once — then the agent and every future contributor knows it.

## What still needs a human

A passing suite says the expected flows work. It cannot say whether the feature is worth building, whether the UI is right, whether the code will be maintainable, or whether it is safe. Those calls stay with the user, along with choosing which journeys and properties matter.
