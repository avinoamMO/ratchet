# Ratchet lessons (project report-build)

## Run: report-speed, 2026-12-28
- Metric: wall-clock `real` of `/usr/bin/time -p python3 build.py data/catalog.json dist/report.md`. Baseline median 2.97 s (2.94-3.00). Result median 0.08 s (0.08-0.10). Holdouts: small 0.78 -> 0.08 s, wide 5.56 -> 0.08 s.
- Worked:
  - ThreadPoolExecutor(max_workers=len(records)) around lookup_rating: -2.55 s (enrich 2.62 -> 0.05 s). Output identical.
  - Deleting the dead `time.sleep(0.3)` "template engine warm-up" in render: -0.34 s. Output identical.
- Failed / not tried: nothing failed. Not tried (expected inside noise): lazy imports, per-category grouping, ProcessPool, overlapping with load.
- What we know about this system:
  - Cost was 2.62 s sequential lookups (60 x 0.04 s) + 0.30 s sleep + 0.02 s Python start. The floor with the 0.04 s wait kept is ~0.07 s.
  - A thread pool must have one worker per item; the default (min(32, cpu+4)) would have been too few for the 0.2 s target.
  - Nothing caches between runs, so cold and warm are the same.
  - lookup_rating is deterministic per id, so parallelising it does not change output.
- Gate items worth reusing: `python3 .ratchet/report-speed/gate.py <reference> <candidate>` (ids/count, price+rating rows, sections+averages, placeholder scan, not truncated, whole file equal except `Generated:`). Reference outputs in .ratchet/report-speed/reference/.
- Flagged and left for the user: disk cache of ratings across runs (about -2.6 s on top, but skips the lookup; stale-data risk). Confirm the render sleep had no hidden purpose.
- Process notes: no fetch tool and no subagents were available, so no source page was read and the gate was graded by commands only.
