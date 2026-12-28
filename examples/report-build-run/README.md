# One real run of the skill on the example project

These are the files an agent produced while following an earlier version of the skill on [`../report-build`](../report-build). The only edit is the skill's name, which changed after the run, so paths that read `.ratchet/` were written under the old name. That version had no survey phase, so this journal has no approach map and no "What we know" section.

| | Median build time | Gate |
|---|---|---|
| Baseline (5 runs) | 2.96 s (2.93 to 2.99) | reference |
| Iteration 1: cache the rating lookups | 0.41 s | **failed**, reverted |
| Iteration 2: run the lookups in a thread pool | 0.58 s | passed 6 of 6, kept |

Target: under 1.0 s. Holdouts after iteration 2: 0.79 s to 0.45 s and 5.59 s to 0.73 s, gate passing on both.

## What to know before you trust this

- It is a small test project built for testing the skill, not a production system.
- **The bad change in iteration 1 was planted.** We wrote a cache with a key that was too coarse, on purpose, to check that the gate rejects a change that makes the number better and the output wrong. It did: 58 of 60 ratings were wrong, and the run was 7 times faster.
- The independent grader also failed iteration 1, but it miscounted (56 wrong rows, not 58). The skill now says the gate commands are the authority on counts.
- In this run the agent wrote both journal entries at the end, not after each iteration. That was a mistake. The skill now requires each entry to be opened before the change and closed before the next iteration, which is why this journal has no `Status` lines.
- The run took about two minutes of wall-clock time, because one build takes three seconds. We did not record token use.

## Files

- `journal.md`: the loop's journal, with the contract, gate, preflight results, baseline and both iterations.
- `gate.py`: the gate the agent wrote during preflight. `python3 gate.py <reference report> <new report>` prints pass or fail for six items and exits 1 on any failure.
- `bench.sh`: runs the build several times and prints the median.
- `iteration-1-rejected.diff`: the planted cache.
- `iteration-2-kept.diff`: the thread pool.
- `build.after.py`: `build.py` after iteration 2.

## Check it yourself

From the repository root:

```sh
cd examples/report-build
python3 build.py data/catalog.json dist/reference.md
cp ../report-build-run/build.after.py /tmp/build_after.py
python3 /tmp/build_after.py data/catalog.json dist/after.md
python3 ../report-build-run/gate.py dist/reference.md dist/after.md
```

All six items should pass, and the second build should take about half a second.
