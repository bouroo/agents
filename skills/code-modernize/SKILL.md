---
name: code-modernize
description: >-
  Use when writing or modernizing code to a language's current idioms and best practices —
  "modernize this", "write this idiomatically", "is this the modern way", "use the latest <lang>
  features", "upgrade the language target", "run go fix / ruff / clippy / clang-tidy / rubocop /
  rector / OpenRewrite / dotnet format", an old-style pattern, or a deprecation warning.
  Auto-discovers the target version and current idiom catalog from the project's toolchain and
  release notes — never version-pinned, so it stays fresh across releases. Complements swe
  (general craft). Not for structural refactors or behavior-changing features (→ refactor
  skill). Use it even when the old-style pattern only shows up after reading the file.
metadata:
  invocation: dual
  auto_scope: lite
---

# Write and Modernize to Current Idioms

The toolchain owns the catalog; this skill owns only the procedure. Never hardcode or recall rule lists, version tables, or before/after pairs — they rot every release. Discover the target and the current idiom catalog live from the project's manifest, toolchain, and release notes (§1). That delegation is what keeps this skill fresh. It serves two jobs: writing new code to the language's current best practice (§2), and modernizing existing code (§3–§7).

## Invocation — lite on trigger, full on request

**Two paths.** On its own trigger this skill runs in lite scope: the smallest safe subset of its work — no behavior-changing action, no scope wider than the trigger implies, no check that mutates the repo or reaches outside it, no options question. Invoked by name it runs at full scope, after confirming its options.

| Option | Values | Lite (auto) | Full (manual) |
| --- | --- | --- | --- |
| Mode | inline — the file or feature in scope · a full sweep | inline | a full sweep |
| Languages | the ecosystems to touch | the ecosystem of the file in scope | every ecosystem the project declares |
| Fix class | safe only · safe and unsafe, reviewed | safe only | safe and unsafe, reviewed |
| Target version | keep the declared target · propose a bump | keep the declared target | propose a bump, with approval |

- Auto path — the skill fires on its trigger: run the lite column, silently. Never ask, never widen scope, never take a full-scope value.
- Manual path — the user invoked this skill by name: ask once before doing anything, one message listing each option's values with the full-scope value marked recommended. Skip any option the request or the repo already answers.
- After the answer, restate the chosen options in one line and run the full path.

## 1. Establish the target, then route

Read the language-version directive from the project's manifest and the installed toolchain version. Fixers are gated by that target — at an old target the newer-idiom fixers never fire. Bumping the target is behavior-relevant: get approval, and first read the release notes' deprecation, removed-API, and compatibility sections.

| Target | Version source | Fixer | Read when |
| --- | --- | --- | --- |
| Go | `go` directive in go.mod/go.work | `go fix` | `references/go.md` — Go module |
| Python | requires-python / ruff target-version | `ruff` (UP rules) | `references/python.md` — Python project |
| JS/TS | tsconfig target, engines, framework version | `eslint --fix`, codemods | `references/js-ts.md` — JS/TS project |
| Rust | edition + rust-version in Cargo.toml | `cargo fix`, `cargo clippy --fix` | `references/rust.md` — Cargo project |
| C/C++ | `-std` in build flags | `clang-tidy` modernize-* | `references/cpp.md` — C/C++ with a compile database |
| Java/JVM | compiler release / Gradle toolchain | OpenRewrite | `references/jvm.md` — Maven/Gradle project |
| C#/.NET | TargetFramework / LangVersion | `dotnet format` | `references/dotnet.md` — .NET project |
| Ruby | TargetRubyVersion / .ruby-version | `rubocop -a` | `references/ruby.md` — Ruby project |
| PHP | require.php in composer.json | `rector` | `references/php.md` — Composer project |

Language not listed: the procedure still holds. Find the ecosystem's official modernization fixer or autofixing linter, prefer the tool the project already configures, and fall back to the manual pass (§6) when no fixer exists. Never invent a tool or flag from recall — open its help.

## 2. Write modern from the start

When authoring new code, write to the target's current idioms directly — don't write old-style and fix it later.

- Discover the ceiling and catalog first (§1); prefer the stdlib/built-in the target already provides over a new dependency or a hand-rolled pattern.
- Validate the new code with the same ecosystem fixer/linter in check/diff mode, then run the project's build/lint/test gates — the catalog that modernizes old code also flags old-style new code.
- Respect the ceiling: a construct newer than the declared target is a break, not an improvement. If a better idiom needs a target bump, note it as an approval-gated opportunity (§1); never silently exceed the target.

