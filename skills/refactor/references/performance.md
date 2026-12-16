# Performance Protocol — read when the hot path is a rewrite candidate behind an unchanged public interface

The skill body owns the gates; this file owns the mechanics. It is language-agnostic on purpose: adapt the hook points to the ecosystem, keep the mechanism. For the *technique* catalog a measured hot path gets fixed with (allocations, escape, layout, concurrency, I/O) read `swe`'s `references/performance.md`; this file owns measurement, proof, and the interface freeze.
- A candidate that cannot be rewritten is still an answer: name the blocker (I/O, randomness, globals, lives in the entry script) and what would clear it. "Move the pure logic into its own module" is the usual unblocker.

## 0. Is it a problem?

- Name the outcome before touching code: latency, throughput, memory footprint, processor time, allocation count, or cost per unit of work — one target with its number. Everything else is a trade against it.
- Optimization is a trade, not a free win: processor time against memory footprint, throughput against per-request latency, speed against readability, and the team's own time against both. Cutting memory usually costs processor time and the reverse also holds; say which side of the trade the request takes.
- Readable, maintainable code wins by default. Measurement, not intuition, is what overrides that.
- "Not worth optimizing" is a legitimate answer — return it with the numbers instead of a rewrite.
- The largest wins are structural (schema, protocol, batching, architecture), not micro-rewrites. When a micro-rewrite is the only candidate on the table, the real bottleneck is probably elsewhere.

## 1. Find the candidate

Escalate in order; each step answers a question the previous one cannot.

| Step | Question | Instrument |
| --- | --- | --- |
| Telemetry | where is the time going, on the traffic that matters? | metrics, traces, logs |
| Processor profile | which function spends the processor? | sampling CPU profile |
| Memory profile | which site allocates, and how much? | allocation/heap profile |
| Wait profile | where do workers wait? | block/contention profile |
| Live snapshot | how many workers exist, and what are they stuck on? | task/thread dump |
| Execution trace | in what order did it happen? | runtime trace |
| Benchmark | what did the change cost per operation? | microbenchmark |
| Load test | does it still win under concurrency and cache pressure? | load generator |

- Telemetry comes first: it runs always and localizes the slowdown to an endpoint, a dependency, or a query. A profile of code nobody calls proves nothing.
- Telemetry answers *where*; profiles answer *why*. Either alone leaves a guess.
- Match the instrument to the symptom — the wrong profile is not slow, it is wrong:
  - busy processor, slow response — CPU profile
  - memory climbing, collector pressure — allocation profile, cumulative allocations rather than live objects only
  - slow but idle — wait/contention profile: CPU and memory profiles sample active execution, so waiting time is invisible in them and a service can be slow while looking idle
  - workers piling up — live snapshot of worker stacks
  - need ordering, scheduling, collector pauses — execution trace; a sampled profile averages the sequence away
  - leaked workers — leak detector, which catches workers stuck on synchronization primitives, not those stuck on a network call
- Profile continuously where the service runs in production: sample always at low overhead, ship to a queryable backend, and a regression can be compared against the profile from before it. Reuse the observability agent the project already runs instead of adding one.
- Full traces are too voluminous to keep. Prefer a rolling window or an on-demand snapshot (many runtimes ship a flight recorder) over storing complete traces.
- Then rank what the profile showed:
  - Amdahl caps the win. With the target at fraction `p` of the run, the best possible end-to-end speedup is `1/(1-p)`. Name that ceiling in the plan — "rewrite the 5% that is slow" beats "rewrite it in another language".
  - Rank by **self** time, not total time. Total time includes callees and I/O.
  - Separate self time from callee and I/O time. Time in the database, the network, or a library is not fixed by rewriting the body; that lever is caching, batching, a query, or a protocol change. Say which one it is instead of optimizing the wrong function.
  - Skip a candidate whose self time is under roughly 2% of the run. It cannot show a visible win, so the honest answer is "not worth it" — with the number that says so.
  - The candidate must be replayable: pure enough that the same input yields the same output. Hidden globals, I/O, randomness, and clock reads break the proof below. Narrow to the pure inner part first, or name the blocker and what would clear it.
- A fix that changes behavior — a query, a pool size, a timeout, a concurrency limit — is not this track. The measurement gates still apply; the change itself needs the `INTENT:` line, and the user's `AUTH:` words before it reaches production.

## 2. Capture the corpus

A corpus of real calls is the oracle. It replaces intuition about what the function receives.

- Instrument the entry point of the workload the user actually runs, not the test suite. A synthetic benchmark ranks the wrong function.
- Record `(args, kwargs) -> result | error` per call. JSONL, one record per line: `{"i": 0, "args": [...], "kwargs": {...}, "result": ..., "error": null}`.
- Cap the corpus at a few hundred calls. Prefer a mix: the calls the profile flagged as hot, plus the widest shapes seen (longest input, most arguments, rarest type), not a uniform sample of easy ones.
- When the workload carries sensitive data, record with synthetic or sanitized values of the same shapes. The point is the shape, not the secret.
- Hold out roughly every fifth call. The implementation never sees the held-out slice, so it cannot special-case what it was shown.
- Keep a separate edge corpus for what the run never produced: empty, single character, multi-byte non-ASCII, combining marks, emoji and surrogate pairs, `NaN`, `±Infinity`, `-0.0`, integer min/max, oversized input, malformed input, and the argument that triggers each error path.
- The recordings are the contract. Never edit them to make a mismatch pass — fix the implementation.

## 3. Replay both implementations

- Run old and new over the corpus plus the edge corpus; require identical results, not "close".
- Float comparison needs a rule: `NaN != NaN`, so both-NaN counts as equal, while `-0.0` and `0.0` differ in sign and must not be treated as equal.
- Error parity, not error existence: same kind, same code, same message — a caller that branches on the message must not see a new one.
- Replay is the test. Wire it into the project's suite so a later change cannot silently alter behavior.

