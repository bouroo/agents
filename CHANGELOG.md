# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

The current line is carried in full; closed lines are retired below, one line
each. The full history lives in git tags and log (`v1.0.0` through `v3.11.0`,
and `git show v8.0.0-beta.10:CHANGELOG.md` for the retired detail).

## [9.7.0-beta.1] - 2026-12-23

The security pass gets a standard to check against, and the two skills that
touch a trust boundary speak the same ids.

- **`review` gains an OWASP ASVS checklist.** `skills/review/references/security.md`
  maps a diff to the chapters it touches, lists the checks that matter with the
  requirement id each one cites, and turns the standard's verification levels
  into severities: an L1 breach is MUST FIX, an L2 breach is MUST FIX only when
  the application targets L2, an L3 breach only when it targets L3. A security
  finding now names the requirement it breaks — `ASVS V1.2.4` — so a reader can
  check it against the standard instead of taking the reviewer's word. The
  checklist follows the latest ASVS release: the ids come from the newest stable
  one, and the file points at the release page so a newer standard needs a
  refresh, not a rewrite.
- **`verification` and `plan-first` use the same ids.** A security finding in a
  verification report names what the code must satisfy, mapped to the
  requirement, not the scanner's rule id; a plan that crosses a trust boundary
  names the requirements it must satisfy and carries each as a done-when item
  with its own check.
- **Evals carry the new behavior.** `review`, `verification`, and `plan-first`
  each gain a case that fails when the requirement is not named.

## Retired detail (9.0.0 – 9.6.1)

Detailed release notes are retired; the full text lives in git history
(`git show v9.6.1:CHANGELOG.md` 9.0.0 through 9.6.1).
One line each, newest first:

- [9.6.1] - 2026-12-20 — two skills renamed so they no longer collide with the names host harnesses already ship: `plan` is now `plan-first` and `verify` is now `verification`, checked against the Claude Code bundled skills and builtin commands, the Codex curated set, the Kilo builtins, and the Cursor, omp, hermes, and openclaw skill directories; every reference follows the rename — frontmatter names, both evals files per skill, cross-references, the skill-creation validator and its self-check, the AGENTS.md index, the README, and all six host manifests; the changelog file is back, with the current line in full and the closed lines retired to one line each.

- [9.6.0-beta.6] - 2026-12-20 — every skill ships the queries that test its trigger, and the trigger is measured instead of assumed: `evals/trigger_queries.json` (should-trigger and should-not-trigger, train and validation split), `evals/evals.json` (prompt, expected output, assertions), and `skill-creation` gains a validator, a trigger evaluator, an eval aggregator, and a self-check. The sweep fell from about four hours to eighteen minutes through four measured levers: a 4-turn budget, one flat run pool, a shared wall-clock budget split fairly, and a seeded scratch repo per skill.
- [9.6.0-beta.5] - 2026-12-19 — every reference file under `skills/` names its load condition in the title, so the agent knows whether it applies before opening the file; the six `refactor` structure references and `structure.md` follow the pattern the sibling references already used.
- [9.6.0-beta.4] - 2026-12-19 — `swe/references/shortcut-ledger.md` harvests the `shortcut:` markers a repo carries into one ledger, with the scan command, the row format, the no-trigger flag, and the `git blame` owner lookup; `verify/references/measured-impact.md` carries what a measurement needs before a figure may be stated, and a published benchmark from another repo is never restated as this repo's result.
- [9.6.0-beta.3] - 2026-12-19 — upstream-derived skill patterns: `swe` gains the smallest-complete-change ladder and the `shortcut: <ceiling>, <when to upgrade>` marker for a deliberate deferral; `review` reorders its rubric by what hurts first and every finding carries a concrete failing case, a location, and the smallest resolution; `verify` gains the honesty boundary that a savings claim without a measured baseline is never printed.
- [9.6.0-beta.2] - 2026-12-16 — `refactor` owns the measurement ladder, from telemetry to the CPU, memory, wait, and live-snapshot profiles, an execution trace, a benchmark, and a load test, with the instrument matched to the symptom; `swe` carries the technique catalog the measured hot path gets fixed with (allocations and escape analysis, data layout and padding, concurrency, I/O and database work) and the trade gate.
- [9.6.0-beta.1] - 2026-12-14 — the skill invocation contract: `swe` applies automatically and silently on any code work, the other six run in lite scope on their trigger and confirm their options when invoked by name at full scope; output templates for the plan artifact, the verify stage report, the refactor verdict, and the code-modernize report, plus a code-modernize sweep checklist and gotchas sections.
- [9.5.0] - 2026-12-08 — the `refactor` skill gains two behavior-frozen tracks beyond code shape: the speed path (profile the real workload, prove equivalence by replaying recorded calls, freeze the public surface, swap reversibly, and report the delta against the noise band) and the structure path (one dependency direction, the project's existing layout variant kept, and the layering made executable by a gate that parses the import graph).
- [9.4.1] - 2026-12-05 — skill refinements across six skills: the enforcement hierarchy (an API change that makes the mistake unexpressible, then a lint/type/test check, then a skill line), workaround hygiene (an annotated quick fix reads as the pattern to copy), and verification parity (checks green on the wrong feature is a known fraud; drive the real app for user-facing changes).
- [9.4.0] - 2026-12-05 — `code-modernize` generalizes `golang-modernize` into a multi-language skill, so modernizing code in any popular language means running the ecosystem's own fixers.
- [9.3.0] - 2026-12-04 — the `golang-modernize` skill, where the toolchain owns the catalog (release notes, `go fix help`) instead of a hardcoded version table that rots each release; commands verified live against go1.27.4.
- [9.2.5] - 2026-12-02 — `swe` §3 unslops UI behavior, not just looks: a hand-rolled `role=listbox` without keyboard handling is slop; compose the installed behavior library, or ui-sdk when the project has none, gated on the project ceiling and its pre-1.0 framework floors.
- [9.2.4] - 2026-12-01 — AGENTS.md §0 states spec-first ordering (a behavior correction updates the spec then the code, a behavior-preserving change updates the code then syncs the spec) and the `plan` skill carries it.
- [9.2.3] - 2026-12-01 — the README gains methodology and architecture Mermaid flowcharts: the four-gate request loop and the single-source-of-truth install fan-out made explicit.
- [9.2.2] - 2026-11-30 — the `swe` skill gains language-agnostic craft rules distilled from the JetBrains Go effectiveness commandments and goperf.dev performance patterns: always-valid types, thin entrypoints, framework-default avoidance, structured-concurrency confinement, immutable snapshot sharing, observability separation, and a measured-only performance section.
- [9.2.1] - 2026-11-28 — §5 memory discipline is scoped to the user-level file: cross-project rules there, project-specific facts in the project's instruction file.
- [9.2.0] - 2026-11-28 — the installer links the whole `skills/` directory, with a per-skill fallback for hosts whose `skills/` holds foreign entries, so a new skill ships with a `git pull` and nothing is shadowed.
- [9.1.0] - 2026-11-28 — the `swe` skill: craft best practices for writing, reviewing, and refactoring code in any language, and unslopping AI-generated output, registered across all host manifests.
- [9.0.1] - 2026-11-28 — the blank lines between AGENTS.md bullets are collapsed (146 to 94 lines), content unchanged.
- [9.0.0] - 2026-11-28 — the stable cut of 9.0.0: the shared setup rebuilt from scratch as a lean, agnostic method, one entry point plus five on-demand skills, with the install layer preserved.
