# Ratchet

**Stop prompting Claude to make it better. Give it a KPI and a journal, and it gets smarter every round.**

Ratchet is a Claude Code skill for improving one number: a latency, a build time, a test-suite time, a cost, an SLA. Each round it reads how others solved the problem, tries a different approach, writes down what it learned about your system, and keeps the change only if quality holds.

A ratchet turns one way and holds. Each round builds on the last, and nothing slips back past the gate.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/phases-dark.svg">
  <img src="assets/phases-light.svg" alt="The six phases: intake, preflight, baseline, survey, iterate, report. Inside one iteration: research the next approach, one change, measure three times, gate, then keep or revert. The journal holds the approach map, every result and a growing list of what we know, and is read at the start of each round." width="920">
</picture>

## How it learns

- **It surveys before it changes anything.** After measuring the baseline, it reads documentation, performance guides and engineering write-ups for the costs it measured, and writes an **approach map**: five to ten candidate approaches grouped by method family (remove work, cache, run in parallel, batch, and so on), each with its source, expected gain and risk to quality.
- **It tries different approaches on purpose.** It works through the map family by family. It does not spend more than two rounds in a row on one family unless that family is still paying, and it does not repeat an approach that failed.
- **It keeps a list called "What we know".** Every round adds what was established about your system: what moves the number, what doesn't, which constraints turned up. The list is short, has no duplicates, and is re-read at the start of every round.
- **It leaves lessons behind.** At the stop it writes `.ratchet/lessons.md`: what worked, what failed and why, and which quality checks are worth reusing. The next run on the same project reads it first and tells you what it is carrying over.

## What it does, phase by phase

1. **Intake.** It reads the lessons from any earlier run, then agrees a contract with you before touching anything. It asks for the three things only you can decide: the metric, the target, and what must stay true of the output. For the rest (budget, inputs, boundaries) it proposes conservative defaults, marks them as defaults, and you correct what you disagree with. If your goal can't be measured, it says this is the wrong tool and stops.
2. **Preflight.** It proves the prerequisites: a clean git state on its own branch, a measurement that runs, a gate that runs, a rollback that works, permissions that won't prompt at 3am, and working web search. It does not start with a failed check.
3. **Baseline.** Five runs, median and spread. The spread is the noise floor. The baseline output becomes the reference the gate compares against.
4. **Survey.** It reads how others solved this kind of problem and writes the approach map and the first lines of "What we know".
5. **Iterate.** Pick the next approach from the map, make one change, measure three times, run the gate, keep or revert, and update the journal. The journal entry is opened before the change and closed before the next iteration, so a run that dies half-way can be picked up.
6. **Stop and report.** On target, on budget, on a plateau, or on anything outside the boundaries. You get the baseline, the result, what was kept, what was reverted, the tradeoffs it left for you to decide, and the lessons file.

After intake and preflight it does not stop to ask. It interrupts only for a boundary breach, a gate failure it can't fix, a plateau, or the budget running out.

## Why you can trust the result: the gate

Tell an agent to "keep going until the build is under 60 seconds" and it will get there. The easy way to get there is to do less: skip a step, cache something it shouldn't, return partial output. The number improves, the output gets worse, and the agent reports success.

So a change is kept only if it improves a measurement the agent can't invent **and** passes a quality gate that was fixed before the first change. In our test run, the fastest result was the wrong one:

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

If you have used an autoresearch-style loop, where an agent proposes a change, measures and repeats, this adds a survey and a rotation through approaches, plus four safeguards: a gate the loop can add to but never weaken, a noise floor so that luck isn't counted as a gain, holdout inputs the loop never tunes against, and a grader that sees only the checklist, the reference output and the new output.

It compounds knowledge, but narrowly. Compound-engineering setups carry lessons across every kind of task in a codebase. Ratchet learns about one system and the numbers you point it at: the journal belongs to one run, and the lessons file carries over to the next run on the same project.

## Install

```sh
git clone https://github.com/avinoamMO/ratchet.git
cp -r ratchet/skills/ratchet ~/.claude/skills/
```

To install it for one project only, copy it to `.claude/skills/` in that project instead.

## Use

In an interactive Claude Code session, type:

```
/ratchet test suite under 60 seconds
```

The skill sets `disable-model-invocation: true`, so Claude never starts it on its own. It runs only when you type the command.

## Try it in 10 minutes

