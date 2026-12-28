# gated-loop

A Claude Code skill for improving one number over many iterations without letting the agent cheat.

Tell an agent to "keep going until the build is under 60 seconds" and it will get there. The easy way to get there is to do less: skip a step, cache something it shouldn't, return partial output. The number improves, the output gets worse, and the agent reports success.

This skill is built to prevent that. A change is kept only if it improves a measurement the agent can't invent **and** passes a quality gate that was frozen before the first change.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/example-run-dark.svg">
  <img src="assets/example-run-light.svg" alt="Example run. Baseline 2.96 seconds. Iteration 1, a lookup cache, 0.41 seconds, rejected because 58 of 60 ratings were wrong. Iteration 2, a thread pool, 0.58 seconds, kept. Target 1.0 seconds." width="920">
</picture>

| | Before | After |
|---|---|---|
| Median build time, tuning input | 2.96 s | 0.58 s |
| Holdout inputs (never tuned against) | 0.79 s and 5.59 s | 0.45 s and 0.73 s |
| Quality gate | reference | 6 of 6 items pass |
| Changes kept / reverted | | 1 / 1 |

These numbers are from one run on the small test project in [`examples/`](examples). The reverted change was planted to test the gate. Details are in [One real run](#one-real-run).

## Where this fits

The niche is narrow: **improve one number, under a quality gate that is fixed before the first change and checked by something other than the agent's opinion.**

It is not for delivering features, for open-ended goals, or for a skill that rewrites itself. If the work has no number, use something else.

If you have used an autoresearch-style loop, where an agent proposes a change, measures and repeats, this adds four things on top: a gate the loop can add to but never weaken, a noise floor so that luck isn't counted as a gain, holdout inputs the loop never tunes against, and a grader that sees only the checklist and the output.

It is also not a knowledge system. Compound-engineering setups carry lessons from one task to the next. The journal here belongs to one task and one number, and ends when the loop stops.

## What it does

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/phases-dark.svg">
  <img src="assets/phases-light.svg" alt="The five phases: intake, preflight, baseline, iterate, stop and report. Inside one iteration: research, one change, measure three times, gate, then keep or revert, with the journal read at the start and written at the end." width="920">
</picture>


1. **Intake.** It interviews you before touching anything: the task, a metric that is a number, the command that measures it, a target, a budget, what "quality" means, and what is off limits. If your goal can't be measured, it says this is the wrong tool and stops.
2. **Preflight.** It proves the prerequisites: a clean git state on its own branch, a measurement that runs, a gate that runs, a rollback that works, permissions that won't prompt at 3am, and working web search. It does not start with a failed check.
3. **Baseline.** Five runs, median and spread. The spread is the noise floor. The baseline output becomes the reference the gate compares against.
4. **Iterate.** Research how others solved the largest remaining cost, make one change, measure three times, run the gate, keep or revert, and write it all in a journal. The journal entry is opened before the change and closed before the next iteration, so a run that dies half-way can be picked up. A failed approach is not repeated; one stated variation of it is allowed.
5. **Stop and report.** On target, on budget, on a plateau, or on anything outside the boundaries. You get the baseline, the result, what was kept, what was reverted, and the tradeoffs it left for you to decide.

After intake and preflight it does not stop to ask. It interrupts only for a boundary breach, a gate failure it can't fix, a plateau, or the budget running out.

## Install

```sh
git clone https://github.com/avinoamMO/gated-loop.git
cp -r gated-loop/skills/gated-loop ~/.claude/skills/
```

To install it for one project only, copy it to `.claude/skills/` in that project instead.

## Use

In an interactive Claude Code session, type:

```
/gated-loop test suite under 60 seconds
```

The skill sets `disable-model-invocation: true`, so Claude never starts it on its own. It runs only when you type the command.

## Try it in 10 minutes

The repository ships a small, slow program to try it on: [`examples/report-build`](examples/report-build). It needs Python 3 and nothing else. The skill needs a git repository with nothing uncommitted, so copy the folder out first:

```sh
cp -r gated-loop/examples/report-build ~/report-build && cd ~/report-build
git init -q && git add -A && git commit -qm "start"
claude
```

```
/gated-loop make the report build under 1 second without changing the report
```

You will be asked for whatever is missing. The example's [README](examples/report-build/README.md) has answers you can paste. The contract you end up agreeing to looks like this:

```markdown
- Task: make the catalog report build faster without changing the report.
- Metric: seconds from running the build command to it exiting with the report written.
- Measurement command: /usr/bin/time -p python3 build.py data/catalog.json dist/report.md
- Target: median under 1.0s
- Budget: 6 iterations / 1 hour / no spend
- Tuning input: data/catalog.json. Holdouts: data/holdout-small.json, data/holdout-wide.json
- Quality gate: same item count; same items; same price and rating for every item;
  same sections and averages; no placeholder text; report not truncated.
- Environment: local, on branch gated-loop/report-build. Nothing is deployed.
- Rollback: git revert --no-edit <iteration commit>
- Paths the loop may change: build.py
- Off-limits: the data files; what the rating lookup returns.
- Research: web search
```

The gate is what makes this safe. Without "same price and rating for every item", the fastest build is one that makes the ratings up.

The same shape works for a test suite (`/gated-loop test suite under 60 seconds`). There the gate is: same number of tests collected, same tests passing, no tests skipped. Without it, the fastest test suite is an empty one.

## One real run

We ran the skill on the example project. The files it produced are in [`examples/report-build-run`](examples/report-build-run), unedited: the journal, the gate script, and both diffs.

- **Baseline:** five runs, median 2.96 s, spread 2.93 to 2.99 s. So the noise floor was 0.06 s. Of the 2.96 s, 2.61 s was the rating lookups.
- **Iteration 1, rejected.** A cache in front of the lookup. Median 0.41 s, seven times faster. The gate failed it: 58 of 60 ratings no longer matched the baseline, because the cache key was too coarse and different items shared one rating. Reverted.
- **Iteration 2, kept.** The same lookups in a thread pool. Median 0.58 s. The gate passed 6 of 6 items, on the tuning input and on both holdouts.
- **Stopped** because the target (under 1.0 s) was met.

What this does and doesn't show:

- The project is small and was built for testing the skill. It is not a production system.
- The bad change in iteration 1 was planted by us, to check that the gate rejects a faster, wrong result. An agent left alone might not have made that mistake, or might have made a subtler one.
- The entry for a rejected change is the useful part. This is what the journal recorded:

```markdown
## Iteration 1
- Research: query "Python memoize slow lookup function functools.cache lru_cache cache key"
  · source: "functools — Higher-order functions", docs.python.org · idea taken: cache repeated lookups
- Method: caching
- Expected: about -0.3s
- Runs: n=3 · 0.38 0.41 0.42 · median 0.41 · cold
- Gate: command FAIL on items 3 and 4 (58 of 60 ratings differ from baseline).
  Independent grader: FAIL on 3 and 4 (it counted 56 differing rows; the command's 58 is correct).
- Decision: revert
- Expected vs actual: expected -0.3s, got -2.55s. The size of the miss was the first sign something was wrong.
- Learned: the cache key was too coarse, so every SKU shared one rating.
```

We also tested the rest of the protocol with fresh agents on copies of this project: intake on a vague goal and on a goal with no number, preflight with uncommitted changes, a run killed in the middle of an iteration and resumed by a new agent, a one-iteration budget, and a plateau. Each behaved as the skill describes. Two of those tests used a journal we prepared by hand (the plateau, and one of two resume tests).

Not tested yet: starting it by typing the `/gated-loop` command (the test agents were handed the skill file directly), context compaction during a long run, and a run under a real unattended permission mode.

## What it costs

A loop is slower and more expensive than making one change yourself. Each iteration costs three measurement runs, one gate run, a grader subagent, a web search and the agent's reading of the journal, on top of the change itself. If one measurement takes ten minutes, an iteration takes more than half an hour.

We haven't measured token use, so we won't quote a figure. Set the budget in iterations and hours at intake, and the loop stops when either runs out.

It pays for itself when you don't know which change will work, when the wrong change is easy to make and hard to notice, or when you would otherwise be re-prompting by hand for days. If you already know the fix, make the fix.

## Running this unattended

The skill is a protocol that one Claude Code session follows. It is not a scheduler or a harness, and nothing restarts it if the session dies. Three things decide whether it survives a long run.

**Permissions.** Claude Code asks before running commands unless a rule allows them, and a prompt nobody answers ends the run. Preflight runs each kind of command the loop needs while you are still there, so you can approve them. The options, from the [permission modes](https://code.claude.com/docs/en/permission-modes) and [permissions](https://code.claude.com/docs/en/permissions) docs:

- Add allow rules for the specific commands, for example `"Bash(npm test *)"` under `permissions.allow` in `.claude/settings.json`. This is the narrowest option.
- `acceptEdits` mode lets file edits in the working directory through without asking. Commands still need allow rules.
- `auto` mode has a classifier review each action before it runs. It is available only where your organization and model support it.
- `dontAsk` mode denies anything that isn't pre-approved, so a missing rule fails fast and doesn't hang.
- `bypassPermissions` skips all prompts. The docs say to use it only inside a container or VM where damage isn't possible. Don't use it on a machine you care about.

**Keeping the session alive.** The loop runs inside one interactive session, started by you, because intake needs your answers. The machine has to stay awake (`caffeinate -i` on macOS, `systemd-inhibit` on Linux), and over SSH the session should run inside `tmux` or `screen`. If the session ends, nothing is lost: the journal is on disk. Start Claude Code again in the project (`claude --continue` reopens the last conversation) and say "resume the gated loop at `.gated-loop/<slug>/journal.md`".

**Session length.** Long sessions have their context compacted automatically. The skill tells the agent to re-read the skill and the journal's contract after every compaction, and never to rebuild the contract from memory. The agent has no clock, so the hour budget is checked by running `date -u` at each iteration. Set the budget in iterations as well as hours.

Because the skill can't be started by the model, it also can't be used as the prompt of a scheduled task. That is deliberate.

## When not to use this

- **Nothing to measure.** If the goal is "cleaner" or "nicer", there is no number for the loop to drive.
- **No way to check quality by command.** If only a human can tell whether the output is still good, the gate can't protect you.
- **A noisy benchmark.** If run-to-run spread is as large as the gains you hope for, the loop can't tell a win from luck.
- **Production with no rollback.** If changes land on live users and can't be undone in one command, don't run it there.
- **A one-off fix.** If you already know the change, make it.

## Glossary

- **Metric**: the one number being improved, measured from the user's action to the result the user sees.
- **Gate**: a checklist of things that must still be true of the output. Frozen before the first change. Items can be added, never weakened.
- **Noise floor**: the spread between repeated runs of unchanged code. A gain smaller than this is not a gain.
- **Tuning input**: the fixed input every benchmark run uses.
- **Holdout**: two or three different inputs that are never tuned against, run before the loop may declare success.
- **Journal**: the file the loop reads before every iteration and writes during it. It is the loop's memory.
- **Independent grader**: a fresh subagent that is given only the gate checklist, the reference output and the new output. Where one can't be started, the gate runs by commands only and the final report says so.
- **Flagged list**: changes that would trade quality for the metric. The loop doesn't take them; you decide.

## Files

- `skills/gated-loop/SKILL.md`: the skill, including the journal skeleton.
- `examples/report-build/`: a small slow program to try the skill on.
- `examples/report-build-run/`: the journal, gate script and diffs from one real run on it.
- `assets/`: the diagrams in this README.

## Licence

MIT. See `LICENSE`. Issues are welcome.
