# Performance Techniques — read when a profile or benchmark names a hot path and the fix lives in application code

Language-agnostic on purpose: keep the mechanism, take the instrument from the ecosystem. The workflow that produces the evidence — localize the bottleneck, baseline it, prove the change, swap it reversibly — lives in the `refactor` skill's `references/performance.md`; this file owns what to change once the hot path is known.

## 1. Allocations and collector pressure

- The goal is not zero allocations. Most are harmless and many are unavoidable; hunting the last one yields fragile code with no measurable gain. Work the small set of allocation-heavy paths the profile flagged.
- Suspects: allocation inside a loop, short-lived temporaries, conversions between a string and a byte view, boxing a value into an interface or a generic container on a hot path.
- Preallocate when the size is known or estimable; reuse buffers and scratch structures across iterations instead of reallocating.
- Escape analysis answers "why did this value land on the heap". A value the compiler can prove does not outlive its scope stays on the stack, where it is cheap and needs no collection. It escapes when the compiler cannot prove that: the value is returned as a pointer, captured by a closure, stored somewhere longer-lived, or passed through an interface. Read the compiler's escape report before editing, then fix the reason rather than the symptom.
- Managed runtimes keep memory on purpose. Resident size alone is not a problem; unbounded growth over time is. Judge by the allocation profile and by the collector's cost in latency.

## 2. Data layout

- A type's size is rarely the sum of its fields: the runtime aligns fields to their type's boundaries and inserts padding.
- Order fields widest first and group equal-width fields together — the same type can shrink from 24 to 16 bytes with no behavior change.
- It pays only where the type has many instances: a large slice or map of them, or a memory-sensitive path. A type used a handful of times is not worth the churn — readability wins.

## 3. Concurrency

- More concurrency is not more speed. Past a point, coordination overhead and contention make a program slower while it looks busier.
- Every spawned task needs an exit path: a cancellation signal, a deadline, an owner. A task blocked forever on a channel nobody closes or a call with no timeout leaks the memory and connections it holds.
- Bound the work: a fixed-size worker pool or a semaphore keeps concurrent tasks inside a range already tested. One task per request with no ceiling exhausts memory and the scheduler under load.
- Keep critical sections short. A read-heavy lock may want a reader-writer lock, but benchmark it — it is not always faster than a plain lock. A simple counter belongs on an atomic operation, which takes no lock at all.
- Pair acquire with release on every path, including the error path; a helper that returns early still holding the lock is a deadlock waiting for load.
- Run the ecosystem's race detector and leak detector during development and keep them in CI. A leak detector catches tasks stuck on synchronization primitives, not those stuck on a network call — a snapshot of live task stacks covers the rest.

## 4. I/O and the database

- Real services are usually slow in I/O, not in code. No allocation tuning fixes a missing index or a saturated connection pool.
- Fix the query first: a missing index, or an N+1 pattern that runs one query per row instead of one query for all rows, outweighs almost any change in application code.
- Reuse connections: the pool is a first-class tunable and its defaults rarely fit production — often unlimited open connections and a very small idle count. Size it to what the dependency can serve, then load-test and adjust.
- Cut round trips: batch small operations into one request where the API allows it, and cache results that are expensive to produce and change rarely.
- Put a timeout on every external call, so one slow dependency cannot tie up workers and cascade.
- A saturated pool shows up as rising wait time with a flat processor — look there, not in the request handler.

## 5. Where the instrument comes from

Prefer the tool the project already declares; open its help for flags rather than recalling them.

| Role | Common tools |
| --- | --- |
| Sampling CPU profile | Go `pprof` · Rust `cargo flamegraph` · JVM async-profiler or JFR · Python `py-spy` · Node `--prof` · .NET `dotnet-trace` |
| Allocation profile | Go `pprof` (allocs/heap) · JVM JFR allocation profiling · Python `memray` or `tracemalloc` · .NET `dotnet-counters` |
| Wait / contention profile | Go `pprof` (block, mutex) · JVM thread dumps · Python `py-spy dump` |
| Live worker snapshot | Go `pprof` goroutine dump · JVM `jstack` · Python `faulthandler` |
| Execution trace | Go `runtime/trace` · JVM JFR · the runtime's own tracing API |
| Microbenchmark | Go `testing` benchmarks · Rust `criterion` · JVM JMH · Python `pytest-benchmark` · .NET `BenchmarkDotNet` |
| Race and leak detection | Go `-race` and the leak profile · Rust sanitizers or `loom` · JVM thread dumps · Python `pytest` plugins |
| Load generation | k6 · a scriptable HTTP generator · a constant-rate generator |

## 6. Gotchas

- Optimizing before the measurement: a plausible-looking hot path is often not the one the traffic hits.
- Treating one allocation as a defect. The profile decides which allocations matter.
- Reading a type's size as the sum of its fields.
- Adding workers to fix a path that is bound by a lock or an I/O call.
- A timeout that is too short turns a slow dependency into an error storm; one that is too long keeps workers tied up.
- An index or a cache changes write cost and consistency — the query fix is a behavior change, not a free win.