## 3. Modes (modernizing existing code)

- **Inline** (developer is working on something else): modernize only the file or feature in scope. Note other opportunities with their benefit and let the developer schedule them — a broad sweep buries their change under unreviewable churn.
- **Full sweep** (explicit request, CI, or after a toolchain upgrade — the recommended cadence): whole project, from a clean git state or an isolated worktree, so the diff contains only tool edits.

## 4. Run the fixers

- Preview first where the ecosystem has a diff/dry-run mode (the reference names it); otherwise run from a clean tree and review `git diff` before committing. Read the preview before applying.
- Safe fixes only by default. Unsafe fixes can change behavior or drop comments — they are behavior-relevant: state the `INTENT:` line, review the diff, get approval. Never bulk-apply unsafe fixes unattended.
- Re-run until a fixed point — one fix can enable another; twice is usually enough. Conflicting-fix warnings also mean re-run.
- One run analyzes one build configuration. Repeat for each GOOS/GOARCH, build-tag, feature-flag, or target-framework variant the project ships.
- Generated files are skipped by design — fix the generator, not its output.
- Split the review burden by rule family/analyzer when the diff is large; the reference names the suppression knobs.
- Incremental beats big-bang on a legacy codebase: raise the target one level/version at a time, review a small diff, merge, repeat (Rector levels, OpenRewrite per-LTS recipes, ESLint rule-by-rule).

```markdown
- [ ] Target and fixer confirmed from the manifest, not from recall
- [ ] Preview or clean-tree diff read before applying
- [ ] One run per build configuration
- [ ] Fixers re-run to a fixed point
- [ ] Build, lint, and tests green after the sweep
- [ ] Diff reviewed for lost comments, orphaned helpers, and residue
```

## 5. Verify

- Run the project's own build + lint + test commands. A fixer's output is not proof of correctness.
- Read the diff for lost comments (a loop replaced by a call discards the comments inside it — restore the ones that carry intent), orphaned helpers (delete now-unused ones unless stable published API), and redundant residue left by interacting fixes.
- Behavior must be unchanged. A safe fix that changes behavior is a tool bug — revert that hunk and report it upstream. An unsafe fix that changes behavior was applied without review — revert and redo with approval.

## 6. Manual pass — what no fixer covers

A fixer reporting nothing does not mean the code is modern: coverage is partial and curated. Some rewrites are deliberately excluded because they can change behavior — never hand-apply an excluded rewrite.

- Fetch the target version's release notes and walk deprecations the tool has no fixer for: stdlib absorbing popular third-party packages, removed APIs, crypto/security migrations.
- Judgment-call migrations (third-party logger swap, JSON library semantics, dependency/framework major upgrades) are behavior-relevant: state the `INTENT:` line, verify against real payloads and tests, get approval — not a mechanical sweep.
- An abstraction with one implementation, a wrapper that only passes calls through, or a factory with one product is a deletion, not a migration target.
- Renames and deprecated-API replacements go through language-aware tooling (LSP rename, codemods), not grep/sed sweeps that miss call sites.
- Prioritize: safety and correctness (deprecated crypto, path traversal, loop-variable capture) → readability (modern syntax, stdlib helpers) → gradual (logging, iterators, tooling).

## 7. Report

Hand over the diff plus evidence (commands and their output), opportunities noted but not applied, and every skipped step named.

```markdown
## Modernization report
Target: [language + where version came from]
Fixers run: [command] -> [exit code]
Diff: [files changed, rules applied]
Behavior: [unchanged - evidence]
Opportunities noted, not applied: [item + benefit]
Skipped: [step + why]
```

## Gotchas

- A fixer that reports nothing does not mean the code is modern — coverage is partial and curated, and some rewrites are excluded precisely because they can change behavior.
- At an old declared target the newer-idiom fixers never fire; reading the version source first is what tells you whether anything would change.
- A safe fix that changes behavior is a tool bug: revert that hunk and report it upstream, rather than working around it.
- A fixer run over generated code edits output nobody reads — fix the generator instead.
- One fixer run covers one build configuration; a project shipping several GOOS/GOARCH or framework variants needs a run each.
