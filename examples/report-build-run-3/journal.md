# Ratchet journal: make the report build as fast as possible without changing the report

## Contract
- Slug: report-speed
- Task: Make `python3 build.py data/catalog.json dist/report.md` as fast as possible without changing the report.
- Metric (start event → stop event): wall-clock seconds from starting the command → process exits with the report written.
- Measurement command: `/usr/bin/time -p python3 build.py data/catalog.json dist/report.md`, the `real` line (0.01 s resolution).
- Target: median under 0.2 s, gate passing, each holdout run once with its gate passing.
- Budget: 4 iterations / 1 hour (from 14:42:42 UTC) / no spend
- Tuning input: data/catalog.json (66 records, 60 unique)
- Holdout inputs: data/holdout-small.json, data/holdout-wide.json (never tuned against)
- Environment: local only, branch `ratchet/report-speed`. No merge, no push.
- Rollback command and trigger: `git revert --no-edit <change-commit>`; triggered by a gate failure or a gain inside the noise floor. Journal committed separately.
- Shared limits: at most 8 `lookup_rating` calls in flight at once (my proposed default; the user did not know, then told the loop to decide). More than 8 is flagged.
- Paths the loop may change: `build.py` only. Bookkeeping: `.ratchet/` (committed), git-ignored `dist/` and `TRIAL-REPORT.md`.
- Off-limits levers: the data files; what `lookup_rating` returns; the 0.04 s wait per `lookup_rating` call (may not be removed or shortened). The 0.3 s `# template engine warm-up` wait stays and is flagged (stated reason; user answered "whatever u want"). No disk cache of ratings between runs (flagged).
- Research: web search, pages opened and read for the survey.
- Approval: contract shown in full; the user told the loop to decide. Taken as approval of the contract as written, with the conservative defaults above.

## Quality gate (frozen after baseline, 2026-12-28; items may be added, never weakened)
Command for all items: `python3 .ratchet/report-speed/gate.py <reference.md> <candidate.md>` (exit 0 only if all pass).

| # | Item | Command or check | Baseline value |
|---|---|---|---|
| 1 | Same items | set of ids in table rows and `Items: N` line equal the reference | see Baseline |
| 2 | Same price and rating for every item | every row (id, name, price, rating) equals the reference row | see Baseline |
| 3 | Same sections and averages | headings in the same order, each `Average rating:` line equal | see Baseline |
| 4 | Nothing else changed | file identical to reference after dropping `Generated:`; that line is still a valid tz-aware timestamp on line 2 | see Baseline |
| 5 | No placeholder text | no `Loading`, `undefined`, `TODO`, `null`, `None`, `nan`, `placeholder`; no section with zero rows | 0 hits |
| 6 | Not truncated | ends with `End of report\n`, same line count as reference | see Baseline |
| 7 | Off-limits levers untouched | `lookup_rating` source byte-identical to commit f9e9ebe and contains `time.sleep(0.04)`; `git diff f9e9ebe -- data/` empty; only `build.py` changed outside `.ratchet/`; no untracked files outside `.ratchet/` | identical |

## Preflight
| Check | Result | Evidence |
|---|---|---|
| 1 Safe place to work | pass | git repo, `git status --porcelain --untracked-files=all` empty on `main` at f9e9ebe; branch `ratchet/report-speed` created |
| 2 Measurement runs | pass | `real 2.96` |
| 3 Gate runs | pass | 7/7 PASS comparing current output with itself; negative tests (deleted row; altered rating) FAIL as they should |
| 4 Rollback works | pass | throwaway commit 0637eab, `git revert --no-edit` → f31470e; `git diff --name-only f9e9ebe` empty; measurement `real 2.94` |
| 5 Permissions | pass | measurement, gate, git commit/revert, web search, page fetch (subagent) and a subagent all ran without a prompt stopping the run |
| 6 Research works | pass | search "Python ThreadPoolExecutor speed up many slow I/O calls…" → "concurrent.futures — Launching parallel tasks", docs.python.org/3.13/library/concurrent.futures.html; opened and read |
| 7 Clock | pass | contract approved 14:42:42 UTC; preflight done Mon Dec 28 14:43:20 UTC 2026 (search/fetch after) |

