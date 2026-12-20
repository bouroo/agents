---
name: swe
description: >-
  Use when writing, implementing, reviewing, or refactoring code in any language — craft best
  practices for clarity, naming, errors, trust boundaries, security, resources, concurrency,
  tests, idiom currency, and unslopping AI-generated code, text, and UI (headless behaviors,
  accessibility, ui-sdk). Auto-executes on any code you write, change, review, or refactor —
  applies silently, never asks; the project's own conventions and linters win on conflict. Craft
  knowledge, not a workflow stage (plan-first/verification/review/refactor own those).
metadata:
  invocation: auto
  auto_scope: full
---

# Software Engineering Craft

Cross-language principles for code an agent would otherwise get wrong. Formatting belongs to the project's formatter and linters; this skill owns the judgment they cannot. The project's declared ceiling and prevailing idiom win over any rule here — a construct newer than the ceiling is a break, not an improvement.

**Auto-execute.** This skill carries craft judgment, not a procedure with choices: apply it silently to every code change and never interrupt to ask. Its only gate is the project's own formatter, linter, type-check, and tests.

## 1. Fit the project

- Match the declared ceiling (manifests, engine/target directives, toolchain, CI matrix) and what neighbouring code does; read the project before importing a fresher idiom.
- Keep idioms current within that ceiling: replace deprecated APIs and outdated patterns with their modern equivalents, grounded in the language/framework's official release notes, never memory. Run the ecosystem's fixer in diff first; do renames through language-aware tooling (LSP rename, codemod), not grep/sed sweeps that miss call sites.
- Don't abstract before the pattern is stable.
- Take the first option that fully works:
  1. Does it need to exist? Name the flag, option, or flexibility nobody asked for in one line instead of building it.
  2. Does this codebase already have it? Use the helper, component, service, or pattern the way the surrounding code uses it.
  3. Does the stdlib or the platform have it?
  4. Is it already in an installed dependency? Never add one for a few lines.
  5. Is it one line a reader gets at a glance?
  6. Otherwise the minimum that works.
- Be minimal about the solution, never about the change: finish every part the change reaches — callers, tests, fixtures, config, exports, docs — and name what you deliberately left out.
- Never cut these to save lines: validation at a trust boundary, error handling that prevents data loss, security, accessibility, the calibration real hardware needs, and anything the user asked for.
- Between options of equal size, take the one that is correct on edge cases.

## 2. Clarity over cleverness

- Handle errors and edge cases first with early return; keep the happy path flat; drop `else` after a branch that returns.
- Extract complex conditions into named booleans; prefer a switch over an if-else chain comparing one variable.
- Functions short and focused, one job, ≤4 parameters — beyond that group inputs into an options struct rather than wrapping lines.
- Name length matches scope; no stutter (the package/type context is already present at the call site); one consistent name per concept; booleans read as questions (`is`/`has`/`can`). No `util`/`helper` grab-bags.
- Types are always valid: a useful zero value, or a validating constructor when none exists; an enum's zero means invalid/unset with an explicit sentinel. Named constants, never magic literals.
- Follow the language's casing and visibility convention; comments explain why, not what; delete stale comments rather than port them — a comment enforces nothing, so guidance a check can carry belongs in a lint diagnostic that names the problem.
- Prefer APIs that make misuse unexpressible: a construct that takes nuance to use well gets a narrow wrapper or a lint ban in product code, not prose explaining the nuance.

## 3. Unslop AI-generated output

Strip the tells of machine-generated code and text; preserve meaning and match the project's voice.

