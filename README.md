# gated-loop

A Claude Code skill for improving one number over many unattended iterations without letting the agent cheat.

Tell an agent to "keep going until the build is under 60 seconds" and it will get there. The easy way to get there is to do less: skip a step, cache something it shouldn't, return partial output. The number improves, the output gets worse, and the agent reports success.

This skill is built to prevent that. A change is kept only if it improves a measurement the agent can't invent **and** passes a quality gate that was frozen before the first change.

## What it does

1. **Intake.** It interviews you before touching anything: the task, a metric that is a number, the command that measures it, a target, a budget, what "quality" means, and what is off limits. If your goal can't be measured, it says this is the wrong tool and stops.
2. **Preflight.** It proves the prerequisites: a clean git state on its own branch, a measurement that runs, a gate that runs, a rollback that works, permissions that won't prompt at 3am, and working web search. It does not start with a failed check.
3. **Baseline.** Five runs, median and spread. The spread is the noise floor. The baseline output becomes the reference the gate compares against.
4. **Iterate.** Research how others solved the largest remaining cost, make one change, measure three times, run the gate, keep or revert, and write it all in a journal. A failed approach is never retried.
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

Pick something every project has: test-suite time or build time.

```
/gated-loop make the test suite faster
```

You will be asked for whatever is missing. A finished contract looks like this:

```markdown
- Task: make the unit test suite faster without losing a test.
- Metric: seconds from running `npm test` to the command exiting.
- Measurement command: /usr/bin/time -p npm test   (the "real" line)
- Target: median under 60s
- Budget: 8 iterations / 2 hours / no spend
- Tuning input: the full suite. Holdout: the suite with a cleared cache; the suite on CI.
- Quality gate: same number of tests collected as baseline; same tests passing;
  zero skipped or focused tests added; coverage not lower than baseline.
- Environment: local, on branch gated-loop/test-speed. Nothing is deployed.
- Rollback: git revert --no-edit <iteration commit>
- Off-limits: do not delete or skip tests; do not change CI configuration.
- Research: web search
```

The gate is what makes this safe. Without "same number of tests collected", the fastest test suite is an empty one.

A journal entry for a rejected iteration looks like this:

```markdown
## Iteration 1
- Research: query "memoize slow lookup python" · source: functools docs · idea: cache repeated lookups
- Method: caching
- Expected: about -0.3s
- Runs: n=3 · 0.38 0.41 0.42 · median 0.41 (baseline 2.96)
- Gate: FAIL item 3, 58 of 60 values differ from baseline. Independent grader: FAIL.
- Decision: revert. The cache key was too coarse, so different inputs shared one result.
- Learned: an 86% gain from a change expected to give 10% is a warning, not a win.
```

## Running this unattended

The skill is a protocol, not a scheduler. Three things decide whether it survives a long run.

**Permissions.** Claude Code asks before running commands unless a rule allows them, and a prompt nobody answers ends the run. Preflight runs each kind of command the loop needs while you are still there, so you can approve them. The options, from the [permission modes](https://code.claude.com/docs/en/permission-modes) and [permissions](https://code.claude.com/docs/en/permissions) docs:

- Add allow rules for the specific commands, for example `"Bash(npm test *)"` under `permissions.allow` in `.claude/settings.json`. This is the narrowest option.
- `acceptEdits` mode lets file edits in the working directory through without asking. Commands still need allow rules.
- `auto` mode has a classifier review each action before it runs. It is available only where your organization and model support it.
- `dontAsk` mode denies anything that isn't pre-approved, so a missing rule fails fast and doesn't hang.
- `bypassPermissions` skips all prompts. The docs say to use it only inside a container or VM where damage isn't possible. Don't use it on a machine you care about.

**Keeping the session alive.** The loop runs inside one interactive session, started by you, because intake needs your answers. The machine has to stay awake (`caffeinate -i` on macOS, `systemd-inhibit` on Linux), and over SSH the session should run inside `tmux` or `screen`. If the session ends, nothing is lost: the journal is on disk. Start Claude Code again in the project (`claude --continue` reopens the last conversation) and say "resume the gated loop at `.gated-loop/<slug>/journal.md`".

**Session length.** Long sessions have their context compacted automatically. The skill tells the agent to re-read the skill and the journal's contract after every compaction, and never to rebuild the contract from memory. The agent has no clock, so the hour budget is checked by running `date` at each iteration. Set the budget in iterations as well as hours.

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
- **Journal**: the file the loop reads before every iteration and writes after it. It is the loop's memory.
- **Flagged list**: changes that would trade quality for the metric. The loop doesn't take them; you decide.

## Files

- `skills/gated-loop/SKILL.md`: the skill, including the journal skeleton.

## Licence

MIT. See `LICENSE`. Issues are welcome.