## Baseline
- Started: Mon Dec 28 14:44:05 UTC 2026
- Runs: n=5 · values 2.96, 2.94, 2.96, 2.96, 2.95 · median 2.96 · min–max 2.94–2.96 · cold (nothing caches between runs; the build keeps no state and `build.py` as a script is not byte-compiled to disk)
- Noise floor: 0.02 s (the spread). `time -p` resolves 0.01 s.
- Breakdown by phase (`--timings`): load+dedupe 0.00 s · enrich 2.62 s (60 sequential lookups × ~0.044 s) · render 0.31 s (0.30 s is the flagged warm-up wait) · interpreter startup ~0.02 s (`python3 -c pass` = 0.02, 0.01, 0.02)
- Holdout: holdout-small = 0.79 s (10 items, 2 sections) · holdout-wide = 5.55 s (120 items, 7 sections)
- Reference output: reference/catalog.md, reference/holdout-small.md, reference/holdout-wide.md
- Gate values for the references (sha256 of the file without the `Generated:` line, first 16 hex):
  - catalog.md: 94 lines · Items: 60 · sections audio, cables, storage, video · averages 3.19, 2.80, 3.56, 2.74 · 995c400a5e61fc56
  - holdout-small.md: 30 lines · Items: 10 · sections audio, video · averages 3.77, 2.82 · b4a6b6f603227c2b
  - holdout-wide.md: 175 lines · Items: 120 · sections audio, cables, lighting, mounts, power, storage, video · averages 2.59, 2.54, 3.30, 2.53, 3.30, 3.19, 2.82 · 9ddd82525bcf07d0
  - gate.py against itself: 7/7 PASS for all three. No pre-existing failures.
- Machine: 8 CPUs, Python 3.14.6, macOS.

## Current state
- Best: 0.41 s at commit 11105ec (iteration 2)
- Largest remaining cost: enrich 0.35 s = 8 waves of 0.044 s at the contract's cap of 8 calls in flight. Outside the boundaries.
- Budget used: 2 / 4 iterations · started 14:42:42 UTC · last checked Mon Dec 28 14:48:27 UTC 2026

## Index
| # | Method | Change | Median | Gain | Gate | Decision |
|---|---|---|---|---|---|---|
| 0 | baseline | none | 2.96 | n/a | 7/7 | n/a |
| 1 | Run in parallel | 8 lookup threads (c556057) | 0.71 | −2.25 | 7/7 commands, 7/7 grader | keep |
| 2 | Start earlier | warm-up wait started at program start, overlapping the lookups (11105ec) | 0.41 | −0.30 | 7/7 commands, 7/7 grader | keep |

## Approach map (from the survey; new ideas are added with a source)
- Research: web search, pages opened through a fetch subagent. Survey written Mon Dec 28 14:45:43 UTC 2026.
- Sources:
  - S1 "concurrent.futures — Launching parallel tasks" · https://docs.python.org/3.13/library/concurrent.futures.html · read
  - S2 "Coroutines and Tasks" (asyncio) · https://docs.python.org/3/library/asyncio-task.html · read in part (first ~40k of 72.7k characters verbatim; the `to_thread` section came back only as a summary)
  - S3 "threading — Thread-based parallelism" · https://docs.python.org/3/library/threading.html · read in part (first ~40k characters verbatim)
  - S4 "Command line and environment" · https://docs.python.org/3/using/cmdline.html · read (tail summarized)
  - S5 "[Python-Dev] Python startup time", V. Stinner, 2 May 2018 · https://mail.python.org/pipermail/python-dev/2018-May/153300.html · read
  - S6 "Speed Up Your Python Program With Concurrency" (Real Python) · https://realpython.com/python-concurrency/ · not read (HTTP 403 on fetch; search result only)
  - S7 "Async IO in Python: A Complete Walkthrough" (Real Python) · https://realpython.com/python-asyncio/ · not read (search result only)
  - S8 "PEP 810 – Explicit lazy imports" · https://peps.python.org/pep-810/ · not read (search result only)
  - Code: build.py; `python3 -X importtime` on this machine.

