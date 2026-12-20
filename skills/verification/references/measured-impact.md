# Measured Impact — read when a report needs a savings, speedup, or cost figure, or when someone asks what a change actually bought

Two questions live here: which figure may be stated, and how a figure gets measured. The rule that matters — a number with no baseline behind it is not a number — is in the `verification` skill (§6, known frauds); this file carries the measurement procedure and the reporting rules.

## 1. Never report a saving you did not measure

A saving is a difference between two states. When the other state was never built, there is nothing to subtract from, so a per-repo saving ("this change saved 200 lines") has no baseline and must not be printed.

Two kinds of figure are real:

- **Measured here** — a number from a run on this repo, with the command and its output. This is the only kind that belongs in a report.
- **Published elsewhere** — a benchmark from another source, named with its source. It says nothing about this repo and must never be restated as this repo's result.

When the request is for a saving and no baseline exists, the answer is the measured number plus the honest gap: what was measured, what was not, and what it would take to get the other half.

## 2. What a measurement needs

- **A named metric** — `p99 latency at 500 rps`, not "faster".
- **A named workload** — the calls the system actually serves, not the test suite.
- **A named baseline** — the same workload, before the change, in the same environment.
- **The noise band** — an A/A run of the unchanged code against itself. A delta inside the band is inconclusive, and inconclusive is a verdict, not a quiet success.

The evidence workflow — locate the bottleneck, profile the real workload, freeze the public surface, replay recorded calls, swap reversibly — lives in the `refactor` skill's `references/performance.md`.

## 3. Reporting rules

- Report the measured number, the command that produced it, and the delta against the baseline.
- Name the environment. A figure from a laptop is not a production figure.
- Report the count of runs. One run is an anecdote.
- Never print a percentage saving without both sides named.
- Never mix a published benchmark with a local measurement in the same claim — they are different populations.
- A tool's own output is not the measurement: the tool ran, and this repo's numbers came from the run it performed.

## 4. Output

```
| Metric | Baseline | After | Delta | Noise band | Runs | Command |
| --- | --- | --- | --- | --- | --- | --- |
| p99 latency @ 500 rps | 84 ms | 71 ms | -13 ms | ±4 ms | 5 | `make bench --load=500rps` |

Not measured: throughput under the 5k rps profile; the workload needs a wider dataset.
```

## 5. Boundaries

- Read-only by default: it measures and reports, and changes no code.
- Measuring writes artifacts (profiles, corpora, benchmark output). Keep them out of the repository unless the project already tracks them, and say where they landed.
- A measurement that cannot be reproduced by the command shown is not reported.