## 4. Freeze the public interface

Dump the public surface before and after the change and diff it; the diff must be empty. Per ecosystem, the usual tools are:

| Ecosystem | Surface check |
| --- | --- |
| Rust | `cargo public-api` |
| Go | `golang.org/x/exp/apidiff` |
| Java | `japicmp` |
| .NET | `Microsoft.DotNet.ApiCompat` |
| TypeScript | declaration emit (`.d.ts`) diff |
| Python | signature dump (`griffe`, `inspect`) |
| C/C++ | exported-header diff |

Also freeze, because callers depend on them even when the signature does not change: error codes and messages, serialized field order and names (a hash or signature over the payload changes when the order does), exit codes, log lines other systems parse, default values, and the order of side effects.

If the interface has to change, that is a different job — a breaking change with its own approval — not this track.

## 5. Bench with a control

- A/A control first: original against original, same machine, same warmup, at least five runs each. The spread is the noise band, and it decides what counts as a win.
- Then original against new, same conditions, alternating the order of the runs so drift cancels.
- Report the median, not the mean; one straggler run is not a result.
- Report two numbers: per-call for the target, end-to-end for the workload. A large per-call win inside a small share of the run is a small end-to-end win — say both.
- Claim a speedup only when the delta clears the noise band. Inside the band the verdict is **inconclusive**, and inconclusive is a real verdict, not a quiet success.
- Hold the environment still: release build (not debug), same warmup and JIT state, same cache state, no competing load.
- A microbenchmark is narrow by design: it proves the per-operation cost, not the system's behavior. Every change also gets one system-level check under load closer to production, because caching, contention, and I/O only appear there.
- Load test: drive realistic — or deliberately punishing — traffic and watch throughput, latency, and error rate as concurrency climbs. Change one thing at a time; when the traffic mix and the deployment change together, the result cannot attribute the difference.

## 6. Swap reversibly

- Keep the original path selectable. A feature flag or an environment kill switch (for example `LEGACY_PATH=1`) reverts without a rebuild.
- Ship shadow mode first where the stakes justify it: run both paths, compare outputs on live traffic, log mismatches, serve the old one until the log is clean.
- Keep the new path off until every recorded case passes and it is faster per call. A rewrite that is slower per call stays off even when the end-to-end looks fine.
- Report the undo in one line for the user: the switch, the flag, or the revert.

## 7. Semantics parity checklist

Output parity is necessary and not sufficient. Check the properties that a rewrite silently changes:

| Concern | Common mismatch |
| --- | --- |
| Unicode | code points vs UTF-16 units vs grapheme clusters — length and index differ per language |
| Integers | width and overflow (i32 vs i64 vs bignum), unsigned wraparound |
| Floats | operation order and reassociation, FMA contraction, `NaN` payload, `-0.0` sign |
| Strings | encoding, normalization (NFC vs NFD), trimming, case folding, locale |
| Errors | kind, code, and message — thrown vs returned, and which one callers expect |
| Ordering | sort stability, hash iteration order, dictionary insertion order |
| Time | timezone, clock source, monotonic vs wall clock |
| Parsing | `"1.0"` vs `1`, whitespace, locale decimal comma |

## 8. Tooling

The steps above are the mechanism; a tool that automates them is welcome, but the gates stay the same.
- Continuous profiling: where the project already runs an observability stack, that vendor's profiling agent is the low-overhead default and the profiles land in a backend you can query later; a self-hosted sampler is the alternative. Never add a second observability vendor to get this.
- `fast-anything` (CLI and MCP server) automates this loop for hot pure functions: scan the app, record real calls, port the function to Rust, replay every recorded call plus edge cases against it, swap it in, and bench original vs ported with an A/A noise control. It covers Python, JS/TS, Ruby, Java, Kotlin, Go, PHP, C, C++, CUDA, Swift, C#, R, and PowerShell. Read its own `SKILL.md` and `README.md` for the current flags — do not recall them.
- When the tool is in play, the gates still bind: nothing ships until every recorded call passes, the held-out slice stays held out, a slower-per-call version stays off, and the user is told the end-to-end gain, the per-call gain, and how to disable it (`FAST_ANYTHING_DISABLE=1` runs the original).
- A tool that swaps the implementation behind an existing symbol is preferred over one that edits the original in place, because the original stays selectable for rollback.
- Its CI mode (replay enabled ports, check whole-app correctness and a slowdown budget) is the model for wiring this loop into a project's own pipeline.

## 9. Gotchas

- Benchmarking the test suite: it profiles a workload nobody runs.
- Reading a profile's total time and rewriting the function that owns it.
- Believing a microbenchmark the end-to-end run does not show.
- Swapping without a kill switch.
- Editing the recordings to make a mismatch disappear.
- Forgetting to hold out calls, so the implementation overfits the corpus it was shown.
- Assuming the rewrite is faster because it is newer code. New code is unproven until measured; treat it as a hypothesis with a benchmark attached.
- Assuming the hot function is pure because it looks pure — a clock, a random source, or a global cache hides in plain sight.
- Optimizing the path the profile did not show: the bottleneck was I/O, concurrency, or a query, and the rewrite landed on the processor path.
- Reading the wrong instrument as evidence: a service that is slow while idle is a wait problem, and the CPU profile will look innocent.
- Treating rising memory as a leak: managed runtimes keep memory on purpose. The question is unbounded growth over time, not the resident size.
- A small diff that removes allocations but adds contention or a lock somewhere else — the system ends up slower than before.
- Optimizing code that carries little traffic because it was easy to read and rewrite.