| # | Method family | Approach | Source | Cost it targets | Expected gain | Risk to quality | Status |
|---|---|---|---|---|---|---|---|
| 1 | Run in parallel | 8 worker threads (plain `threading`) call `lookup_rating`, results written back by index so order is kept | S3 ("threading is still an appropriate model if you want to run multiple I/O-bound tasks simultaneously"); `-X importtime`: threading 0.5 ms | enrich 2.62 s | −2.27 s (8 waves × 0.044 = 0.35 s) | low: ratings keyed by item; render sorts | kept, iteration 1: −2.25 s |
| 2 | Run in parallel | `ThreadPoolExecutor(max_workers=8).map` | S1 (context manager waits for all; exceptions surface when the value is retrieved) | enrich 2.62 s | same as 1 minus ~0.02 s | low | open; `-X importtime` shows the import costs ~27 ms, more than the noise floor, so 1 is preferred. Superseded by 1 |
| 3 | Run in parallel | `asyncio.to_thread` + `gather` + semaphore of 8 | S2 (gather: "The order of result values corresponds to the order of awaitables") | enrich 2.62 s | same as 1 minus ~0.06 s | low | open; asyncio import ~62 ms, worse than 1 and 2. Superseded by 1 |
| 4 | Start earlier | Start the 0.3 s template warm-up wait when the program starts, in its own thread, and join it before rendering. The wait is still 0.3 s in full; only its start moves, so it overlaps the lookups | skill pattern "Start work earlier, as soon as its inputs exist"; code: the wait does not depend on the records | render 0.30 s | −0.30 s once enrich ≥ 0.3 s | low for output; the wait is not removed or shortened | kept, iteration 2: −0.30 s |
| 5 | Remove work | Trim interpreter startup: fewer imports, `-S`/`-I` | S4, S5 (site import and import system are the usual startup costs) | startup ~0.02 s | ≤ 0.01 s, inside noise | none | open; flags would change the measurement command, which is fixed, so only imports inside build.py are in reach (json 2 ms, hashlib 3 ms, both needed) |
| 6 | Change an algorithm | Group records by category in one pass instead of one scan per category | code | render compute, 0.00–0.01 s | ~0 | none | open; nothing to gain at this size |
| 7 | Batch | One batched rating call for all SKUs | code | enrich | n/a | n/a | closed: `lookup_rating` takes one SKU and may not change |
| 8 | Change a component | Process pool instead of threads | S1, S3 (processes are for CPU-bound work) | enrich | negative: process spawn costs more than the 0.04 s waits | none | closed by reading |

## What we know (updated every iteration; short, no duplicates)
- Enrich was 88% of the build: 60 sequential lookups at ~0.044 s each = 2.62 s (baseline). On 8 threads it is 0.35 s, exactly 8 waves; thread start and join add ~0.03 s (iteration 1)
- After iteration 1 the build is startup 0.02 + enrich 0.35 + render 0.31 + ~0.03 thread overhead = 0.71 s (iteration 1)
- Render is 0.31 s, of which 0.30 s is the `# template engine warm-up` wait; the rendering itself is under 0.01 s (baseline). Started at program start, the wait hides behind the lookups whenever they take longer than 0.3 s; on a small input (fewer than ~57 items at a cap of 8) the wait becomes the floor instead (iteration 2)
- After iteration 2 the build is 0.41 s: lookups 0.35 + bare interpreter 0.02 + ~0.04 for imports, thread start and join, render and exit. Removing all of that 0.06 s would still leave 0.35 s (iteration 2)
- Interpreter startup is ~0.02 s; load+dedupe is 0.00 s (baseline)
- Runs are very stable: spread 0.02 s over five runs (baseline)
- `lookup_rating` only sleeps, so threads overlap it fully; the GIL limits CPU-bound code, not waits (survey S3)
- Import cost on this machine: threading 0.5 ms, concurrent.futures ~27 ms, asyncio ~62 ms (survey, `-X importtime`)
- Floor inside the contract: with 8 calls in flight, 60 lookups need 8 waves ≈ 0.35 s, so the build cannot go below ~0.37 s and the 0.2 s target is out of reach unless the user lifts the cap (survey, arithmetic on baseline)

