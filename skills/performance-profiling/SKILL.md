---
name: performance-profiling
description: Measure-first performance work. Use when the user says something is slow, laggy, heavy, or expensive, asks to optimize, speed up, or reduce memory, latency, bundle size, query time, or cloud cost, reports a performance regression, or when you are tempted to add caching, memoization, parallelism, or an index because code looks inefficient. Sets a target, builds a repeatable measurement, profiles to find where the time actually goes, fixes the dominant cost first, and proves the gain with before and after numbers instead of reasoning about complexity.
license: MIT
metadata:
  category: craft
  version: "1.3.1"
---

# Performance Profiling

Intuition about where time goes is wrong often enough that acting on it is a gamble. The nested loop that looks expensive runs over ten items; the innocent-looking line under it makes a database query per row. Optimizing by reading code produces changes that add complexity, move no number anyone cares about, and get described as "faster" anyway.

The method is short: decide what "fast enough" means, measure, find the one place the time goes, fix that, and measure again. For slow CI specifically, use `ci-auditor`, which applies the same idea to pipelines.

## Step 1: Say what slow means

Turn the complaint into a number with a target:

- **Which operation**, for whom: "the search page for accounts with 50,000 projects", not "the app".
- **Which metric**: latency (median and p95, not the average), throughput, peak memory, bundle size, cost per run.
- **The target**: "p95 under 300 ms". Take it from the user, an SLO, or a budget in the repo. If there is none, propose one and say so.

A target tells you when to stop. Without one, optimization has no finish line and every micro-change looks justified.

## Step 2: Build a measurement you can repeat

You need one command that produces the number, before you change anything.

- **Realistic size.** Performance bugs hide at ten rows and appear at a hundred thousand. Use production-like data volume and shape.
- **Realistic build.** Measure the optimized or production build with production flags, not a debug build with dev tooling attached.
- **Several runs.** Report the median and the spread. A difference smaller than the run-to-run noise is not a difference.
- **Same conditions each time.** Same machine, same data, warm or cold stated on purpose, nothing heavy running beside it.

Use what fits: `hyperfine` for commands, the language's benchmark harness for functions, a load tool for services, a recorded browser trace for pages. Save the baseline numbers; you will need them for the report.

If the problem only happens in production and can't be reproduced, the measurement is the production telemetry: traces, slow-query logs, and metrics for the affected operation. Say that the fix will be confirmed there.

## Step 3: Profile; don't guess

Find out where the time or memory goes with a tool built for that question.

| The question | Reach for |
|---|---|
| Where does CPU time go? | A sampling profiler and a flame graph: `py-spy`, `perf`, `go tool pprof`, `node --cpu-prof`, `cargo flamegraph`, the browser's Performance panel |
| Why is this request slow end to end? | Tracing spans or timing logs around each stage, so waiting (I/O, locks, queues) is visible, not just computing |
| Is it the database? | The number of queries per request first (N+1 is the classic), then the plan of the slow ones: `EXPLAIN (ANALYZE, BUFFERS)` in PostgreSQL, `EXPLAIN ANALYZE` in MySQL |
| Where does memory go? | Heap snapshots compared over time, `tracemalloc`, `pprof` heap profiles |
| Why is the page slow? | A Lighthouse run or performance trace for loading, the framework's profiler for re-renders, a bundle analyzer for size |
| When did it get slow? | `git bisect run` with the benchmark as the test (exit non-zero when the number is over the threshold) |

`EXPLAIN ANALYZE` executes the statement. For anything that writes, run it inside a transaction you roll back, and never against production without the user's go-ahead.

## Step 4: Find the dominant cost

Read the profile for the largest single share, and work on that. A stage that takes 5 percent of the time can give back at most 5 percent, however clever the fix.

When the profile points somewhere, the cause is usually one of these, roughly in order of how often:

1. **Work that doesn't need to happen**: a query per item in a loop, the same value computed repeatedly, fetching whole records to use one field, loading everything to show a page of it.
2. **Waiting in sequence** for things that could overlap: independent I/O calls made one after another.
3. **The wrong shape at real size**: a linear scan where a lookup table belongs, a quadratic pass over a list that grew, a query with no usable index.
4. **Too much at once**: no pagination, no streaming, a giant payload or bundle.
5. **Constant factors**: allocation in a hot loop, serialization, logging. Real, but last; look here only when the profile says so.

## Step 5: Change one thing, measure again

Make one change, rerun the same measurement, and compare with the baseline.

- It moved the target metric by more than the noise: keep it.
- It didn't: revert it. An optimization that doesn't measure is only extra complexity, and leaving it in "because it can't hurt" is how codebases fill with unexplained caches.

Then profile again. The bottleneck has moved, and the next one is rarely where you expected.

## Every fix has a price

| Fix | What it costs | Ask before adding |
|---|---|---|
| Caching | Stale data, invalidation logic, memory, a new class of bugs | When does an entry become wrong, and what happens when it's served anyway? |
| Parallelism or concurrency | Ordering, races, rate limits on whatever is being called, harder debugging | Is the work independent, and can the downstream system take the burst? |
| A database index | Slower writes, storage, and a lock or long build on a large table (see `safe-migrations`) | Does the plan actually use it, on production-sized data? |
| Memoization in UI code | Dependency bugs and stale renders | Did the profiler show this component re-rendering, and is the render expensive? |
| Denormalizing or precomputing | Two copies of the truth to keep in step | What updates the copy, and what if that fails? |
| Rewriting in a faster language or library | Everything | Is the hot path still the bottleneck after the cheaper fixes? |

Prefer the fix that removes work over the one that hides it. Deleting the N+1 beats caching its result.

## Step 6: Stop at the target, and keep it

When the number meets the target, stop. Further gains cost more and matter less.

If a regression would be expensive, leave a guard sized to the risk: a benchmark in the repo, a budget check in CI (bundle size, query count per request), or an alert on the production metric. A test that asserts wall-clock time on shared CI runners is flaky by design; assert on counts and sizes there.

## Report

```markdown
## Performance: <operation>

**Target:** p95 under 300 ms for accounts with 50k projects.
**Result:** p95 1,840 ms -> 210 ms (median of 10 runs, production build, 50k-project fixture).

**Where the time went:** 86% in 1 + N queries loading project owners (flame graph / query log).
**Change:** one joined query in `search/query.ts`; no cache added.
**Tried and reverted:** memoizing the serializer (no measurable change).

**Not measured:** cold-start latency; production numbers to confirm after deploy.
**Guard:** query-count assertion in `search/query.test.ts`.
```

## Anti-patterns

| Tempting move | What to do instead |
|---|---|
| Optimizing the code that looks slow | Profile first; work on the largest measured share |
| "This is O(n²), so it's the problem" | Check n, and check the profile |
| Adding a cache to a slow call | Find out why the call is slow, and whether it's needed at all |
| Benchmarking a debug build on ten rows | Production build, production-sized data |
| One run before, one run after | Several runs each; compare medians against the noise |
| Three optimizations in one commit | One change per measurement, so you know which one worked |
| Reporting "should be faster" | Before and after numbers, or say it wasn't measured (see `evidence-before-claims`) |
