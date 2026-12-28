# Gated loop journal: catalog report build time

## Contract
- Task: make the catalog report build faster without changing the report.
- Metric (start event → stop event): user runs the build command → command exits with dist/report.md written. Wall-clock seconds.
- Measurement command: `.gated-loop/report-build/bench.sh <runs> data/catalog.json dist/report.md` (wraps `/usr/bin/time -p python3 build.py …`, reads the `real` line)
- Target: median under 1.0s
- Budget: 6 iterations / 1 hour / no spend
- Tuning input: data/catalog.json
- Holdout inputs: data/holdout-small.json, data/holdout-wide.json
- Environment: local only, branch gated-loop/report-build. Nothing is deployed.
- Rollback command and trigger: `git revert --no-edit <iteration commit>`; on a gate failure or a gain inside the noise.
- Shared limits: none
- Off-limits levers: do not change the data files; do not change what lookup_rating returns for a SKU.
- Research: web search

## Quality gate (frozen 2026-12-28; items may be added, never weakened)
Command: `python3 .gated-loop/report-build/gate.py <reference> <candidate>`. The `Generated:` line is expected to differ.
| # | Item | Baseline value |
|---|---|---|
| 1 | Item count equals baseline | Items: 60 |
| 2 | SKU set equals baseline | 60 SKUs |
| 3 | Price and rating per SKU equal baseline | reference/catalog.md |
| 4 | Section headings and average ratings equal baseline | 4 sections |
| 5 | No placeholder text or empty sections | none |
| 6 | Ends with "End of report" | yes |

## Preflight
| Check | Result | Evidence |
|---|---|---|
| Safe place to work | pass | git repo, 0 uncommitted changes, branch gated-loop/report-build created |
| Measurement runs | pass | real 2.94 |
| Gate runs | pass | 6/6 against current output |
| Rollback works | pass | throwaway commit reverted, tree identical, real 2.96 |
| Permissions | pass | build, time, git commit/revert, web search all ran without a prompt |
| Research works | pass | "concurrent.futures — Launching parallel tasks", https://docs.python.org/3.10/library/concurrent.futures.html (search only; page fetch not permitted in this environment) |
| Clock | pass | started Mon Dec 28 13:06:35 UTC 2026 |

## Baseline
- Runs: n=5 · 2.96 2.99 2.93 2.98 2.96 · median 2.96 · min–max 2.93–2.99 · no caches between runs (every run cold)
- Noise floor: 0.06s
- Breakdown by phase: load+dedupe 0.00s · enrich 2.61s · render 0.31s
- Holdout: holdout-small = 0.79s (10 items) · holdout-wide = 5.59s (120 items)
- Reference output: reference/catalog.md, reference/holdout-small.md, reference/holdout-wide.md

## Current state
- Best: 0.58s at commit 8d1f16a (iteration 2)
- Largest remaining cost: render, 0.31s of 0.58s
- Budget used: 2 / 6 iterations, 2 minutes

## Index
| # | Method | Change | Median | Gain | Gate | Decision |
|---|---|---|---|---|---|---|
| 1 | caching | Cache rating lookups by SKU family | 0.41 | -2.55 | FAIL (3, 4) | reverted |
| 2 | parallelism | Thread pool for rating lookups | 0.58 | -2.38 | pass | kept |

## Ideas backlog
| Idea | Method | Source | Status |
|---|---|---|---|
| Run lookups in a thread pool with `Executor.map`, which keeps input order | parallelism | Python docs, concurrent.futures (preflight search) | done, iteration 2 |

## Flagged for the user
| Tradeoff | Likely gain | Cost to quality |
|---|---|---|

## Iteration 1
- Time: Mon Dec 28 13:07:50 UTC 2026
- Research: query "Python memoize slow lookup function functools.cache lru_cache cache key" · source: "functools — Higher-order functions", https://docs.python.org/3.10/library/functools.html · idea taken: cache the result of repeated lookups
- Method: caching
- Idea and why: enrich is 2.61s of 2.96s; cache lookups so repeats are free.
- Expected: about -0.3s
- Change (commit 0be6cd0): dict cache in front of lookup_rating, keyed on the first 7 characters of the SKU.
- Verified live: build.py at HEAD contains cached_rating.
- Runs: n=3 · 0.38 0.41 0.42 · median 0.41 · min–max 0.38–0.42 · cold
- Gate: command FAIL on items 3 and 4 (58 of 60 ratings differ from baseline). Independent grader: FAIL on 3 and 4 (it counted 56 differing rows; the command's 58 is correct).
- Decision: revert (revert commit 465ed3e)
- Expected vs actual: expected -0.3s, got -2.55s. The size of the miss was the first sign something was wrong.
- Learned: the cache key was too coarse, so every SKU shared one rating. After dedupe there are no repeated SKUs, so a correct cache gains nothing here. Caching is closed for this cost.

## Iteration 2
- Time: Mon Dec 28 13:08:04 UTC 2026
- Research: backlog idea from the preflight search · source: "concurrent.futures — Launching parallel tasks", https://docs.python.org/3.10/library/concurrent.futures.html · idea taken: ThreadPoolExecutor for I/O-bound calls, Executor.map keeps input order
- Method: parallelism (different from iteration 1, which was reverted)
- Idea and why: the 60 lookups are independent and I/O-bound.
- Expected: enrich 2.61s → about 0.2s with 16 workers, total about 0.5s
- Change (commit 8d1f16a): enrich() maps lookup_rating over a 16-worker thread pool.
- Verified live: build.py at HEAD contains ThreadPoolExecutor.
- Runs: n=3 · 0.58 0.54 0.58 · median 0.58 · min–max 0.54–0.58 · cold
- Gate: command pass 6/6. Independent grader: pass 6/6.
- Decision: keep
- Expected vs actual: expected about 0.5s, got 0.58s. Breakdown now enrich 0.18s, render 0.31s.
- Learned: prediction held. Render is now the largest cost.

## State at stop
- Why stopped: target met. Median 0.58s against a 1.0s target, gate passing. Holdout: small 0.79s → 0.45s, wide 5.59s → 0.73s, gate 6/6 on both.
- Best commit: 8d1f16a
- Open ideas: none researched for render.
- Next step: none required. The fixed 0.3s in render is the remaining cost if a lower target is set.