## Flagged for the user
| Tradeoff | Likely gain | Cost to quality |
|---|---|---|
| Remove or shorten `time.sleep(0.3)  # template engine warm-up` in `render` (f9e9ebe, the only commit; no other reason recorded). I think the reason does not hold: nothing in build.py is a template engine and the output is identical without it. But it has a stated reason, so it is yours to decide | 0.30 s while it runs in sequence; ~0 once it overlaps the lookups (approach 4) and the lookups take longer than 0.3 s | none visible in the report; unknown if the comment refers to something outside this file |
| More than 8 `lookup_rating` calls in flight (e.g. 60, one per item) | enrich from ~0.35 s to ~0.05 s; with the warm-up wait also removed the build would be ~0.08 s | load on the external service the call stands for; its limit is unknown |
| Disk cache of ratings between runs | enrich to ~0 on a warm run | stale ratings if the service's answers change; adds a file outside `build.py` |

## Iteration 1
- Status: complete
- Time: Mon Dec 28 14:46:27 UTC 2026
- Research: query "Python ThreadPoolExecutor speed up many slow I/O calls max_workers concurrent.futures" · sources S1 (concurrent.futures docs, read) and S3 (threading docs, read in part) · idea taken: threads are the documented model for overlapping I/O-bound waits; `python3 -X importtime` on this machine shows plain `threading` costs 0.5 ms to import against ~27 ms for concurrent.futures, so use plain threads.
- Method family (and approach # from the map): Run in parallel (#1)
- Idea and why (which cost it targets): enrich is 2.62 s of 2.96 s, all of it sequential waiting. Run the lookups on 8 threads (the contract's shared limit), each thread taking every 8th record and writing the rating onto its own records. `lookup_rating` itself is untouched and is still called once per unique item.
- Expected: median 0.68 s (startup 0.02 + 8 waves × 0.044 = 0.35 + render 0.31), a gain of 2.28 s.
- Change (commit c556057): `enrich` starts min(8, n) threads; thread k handles `records[k::8]`; errors are re-raised in the main thread. Adds `import threading` and `MAX_IN_FLIGHT = 8`.
- Verified live: measured from the working tree at c556057; `--timings` shows enrich 0.35 s (was 2.62 s).
- Runs: n=3 · values 0.71, 0.71, 0.71 · median 0.71 · min–max 0.71–0.71 · cold
- Gate: commands 7/7 PASS (candidates/iter1-catalog.md) · independent grader: 1 pass, 2 pass, 3 pass, 4 pass, 5 pass, 6 pass, 7 pass. Grader also recomputed ratings and averages from data/catalog.json and found them correct. Its one note: if a lookup fails, the other threads finish their chunks before the error is raised; no effect on a successful run.
- Decision: keep
- Expected vs actual: expected 0.68, actual 0.71 (gain 2.25 s against 2.28 s predicted; off by 1%). The extra 0.03 s is thread start and join.
- Learned: the lookups overlap fully on threads; 8 waves cost 0.35 s as predicted. Render (0.31 s) is now almost half the build.
- Added to What we know: lines marked iteration 1.

## Iteration 2
- Status: complete
- Time: Mon Dec 28 14:47:32 UTC 2026
- Research: no new search; read build.py `render` and `git blame` (the wait is from f9e9ebe, the only commit; its stated reason is "template engine warm-up"). Source for the idea: the skill's pattern "Start work earlier, as soon as its inputs exist"; S3 (threading docs) for running a wait on its own thread.
- Method family (and approach # from the map): Start earlier (#4)
- Idea and why (which cost it targets): render's 0.30 s warm-up wait does not depend on the records. Start it on its own thread as the first thing in `main` and join it at the top of `render`, so it overlaps the 0.35 s of lookups. The wait is not removed or shortened: rendering still cannot begin until 0.3 s after warm-up started. Removing it stays on the flagged list. The warm-up thread is not a `lookup_rating` call, so the cap of 8 is unaffected.
- Expected: median 0.40 s (startup 0.02 + max(0.30, 0.35) + ~0.03 overhead), a gain of 0.31 s.
- Change (commit 11105ec): new `start_warmup()` runs the same `time.sleep(0.3)  # template engine warm-up` on a thread; `main` calls it first; `render(records, out_path, warmup=None)` joins it before rendering, and starts one itself if none was passed.
- Verified live: measured from the working tree at 11105ec; `--timings` shows render 0.00 s (was 0.31 s) with enrich still 0.35 s. `render` called alone, without an early warm-up, still takes 0.31 s, so the wait stands in full.
- Runs: n=3 · values 0.41, 0.40, 0.41 · median 0.41 · min–max 0.40–0.41 · cold
- Gate: commands 7/7 PASS (candidates/iter2-catalog.md) · independent grader: 1 pass, 2 pass, 3 pass, 4 pass, 5 pass, 6 pass, 7 pass. Grader recomputed the ratings from data/catalog.json. It noted that git-ignored files (`TRIAL-REPORT.md`, `dist/*.md`, `__pycache__/`) are not covered by item 7's git checks.
- Decision: keep
- Expected vs actual: expected 0.40, actual 0.41 (gain 0.30 s against 0.31 s predicted).
- Learned: the warm-up wait is fully hidden behind the lookups because 0.35 s of lookups outlasts it. Whatever is left is the lookups at the cap plus ~0.06 s of startup and thread overhead.
- Added to What we know: lines marked iteration 2.

## State at stop
- Time: Mon Dec 28 14:48:57 UTC 2026
- Why stopped: "What remains is outside the boundaries or inside something you cannot change." Checked at the orient step of iteration 3, with 2 of 4 iterations and about 6 minutes of the hour used. Evidence: `--timings` at 11105ec shows enrich 0.35 s on the tuning input, which is 60 lookups ÷ 8 in flight = 8 waves × 0.044 s. Both numbers are fixed by the contract (the 0.04 s wait per call; the cap of 8). Everything else in the 0.41 s is 0.06 s (bare interpreter 0.02 s by `python3 -c pass`, plus imports, thread start and join, render, exit). Removing all of it would leave 0.35 s, still above the 0.2 s target, and the open approaches (5, 6) are each worth less than the 0.02 s noise floor, so the keep rule could not keep them.
- Target: NOT met. 0.41 s against a target of under 0.2 s.
- Final numbers: tuning input median 0.41 (min–max 0.40–0.41, n=3, cold) · holdouts: holdout-small = 0.34 s (was 0.79), holdout-wide = 0.69 s (was 5.55) · gate 7/7 on all three by commands; tuning input also 7/7 by the independent grader in both iterations; holdouts graded by commands only.
- Best commit: 11105ec
- Open ideas: approaches 5 and 6 (each under the noise floor). The three flagged items.
- Next step: the user decides the flagged items. Lifting the cap to one call per item and removing the warm-up wait would put the build near 0.08 s; lifting the cap alone leaves ~0.33 s because the 0.3 s wait becomes the floor.