The repository ships a small, slow program to try it on: [`examples/report-build`](examples/report-build). It needs Python 3 and nothing else. The skill needs a git repository with nothing uncommitted, so copy the folder out first:

```sh
cp -r ratchet/examples/report-build ~/report-build && cd ~/report-build
git init -q && git add -A && git commit -qm "start"
claude
```

```
/ratchet make the report build under 1 second without changing the report
```

You will be asked for whatever is missing. The example's [README](examples/report-build/README.md) has answers you can paste. The contract you end up agreeing to looks like this:

```markdown
- Slug: report-build
- Task: make the catalog report build faster without changing the report.
- Metric: seconds from running the build command to it exiting with the report written.
- Measurement command: /usr/bin/time -p python3 build.py data/catalog.json dist/report.md
- Target: median under 1.0s
- Budget: 6 iterations / 1 hour / no spend
- Tuning input: data/catalog.json. Holdouts: data/holdout-small.json, data/holdout-wide.json
- Quality gate: same item count; same items; same price and rating for every item;
  same sections and averages; no placeholder text; report not truncated.
- Environment: local, on branch ratchet/report-build. Nothing is deployed.
- Rollback: git revert --no-edit <iteration commit>
- Shared limits: none
- Paths the loop may change: build.py
- Off-limits: the data files; what the rating lookup returns.
- Research: web search
```

The gate is what makes this safe. Without "same price and rating for every item", the fastest build is one that makes the ratings up.

The same shape works for a test suite (`/ratchet test suite under 60 seconds`). There the gate is: same number of tests collected, same tests passing, no tests skipped. Without it, the fastest test suite is an empty one.

## One real run

We ran an earlier version of the skill on the example project, to test the gate. The files it produced are in [`examples/report-build-run`](examples/report-build-run): the journal, the gate script, and both diffs. Only the skill's name has been changed in them.

- **Baseline:** five runs, median 2.96 s, spread 2.93 to 2.99 s. So the noise floor was 0.06 s. Of the 2.96 s, 2.61 s was the rating lookups.
- **Iteration 1, rejected.** A cache in front of the lookup. Median 0.41 s, seven times faster. The gate failed it: 58 of 60 ratings no longer matched the baseline, because the cache key was too coarse and different items shared one rating. Reverted.
- **Iteration 2, kept.** The same lookups in a thread pool. Median 0.58 s. The gate passed 6 of 6 items, on the tuning input and on both holdouts.
- **Stopped** because the target (under 1.0 s) was met.

What this does and doesn't show:

- The project is small and was built for testing the skill. It is not a production system.
- The bad change in iteration 1 was planted by us, to check that the gate rejects a faster, wrong result. An agent left alone might not have made that mistake, or might have made a subtler one.
- The entry for a rejected change is the useful part. This is the journal entry, shortened:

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

## A second run: the survey, the map and the lessons

After adding the survey, "What we know" and the lessons file, we ran the skill again on a fresh copy of the same project, with a harder target (under 0.2 s) and a rule that the 0.04 s wait per lookup may not be touched. The journal and lessons file are in [`examples/report-build-run-2`](examples/report-build-run-2), unedited.

| | Median | Method family | Gate |
|---|---|---|---|
| Baseline | 2.97 s | | reference |
| Iteration 1: one thread per item for the lookups | 0.42 s | run in parallel | 6 of 6, kept |
| Iteration 2: remove a 0.3 s sleep that did nothing | 0.08 s | remove work | 6 of 6, kept |

Both holdouts ended at 0.08 s with the gate passing.

- **Approach map:** written after the baseline, before any change. Six approaches in four families, each with a source and an expected gain.
- **What we know:** five lines after the survey, seven after iteration 1, eight at the stop. We checked this in the test project's git history, not in the agent's report. The repository holds only the final journal, so you can verify the eight. One line from the survey: the thread pool's default size would have run the lookups in five waves and missed the target, so the pool was sized to the item count on the first try.
- **Lessons picked up:** a second agent was started on the same project with a different goal ("use less memory"). It found the lessons file on the earlier run's branch, opened its first message with what it was carrying over, proposed reusing the gate, and warned that the thread pool from the last run might raise memory.

What this run does not show:

