---
name: refactor
description: >-
  Use to restructure correct-but-unclear, unsafe, or slow code without changing observable
  behavior — "refactor this", "clean this up", "this is too slow", "speed this up without
  breaking the API", "this belongs in another layer", "find the bottleneck". Three tracks:
  shape, a measured hot path, and the layer the code belongs in. Behavior stays frozen, the
  public surface stays frozen, and performance work waits for a measurement. Use it even when
  the mess or the slow path only shows up after reading the code. Not for new features or
  behavior-changing fixes.
metadata:
  invocation: dual
  auto_scope: lite
---

# Refactor Without Behavior Change

Restructure code while observable behavior stays frozen. Measure before and after, keep only what the data supports, and do performance work only after correctness is proven.

Three tracks, one spine: **shape** (how the code is put together), **speed** (a measured hot path), and **structure** (where the code sits in the layers). The spine is shared; the speed and structure tracks add their own gates.

## Invocation — lite on trigger, full on request

**Two paths.** On its own trigger this skill runs in lite scope: the smallest safe subset of its work — no behavior-changing action, no scope wider than the trigger implies, no check that mutates the repo or reaches outside it, no options question. Invoked by name it runs at full scope, after confirming its options.

| Option | Values | Lite (auto) | Full (manual) |
| --- | --- | --- | --- |
| Track | shape · speed · structure | shape | the track the request names |
| Target | the files or symbols in scope | the code the request names | every caller of a moved symbol |
| Boundary | one module · a package or service | one module | a package or service |
| Baseline | the existing tests · a recorded call corpus | the existing tests | a recorded call corpus on the speed track |

- Auto path — the skill fires on its trigger: run the lite column, silently. Never ask, never widen scope, never take a full-scope value.
- Manual path — the user invoked this skill by name: ask once before doing anything, one message listing each option's values with the full-scope value marked recommended. Skip any option the request or the repo already answers.
- After the answer, restate the chosen options in one line and run the full path.

## 1. Analyze

- Map the target, its dependencies, and its call sites in one read pass.
- Name the smell, not the symptom: duplication consolidates to one owner, mixed responsibilities split along reasons to change, dead weight deletes.
- Split by job, never by line count, and never into helpers that exist only to make a function shorter.
- The codebase is the next agent's memory: a workaround or deprecated path left in place reads as the pattern to copy — deleting it is part of the refactor, not optional cleanup.
- Speed track: find the bottleneck before choosing the candidate — the ladder in `references/performance.md` runs from telemetry to a load test, because a profile of code nobody calls proves nothing. Profile the workload the user actually runs, not the test suite, and separate self time from callee and I/O time — a function waiting on a database is not fixed by rewriting its body.
- Structure track: read `references/structure.md` when the target is layout — a file in the wrong layer, a module mixing layers, a dependency pointing the wrong way. It fixes the layer vocabulary, the dependency direction, the four layout variants, and the naming rules; a per-language file under `references/` spells them for one ecosystem and names the executable gate.

## 2. Plan

- Lock the scope, list the unknowns, and fix the regression thresholds later comparisons must meet.
- State the `INTENT:` line first, before any edit.
- Speed track: name the target, the Amdahl ceiling (the best end-to-end gain available at that function's share of the run), and the public surface that must not change. A candidate under roughly 2% of the run cannot show a win — report that instead of optimizing it.
- Speed track: name the trade the request takes — processor time against memory footprint, throughput against per-request latency, speed against readability — plus the target number. Readable, maintainable code wins by default; a measurement is what overrides it, and "not worth optimizing" is a legitimate answer.
- Structure track: name the layer the code belongs in and the one dependency direction that must hold. Keep the project's existing layout variant and fix only the violations in the code you touch; never mix two variants in one tree.

## 3. Baseline before touching code

- Capture what proves current behavior — happy, error, and edge tests — and, when performance is a goal, the measured numbers.
- No reproducible baseline means abort here.
- Speed track: the baseline is a corpus of real calls recorded from the running workload, plus an A/A bench (original against original) that fixes the noise band.

## 4. Speed path — faster, same interface

- Read `references/performance.md` when the target is a measured hot path: it carries corpus capture, the replay oracle, interface-freeze checks, the bench protocol, and reversible-swap patterns.
- Freeze the public surface: dump it before and after, and the diff must be empty. A needed interface change is a breaking change with its own approval, not this track.
- Prove equivalence by replaying recorded calls, not by reasoning about the code: identical results on the corpus and on the edge corpus, held-out calls included, and the recordings are never edited to make a mismatch pass.
- Keep the old path selectable — a flag or environment kill switch reverts without a rebuild — and keep the new path off until every recorded case passes and it is faster per call.
- Report both numbers: per-call and end-to-end. A delta inside the noise band is **inconclusive**, which is a verdict, not a quiet success.
- Speed track: a fix that changes behavior — a query, a pool size, a timeout, a concurrency limit — is not this track. The measurement gates still apply, and the change needs its own `INTENT:` line and the user's `AUTH:` words before it reaches production.

## 5. Structure path — right layer, same behavior

- A move is a refactor only when observable behavior stays frozen: the public surface, the wire format, and the runtime behavior stay the same, and only the location changes. Move the smallest unit that holds the violation and find every caller of a moved exported symbol before you move it.
- One direction only: `composition root` -> `driving adapter` -> `usecase` -> `port` <- `driven adapter`, with `domain` importing nothing internal. A `usecase` that names a concrete adapter or a `domain` that reaches for a framework is the violation to fix.
- Make the rule executable. Layout rules that live only in prose rot: the gate parses the import graph, exempts test files, and reports file and line for every violation. The per-language file names the ecosystem's own gate.
- Fix every instance of a violation class in the code you touched and list the instances outside it — one file fixed while its twins remain is not done.

## 6. Execute

- Make small atomic steps, with the checks green at every step.
- Freeze public behavior, and delete stale comments rather than port them to the new shape.

## 7. Verify

- Run the full checks, then re-measure against the baseline.
- Any metric that regresses past the thresholds reverts that step and re-plans.
- Never trade correctness for aesthetics, and touch performance only on a measured hot path.

## 8. Sync the spec

- Update docs and specs to the new shape in the same change, because a stale doc is a bug.

## 9. Verdict

- Report BEHAVIOR PRESERVED / REVERTED / HANDED BACK, with before-and-after evidence: command, output, and delta.
- Speed track: add the end-to-end gain, the per-call gain, the noise band, the one-line undo, and the load-test outcome when one ran.
- Structure track: add the gate's exit code observed after the last edit, the layers touched, and the violation instances left outside the scope.
- Hand back when no reproducible baseline exists, public behavior cannot be restored in scope, or scope expands past the locked plan.

```markdown
## Verdict
BEHAVIOR PRESERVED | REVERTED | HANDED BACK - [one line]
Behavior evidence: [command] -> [output]
Before: [metric]  After: [metric]  Delta: [value]  Noise band: [value]
Layers touched: [list]
Gate exit code: [code]
Violations left outside scope: [list]
Undo: [one line]
```

## Gotchas
- diff mixes move and behavior edit cannot be reviewed as refactor — split it.
- Renaming during structure change turns every reviewer hunk into lookup — rename separately.
- Noise grows with machine load, so an A/A run must precede an A/B run or delta means nothing.
- A refactor that leaves the old path in place reads as the pattern to copy — deleting it is part of the work.
- A measured speedup on a path nobody calls proves nothing; the profile must name the workload the user runs.