- Code: delete comments that restate the code, boilerplate "for later", wrappers/factories/config with a single caller, and generic names — prefer deletion over addition.
- Workarounds: a quick fix with a justifying comment reads as the established pattern, and each copy makes the next copy more likely — fix the cause and delete the siblings rather than leave an annotated hack.
- Shortcuts: a deliberate deferral carries its limit in the code — `shortcut: <ceiling>, <when to upgrade>`. Without that line it is an untracked shortcut, and the next agent copies it as the pattern.
- Read `references/shortcut-ledger.md` when the task is to find, list, or audit the deliberate shortcuts left in a repo: it carries the scan command, the row format, and the rot flag.
- Unrequested markdown: a doc invented to justify a decision, or a one-off correction written down as a permanent rule, is slop; delete it or turn it into a check.
- Words: cut AI vocabulary (additionally, crucial, delve, enhance, foster, landscape, pivotal, showcase, testament, underscore, vibrant) and abstract metaphor nouns (substrate, nexus, scaffolding, paradigm, flywheel); say "use", not "utilize"/"leverage"; name the mechanism or the number, not how it feels.
- Text: no trailing "-ing" filler ("ensuring…"), vague attribution, "not just X but Y", forced triples, generic conclusions, praise/chatbot openers, or decorative emojis; at most one hedge, active voice, one idea per sentence, plain words.
- UI: AI-looking screens (purple gradients, glows, emoji labels, shouty copy, uneven spacing) get a direction drawn from the product, then fixed pass by pass — spacing, color, icons, copy, type, layout.
- UI behavior: a `div` with `role="listbox"` and no keyboard handling is slop even when it looks right. Compose the project's installed component/behavior library instead of hand-rolling ARIA; with none installed and real interaction to build, [ui-sdk](https://ui-sdk.dev) supplies unstyled behaviors — focus, roving keys, popups, selection, drag — and the ARIA they need, for React, Vue, Svelte, Solid, Angular and web components. It is pre-1.0 and needs a current framework (React 19+, Vue 3.5+, Svelte 5.33+): check the ceiling first, and never add it beside a component library the project already uses.
- With ui-sdk installed: read `node_modules/@ui-sdk/<framework>/docs/llms.txt` — it matches the installed version — then only the pages the task needs, never `dist/*.js` or the whole docs folder; `node_modules/@ui-sdk/core/skills/ui-sdk/SKILL.md` carries its build workflow. Style through `data-slot` and state attributes (`data-open`, `data-checked`) and the `--ui-*` tokens of `@ui-sdk/core/web.css`, never inline styles for state.
- UI proof: name every control; text contrast 4.5:1, control edges/focus rings/state fills 3:1, measured in a real browser — jsdom cannot see color. Exercise the keyboard path (Tab in, arrows, Enter, Escape, focus restored on close) with the framework's testing library, plus `checkPattern` from `@ui-sdk/core/testing` for a primitive you built.
- A sentence that could appear unchanged in another project's docs is slop; cut it.

## 4. Errors

- Check every returned error; never swallow or discard it.
- Wrap with context at each layer and preserve the cause chain for programmatic inspection (`Is`/`As`-style), not string matching.
- Handle once: an error is logged OR returned, never both — duplicate handling clutters aggregation.
- Expected conditions are returned errors or sentinels; reserve panic/throw for truly unrecoverable bugs, not control flow.
- Translate internal errors into user-safe messages; log technical detail server-side; never leak secrets, stack traces, or PII to users or logs.
- Log only actionable errors, in structured machine-readable form; request-scoped troubleshooting belongs to tracing and performance data to metrics — not log spam.

## 5. Trust boundaries and security

- Validate all untrusted input where it crosses a trust boundary; internal code trusts that boundary, so defending it protects everything downstream.
- Parameterized queries; pass command arguments separately, never shell-concatenate; escape output for its context (HTML/JS/URL).
- Scope untrusted file paths to an allowed root; never trust client headers for identity or authorization — check permissions server-side on every handler.
- Vetted crypto only, never roll your own: crypto-random for tokens/secrets, constant-time comparison for secrets, authenticated encryption (AEAD), slow memory-hard hashing for passwords.
- Secrets come from env/secret managers, never hardcoded; fail closed on crypto/auth errors.
- Run with the minimal permissions needed — never require root/admin; don't assume `$HOME`, a writable disk, or any specific OS layout exists.
- Before flagging, trace the data flow: upstream protection adjusts severity, never dismisses a finding; document any downgrade inline so it is reviewable and not re-flagged.

## 6. Resources and resilience

