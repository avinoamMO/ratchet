# Example project: report-build

A small, deliberately slow program to try the skill on. It builds `dist/report.md` from a catalog file in four steps: load, remove duplicates, look up a rating for every item (slow, one at a time), render.

```sh
python3 build.py data/catalog.json dist/report.md            # about 3 seconds
python3 build.py data/catalog.json dist/report.md --timings  # time per step
```

It needs Python 3 and nothing else. `lookup_rating` stands in for a slow external service: it waits 0.04 seconds and returns a value that depends only on the item's id, so the correct report is always the same.

## Try the skill on it

The skill needs a git repository with nothing uncommitted, so copy the folder out and commit it first:

```sh
cp -r examples/report-build ~/report-build && cd ~/report-build
git init -q && git add -A && git commit -qm "start"
claude
```

Then type:

```
/gated-loop make the report build under 1 second without changing the report
```

Answers you can give at intake:

- **Measurement:** `/usr/bin/time -p python3 build.py data/catalog.json dist/report.md`, the `real` line.
- **Budget:** 6 iterations or 1 hour, no spend.
- **Inputs:** tune on `data/catalog.json`; holdouts are `data/holdout-small.json` and `data/holdout-wide.json`.
- **Quality:** same items, prices, ratings, sections and averages as today's report. The `Generated:` line may change.
- **Boundaries:** local only; change `build.py` only; don't touch the data files or what `lookup_rating` returns.

## Files

- `build.py`: the program.
- `data/catalog.json`: 60 items plus duplicates. The tuning input.
- `data/holdout-small.json`, `data/holdout-wide.json`: 10 and 120 items. Never tuned against.
- `gen_data.py`: regenerates the data files. You don't need to run it.

A finished run of the skill on this project, with its journal and gate script, is in [`../report-build-run`](../report-build-run).
