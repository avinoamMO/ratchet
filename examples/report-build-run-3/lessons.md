# Ratchet lessons

## Run: report-speed · 2026-12-28
- Metric: wall-clock seconds of `python3 build.py data/catalog.json dist/report.md` (`/usr/bin/time -p`, `real`). Baseline 2.96 s (2.94–2.96). Result 0.41 s (0.40–0.41) at commit 11105ec on branch `ratchet/report-speed`. Target of under 0.2 s not met. Stopped after 2 of 4 iterations: what remained was outside the boundaries.

### What worked
- 8 plain `threading` threads for the `lookup_rating` calls, thread k taking `records[k::8]`: 2.96 → 0.71 s (−2.25 s).
- Starting the 0.3 s template warm-up wait at program start so it overlaps the lookups (wait kept in full): 0.71 → 0.41 s (−0.30 s).

### What failed and why
- Nothing was reverted. Not tried because measurement ruled them out first: `concurrent.futures` (import ~27 ms) and `asyncio` (import ~62 ms) against 0.5 ms for `threading`; process pool (spawn cost exceeds the 0.04 s waits); batching (`lookup_rating` takes one SKU).

### What we know about this system
- The build is lookups + warm-up wait; load, dedupe and the rendering itself are under 0.01 s together.
- Each lookup costs ~0.044 s, not 0.040 (sleep overshoot). With a cap of N in flight, enrich = ceil(items / N) × 0.044 s.
- With the warm-up overlapped, build time ≈ 0.06 s + max(0.30, enrich). Small inputs sit on the 0.3 s wait (holdout-small: 0.34 s).
- Runs are stable to 0.02 s; `time -p` resolves 0.01 s. Nothing caches between runs.
- Bare interpreter startup is ~0.02 s; the measurement command is fixed, so interpreter flags are out of reach.

### Gate items worth reusing
- `python3 .ratchet/report-speed/gate.py <reference.md> <candidate.md>`: 7 items (same ids and `Items:` line; same rows; same sections and averages; identical apart from `Generated:`; placeholder scan; truncation; `lookup_rating` source and `data/` unchanged since f9e9ebe). References for all three inputs are in `.ratchet/report-speed/reference/`.

### Flagged and left for the user
- Remove `time.sleep(0.3)  # template engine warm-up`: worth 0.3 s only on small inputs or once the cap is lifted.
- More than 8 `lookup_rating` calls in flight: one per item would cut enrich from 0.35 s to ~0.05 s. The cap of 8 was the loop's own default; the user never gave a limit.
- Disk cache of ratings between runs: enrich to ~0 on warm runs, at the risk of stale ratings.
