# Survey phase, run once with pages opened

The second run's agent had no tool for opening pages, so its survey used search results only. This file is the Survey phase run again on a fresh copy of the example project, in a session that could open pages.

How this differs from the other tests: it was run by the session that wrote the skill, not by a fresh agent, and it stops after the survey. No change was made or measured. Pages were opened through a fetch helper that returns an answer drawn from the page, so quotes are as the helper reported them.

## Baseline (5 runs, unchanged code)

- Runs: 2.98 2.95 2.93 2.96 2.96 · median 2.96 · min–max 2.93–2.98 · cold
- Noise floor: 0.05
- Breakdown: load+dedupe 0.00 s · enrich 2.58 s · render 0.30 s

## Approach map

- Research: web search, then pages opened and read.
- Sources:
  - "concurrent.futures — Launching parallel tasks" · https://docs.python.org/3/library/concurrent.futures.html · **read**
  - "Efficient Queries" (Stitch documentation) · https://twitter.github.io/stitch/EfficientQueries.html · **read**
  - "Performance guidelines: External HTTP requests" (Spryker) · https://docs.spryker.com/docs/dg/dev/guidelines/performance-guidelines/external-http-requests · **read in part**: the helper returned a summary of the page body, so its wording is not confirmed against the page
  - "ThreadPoolExecutor vs. AsyncIO in Python" · https://superfastpython.com/threadpoolexecutor-vs-asyncio · not read (search result only)

| # | Method family | Approach | Source | Cost it targets | Expected gain | Risk to quality | Status |
|---|---|---|---|---|---|---|---|
| 1 | run in parallel | Thread pool around `lookup_rating`, with `max_workers` set to the item count. The page gives the default as `min(32, (os.process_cpu_count() or 1) + 4)`; on an 8-core machine that is 12 workers, so 60 lookups would run in 5 waves of 0.04 s. | concurrent.futures docs (read) | enrich 2.58 s | about -2.5 s | none if results are matched back to their item | open |
| 2 | run in parallel | Use `Executor.map` to keep results in item order. The page says only that it is "similar to `map(fn, *iterables)`", and that `chunksize` "has no effect" for threads, so do not tune chunksize. | concurrent.futures docs (read) | enrich | same as 1, simpler code | low; confirm order with the gate | open |
| 3 | run in parallel | Cap the pool below the item count. Spryker: "limit concurrency to prevent system overload". Relevant if `lookup_rating` stood for a rate-limited service; the contract's shared limits decide. | Spryker guidelines (read in part) | enrich | smaller than 1 | none | open, depends on shared limits |
| 4 | batch | One call for all items in place of one call per item. Stitch: "the details of batching are service-specific, so even independent queries may not always be batched". `lookup_rating` takes one item and has no batch form. | Stitch docs (read) | enrich | about -2.5 s if a batch call existed | none | closed: no batch call exists |
| 5 | remove a false dependency | Stitch describes work "unnecessarily delayed" behind a step it does not depend on. Checked here: enrich needs the deduped list and render needs the ratings, so both dependencies are real. | Stitch docs (read) | ordering of steps | 0 | none | closed: no false dependency |
| 6 | start earlier | Load the ratings before the build runs and read them from local storage ("prefer pre-ingestion"). | Spryker guidelines (read in part) | enrich | about -2.5 s | changes what the lookup returns if ratings move | not on the map: flagged |
| 7 | remove work | The fixed 0.30 s wait in `render`. | code analysis | render 0.30 s | -0.30 s | depends on why the wait is there | open, subject to the waits rule |

Approaches 1 (the pool size), 2, 4 and 5 came from page content. None of them could have been written from the search result titles.

## What we know

- enrich is 2.58 s of the 2.96 s: 60 lookups of 0.04 s run one after another (baseline)
- render is a fixed 0.30 s wait; load and dedupe are too small to measure (baseline)
- A default-sized thread pool would have 12 workers on this machine and take about 0.2 s for the lookups; a pool sized to the item count takes about 0.04 s (survey: concurrent.futures docs)
- `chunksize` does nothing for thread pools (survey: concurrent.futures docs)
- Batching is not available: the lookup has no batch form (survey: Stitch docs, and the code)
- A task that waits on another task from the same pool can deadlock; keep `lookup_rating` calls independent (survey: concurrent.futures docs)

## Flagged for the user

| Tradeoff | Likely gain | Cost to quality |
|---|---|---|
| Keep ratings in local storage between builds | about -2.5 s | ratings can go stale; the source says to agree acceptable staleness first |