- Acquire, then schedule release immediately (`defer`/`finally`/`using`/context manager); report close/flush errors when durability matters.
- Timeout every external call; limit everything (pool sizes, queue depths, buffers); retry with backoff and a cancellation check between attempts.
- Size a connection pool to what the dependency can serve, not to what it defaults to — open, idle, and lifetime are tunables, and the defaults rarely fit production.
- Stream large data; never load an unbounded set into memory.
- Avoid implicit global state and init-time side effects; use explicit constructors and inject dependencies so code is testable. Create your own configured instances of framework clients/routers — shared defaults can be invisibly mutated by any imported package.
- Keep the entrypoint thin: it alone reads flags/env/args, wires config, and handles exit; core logic takes explicit inputs and returns data or errors — never prints, exits, or reads the environment deep in the call tree.

## 7. Concurrency

- Every concurrent task needs an owner, a stop signal, and a way to wait — no fire-and-forget.
- More concurrency is not more speed: past a point, coordination overhead and contention make a program slower while it looks busier. Add workers only against a measurement.
- Prefer ownership transfer (message passing) over shared mutable state; protect shared state with the right primitive; send copies, not shared references.
- Propagate cancellation and wait on the done signal; bound spawning rather than growing unbounded. Confine tasks to the scope that spawned them — they finish before the enclosing function returns; on first failure, cancel siblings and surface that error.
- For read-heavy, write-light shared state (config, routing tables), publish immutable snapshots — deep-copied at construction, including nested maps/slices — and swap the reference atomically; readers need no locks.
- Pass the narrowest capability: a send-only or receive-only channel, a read-only view — not the full mutable handle.
- Add concurrency only with measured need; run race detection in CI and detect task/goroutine leaks in tests.

## 8. Tests

- Assert observable behavior and public contracts, not implementation details — coupling to internals turns every refactor into a test rewrite.
- Table-driven with named cases; test names read as sentences stating the behavior. Writing the test dogfoods the API — awkward setup or naming is a design signal, not a test problem. Independent of execution order; parallelize independent tests.
- Mock interfaces at the consumer, not concrete types; keep unit tests fast, isolated, deterministic; separate integration tests behind a tag/marker.
- Cover error and edge paths, not just the happy path; coverage is a gap finder, not a target.
- One test is enough where the logic needs one: a new branch, loop, parser, money, security, or data write leaves a small test that fails when it breaks. A trivial change needs none.

## 9. Performance, only where measured

Apply these only after a profile or benchmark names the hot path; on unpredictable sizes or unmeasured code they are premature. The evidence workflow that produces the measurement lives in the `refactor` skill; read `references/performance.md` for the technique catalog it applies to.

- Preallocate collections when the final size is known or estimable; reuse buffers in loops instead of reallocating — fewer allocations, less GC pressure, predictable latency.
- Batch or buffer expensive per-item calls (syscalls, RPCs, DB writes) to amortize fixed cost; bound batches by size and time, flush on shutdown — an unflushed batch is lost data. Skip batching when per-item latency or immediate durability is the requirement.
- Benchmark before and after; a change without a measured delta is a guess.
- One allocation is not a defect and one profile hit is not a rewrite: work the paths the profile flagged, not every allocation, and keep readable code unless the measurement says otherwise.

## 10. Leave it green

- Run the project's gates after each change — formatter, linter, type-check, build, tests; a clean diff that fails the build is not done. Performance work only on a measured hot path, after correctness is proven.
- A recurring correction becomes a deterministic check — API redesign, lint rule, type, or test — before it becomes a prose rule; prose is the weakest enforcement layer.
- Report pattern → change with the command and output that prove it, and `OWED:` noted-but-unapplied opportunities. Record explicitly declined suggestions so they are not re-raised.

## Gotchas

- A zero value that quietly means "unset" hides the bug it causes; a validating constructor says so at the boundary.
- A `finally` that swallows the error replaces the real failure with a generic one — log and re-raise, or let it propagate.
- `defer`/`using` inside a loop releases at function exit, not at the end of the iteration.
- Framework clients and routers built from shared defaults get mutated invisibly by any importing package; construct your own.
- A `role="listbox"` div with no keyboard handling is broken, not merely unstyled.
- A comment enforces nothing; guidance a check can carry belongs in a lint diagnostic that names the problem.