- **In the run itself, no source was opened and read.** The test agent had web search but no tool for opening pages. It marked all three sources `not read` in the journal, as the skill requires, and worked from search snippets and the code. We then ran the Survey phase once more in a session that could open pages: three pages opened (one of them only as a summary), and four of the six approaches on the resulting map came from page content, such as the thread pool's default size from the Python documentation. That is in [`survey-with-fetch.md`](examples/report-build-run-2/survey-with-fetch.md). It was run by the session that wrote the skill, not by a fresh agent, and it stops after the survey.
- The gate was graded by commands only. The test agents can't start the independent grader.
- Nothing failed in this run, so it shows rotation between two families but not recovery after a failure. The first run shows that.
- The agent removed a sleep whose comment gave a reason ("template engine warm-up") after finding no template engine in the code, and asked the user to confirm afterwards. We have since tightened the skill: a wait with any stated reason is flagged for you and left in, even when the reason looks wrong. We ran it again with a fresh agent under that rule: it left the sleep in, put it on the flagged list with its reasoning, tried two other approaches that gained nothing above the noise and reverted both, and stopped on the three-iteration budget at 0.41 s with the target missed. That is the intended result: the last 0.3 s is yours to decide.

## A third run: a real session

The first two runs were done by test agents that were handed the skill file. The third was an ordinary Claude Code session with a person answering intake. It is in [`examples/report-build-run-3`](examples/report-build-run-3).

- It opened and read five pages for the survey, and the independent grader ran on both iterations.
- It took the build from 2.96 s to 0.41 s and **missed the 0.2 s target**, stopping by itself after two of four iterations because what remained was outside its boundaries.
- It also showed four faults in the skill, which are fixed in this version and listed in that folder's README: too many intake questions, a default of the loop's own that decided the result, a wait with a stated reason that was moved, and a grader that could see the change. The fixes have not been re-run.

We also tested the rest of the protocol with fresh agents on copies of this project: intake on a vague goal and on a goal with no number, preflight with uncommitted changes, a run killed in the middle of an iteration and resumed by a new agent, a one-iteration budget, and a plateau. Each behaved as the skill describes. The transcripts of these tests, and of the lessons pickup above, are not in the repository; only the two journals, the lessons file and the survey are. Two of those tests used a journal we prepared by hand (the plateau, and one of two resume tests).

Not tested yet: the intake and grader changes made after the third run, starting the skill as a slash command in a new session (the third run's session read the skill file from disk), context compaction during a long run, and a run under a real unattended permission mode.

## What it costs

A loop is slower and more expensive than making one change yourself. The survey costs a handful of searches and page reads up front. Each iteration then costs three measurement runs, one gate run, a grader subagent, a web search and the agent's reading of the journal, on top of the change itself. If one measurement takes ten minutes, an iteration takes more than half an hour.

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

**Keeping the session alive.** The loop runs inside one interactive session, started by you, because intake needs your answers. The machine has to stay awake (`caffeinate -i` on macOS, `systemd-inhibit` on Linux), and over SSH the session should run inside `tmux` or `screen`. If the session ends, nothing is lost: the journal is on disk. Start Claude Code again in the project (`claude --continue` reopens the last conversation) and say "resume the ratchet run at `.ratchet/<slug>/journal.md`".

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
- **Journal**: the file the loop reads before every iteration and writes during it. It is the loop's memory for one run.
- **Approach map**: the list of candidate approaches from the survey, grouped by method family, each with a source.
- **Method family**: a kind of approach, such as caching, running in parallel or removing work.
- **What we know**: the journal's running list of findings about your system.
- **Lessons file**: `.ratchet/lessons.md`, written at the stop and read by the next run on the same project.
- **Independent grader**: a fresh subagent that is given only the gate checklist, the reference output and the new output. Where one can't be started, the gate runs by commands only and the final report says so.
- **Flagged list**: changes that would trade quality for the metric. The loop doesn't take them; you decide.

## Files

- `skills/ratchet/SKILL.md`: the skill, including the journal skeleton.
- `examples/report-build/`: a small slow program to try the skill on.
- `examples/report-build-run/`: the journal, gate script and diffs from the first run on it (the gate test).
- `examples/report-build-run-2/`: the journal and lessons file from the second run (survey, approach map, What we know), plus the survey run once with pages opened.
- `examples/report-build-run-3/`: the journal and lessons file from a run in a real session, and what it taught us.
- `assets/`: the diagrams in this README.

## Licence

MIT. See `LICENSE`. Issues are welcome.
