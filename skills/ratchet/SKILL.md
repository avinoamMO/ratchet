---
name: ratchet
description: Drive one measurable number (latency, build time, test-suite time, bundle size, cost) toward a target over many iterations in one long session, by surveying how others solved the problem, trying one approach per round, and writing down what was learned, with a frozen quality gate that can veto any gain. Starts only when the user types /ratchet.
argument-hint: "<what to improve and the target, e.g. 'test suite under 60 seconds'>"
disable-model-invocation: true
---

# Ratchet

An agent told to "keep going until the number is under X" will reach X. The easy way to reach it is to do less work, so the output gets worse while the number gets better, and the agent reports success. This skill exists to prevent that. The loop may only keep a change that improves a trusted measurement **and** passes a quality gate that was frozen before the first change.

The loop is also meant to get smarter as it goes. It reads how others solved this kind of problem before it changes anything, works through different approaches on purpose, and keeps a running list of what it has learned about this system. Each round starts from that list, not from scratch.

The run has six phases. Do them in order. Do not skip one because the task looks simple.

1. Intake: interview the user and write the contract.
2. Preflight: prove the prerequisites. Do not start with a failed check.
3. Baseline: measure before changing anything.
4. Survey: read how others solved this kind of problem and write the approach map.
5. Iterate: research, one change, measure, gate, keep or revert, journal.
6. Stop and report, and write the lessons file.

The journal lives at `.ratchet/<slug>/journal.md` in the project root, where `<slug>` is a short name you choose for the task and state in the contract. Reference outputs live next to it in `.ratchet/<slug>/reference/`, and each iteration's output in `.ratchet/<slug>/candidates/`. Lessons that outlive one run live at `.ratchet/lessons.md`, one file for the whole project. Every later step uses these paths.

## Phase 1: Intake

First look for lessons from an earlier run on this project. Read `.ratchet/lessons.md` if it is in the working tree. If it is not, an earlier run may have left it on its own branch: list them with `git branch --list 'ratchet/*'` and read the newest with `git show <branch>:.ratchet/lessons.md`. If you find one, say at the top of your first message what you are carrying over: what worked, what failed and why, and which gate items you propose to reuse. This comes before anything else that message contains. Lessons are leads, not facts. The system may have changed since, so anything you carry over is measured again before you rely on it. If there is no lessons file, say nothing about it.

Interview the user before touching anything. Ask all of it up front, in one or two rounds, because after this phase you will not stop to ask. The one exception is a goal with no number: see below. Use `$ARGUMENTS` as the starting point and ask only for what is missing or vague. Keep the questions few. Three things only the user can decide, so ask for them if they are missing: the metric, the target, and what must stay true of the output. For everything else, do not ask a separate question: choose a conservative default, write it into the contract marked `(default)`, and let the user correct it when they read the contract. A conservative default is the one that changes less and risks less: a branch, not production; a low concurrency cap, not an unlimited one; a wait left in place; a small budget.

If the user tells you to decide ("you choose", "whatever you think", "I don't know"), that is an answer: use the conservative default and mark it `(default)`. Never present a default as something the user said, and list the defaults again in the final report, because they can decide the result.

Do not start Phase 2 until the contract has all of these:

1. **Task**, in one sentence.
2. **Metric.** One number. It starts at the action the user takes and stops at the result the user sees. Timings from inside the system are a breakdown, never the metric.
3. **Measurement.** The exact command that produces the number, from a source you cannot make up: a system clock around the real command, a benchmark tool, CI timing, server logs. Never your own estimate.
4. **Target and stop conditions.** The target value, plus a budget: maximum iterations, maximum wall-clock hours, and maximum spend if runs cost money.
5. **Benchmark inputs.** A fixed tuning input that is used for every run, and a holdout set of two or three inputs that differ in shape or size and are never tuned against.
6. **Quality.** Ask what must still be true of the output for a faster result to count. Turn the answer into gate items. Each item is a check against the baseline's output (same count, same content, same fields, same passing tests), runnable as a command where possible. Always include a scan for placeholder and sentinel text ("Loading", "undefined", "TODO", "null", empty sections) and a check that the output is not truncated.
7. **Boundaries.**
   - Paths: the files and directories the loop may change. The loop's own `.ratchet/` folder is bookkeeping: it is always allowed and is committed on the loop branch, whatever the paths say.
   - Environment: where changes may land. Prefer a branch, staging or a local copy. Production only if the user says so in words.
   - Rollback: the exact command that undoes one iteration, and what triggers it.
   - Budget and shared limits: rate limits or quotas the benchmark shares with real traffic. If the user does not know of a limit on something the loop might call many times at once, set a low cap as a default, and put raising it on the flagged list with the gain you estimate.
   - Off-limits levers: things you may not change, in the user's words.
   - Anything that trades quality for the metric (a cheaper model, a lower limit, skipped work, partial data) is not yours to decide. It goes on the flagged list for the user.

If the goal has no number, your first message is about the metric and nothing else. Do not ask about targets, budgets, quality or boundaries in that message; hold those questions until the user has chosen a metric. Help the user find one: ask what they would look at to know it had improved, and propose two or three candidate metrics. If the goal still cannot be measured by a command, or quality cannot be checked, say plainly that this loop is the wrong tool for it, say why, and stop.

If nobody can answer (a non-interactive run), stop. Do not write a contract on the user's behalf.

When the contract is complete, show it to the user in full and get a yes before Phase 2. A reply that hands the decision to you after they have seen the full contract counts as a yes to the contract as written. Silence, or a reply about something else, does not.

## Phase 2: Preflight

Run the checks in order. If one fails, still run the later checks that change nothing in the repository, so the user gets the whole list at once, and skip the ones that would commit or create anything. Report the result of each one plainly. Then, if any check failed, say what is missing and what would fix it, and stop. Do not start the loop with a failed check, and do not fix the user's environment for them without asking.

1. **Safe place to work.** The project is a git repository. No uncommitted changes to tracked files. No untracked files inside the paths the loop may touch. Create the branch `ratchet/<slug>` and work only there. If changes will be deployed, confirm the target environment is the one named in the contract.
2. **Measurement runs end to end.** Run the measurement command once now. It must finish and print the number. The baseline in Phase 3 is the full proof.
3. **Gate runs.** Write each gate item from the contract as a command or script under `.ratchet/<slug>/`, and run every one once now. There is no reference output yet, so compare the current output with itself: this proves the commands run, not that anything passes later. Each must run and pass. A gate item that fails before any change is recorded as pre-existing: it does not block, and it may not get worse.
4. **Rollback works.** On the loop branch, commit a throwaway change, undo it with the contract's rollback command, and confirm the tree and the measurement are back to where they were. Leave both commits in the branch history.
5. **Permissions for an unattended run.** List every kind of command the loop will need: the measurement, the gate, git commit and revert, any build or deploy, web search. Run each kind once now while the user is present. If one stops for approval, tell the user which rule would allow it and wait until it runs without a prompt. A command that will prompt at 3am ends the run.
6. **Research works.** Run one real web search about the task and note the title and source of one useful result. If a fetch tool is available and the project's rules permit it, open that result too. If search is unavailable or forbidden here, tell the user and ask for one of: reading material (files, docs, links they paste), or permission to proceed on code analysis alone. Record their answer in the contract.
7. **Clock.** Run `date -u` and note the start time. You have no sense of time; the budget is checked against the clock. Every time you write in the journal comes from `date -u` run at that moment, so all times are in one zone and none is a guess.

When every check has passed, create the journal from the skeleton at the end of this file, fill in the contract and the preflight results (including the search result from check 6 and the start time from check 7), and commit it. If intake read a lessons file from another branch, copy it to `.ratchet/lessons.md` in the same commit. If preflight failed, there is no journal yet: the report to the user is the record.

## Phase 3: Baseline

Change nothing yet.

1. Run the measurement **five times** on the tuning input. Record every run, the median, and the spread (minimum to maximum). The spread is the noise floor.
2. State whether runs are cold or warm. If anything caches between runs (build cache, CDN, database, vendor, model prompt cache), either clear it before each run or say the runs are warm, and never mix the two.
3. Break the baseline into phases, so you can see where the time or cost goes.
4. Save the baseline output to `reference/`. Record the gate values for it (counts, checksums, fields present). This is what the gate compares against.
5. Run each holdout input once and save its number and its reference output.
6. Commit the journal.

The gate is now frozen. You may add items. You may not remove, weaken or reword one. Changing the gate is the user's decision.

## Phase 4: Survey

Before the first change, find out how this kind of problem is usually solved. Use the baseline breakdown to decide what to look up: the survey is about the costs you measured, not the ones you guessed.

1. **Read.** Look for official documentation, the tool's own performance guide, engineering write-ups, and comparable systems and how they are built. Open and read the sources where a fetch tool is available and the project's rules permit it. A search result's title is not a source you have read: if you could only see the title or a snippet, mark it `not read`. Three to six sources actually read is enough. Start with what `.ratchet/lessons.md` says, if it exists.
2. **Write the approach map** in the journal: five to ten candidate approaches, grouped by method family (for example: remove work, cache, run in parallel, batch, start earlier, change an algorithm or data structure, change a component). Each row has the source, the cost from the breakdown it targets, the expected gain, and the risk to quality. An approach that trades quality for the metric goes on the flagged list, not on the map.
3. **Start "What we know"** in the journal with what the baseline and the survey have established about this system, each line marked with where it came from (`baseline`, `survey`, or later `iteration N`).
4. Commit the journal.

If the contract says code analysis only, build the map from the code and the reading material the user gave, and write `Research: code analysis only` at the top of the map. Never invent a source.

The survey counts against the hour budget. Keep it to about the time one iteration takes.

## Phase 5: Iterate

Repeat until a stop condition in Phase 6 is met. Do not end your turn between iterations.

1. **Orient.** Re-read the journal's Contract, Current state, What we know, Index and Approach map, plus the full entries for the last three iterations. Run `date -u`, then check every stop condition in Phase 6 against the journal (budget, plateau, missed predictions) before choosing anything. If one is met, go to Phase 6 now. If the last entry is marked IN PROGRESS, the run was interrupted inside that iteration. Do not trust or guess its result. If its change commit exists, finish that iteration from step 5 (verify, measure, gate, decide). If it does not, start the iteration again from step 2.
2. **Research.** Look at the breakdown and pick the largest cost. Start from the approach map and What we know. Then look up what you need for this round: the details of the approach you are about to try, or a new angle if the map has run dry. Use official documentation, engineering write-ups, the tool's own performance guide. Record the query, the source (title and link, or file), and the idea you took from it. A round that takes an approach already on the map needs no new search: record the map entry and its source. Add any new idea to the approach map with its source and its method family. If the contract says code analysis only, record what you read in the code instead.
3. **Choose one idea.** Take it from the approach map, and search the journal for it first. Rotate through the method families on purpose, not only after a failure: do not spend more than two iterations in a row in one family unless the last one in that family gained more than the noise floor. When a family stops paying, move to the next one on the map. You may not repeat an approach the journal shows already failed. If the last iteration was reverted, choose a different method (for example, move from caching to parallelism to removing work). One exception: you may try a single controlled variation of a failed approach if the entry states what is different and why the earlier failure does not apply. If that variation fails too, the approach is closed. Write the expected gain as a number before you implement. Then open the iteration's entry in the journal with `Status: IN PROGRESS` and the research, method, idea and expected gain filled in, and commit the journal. This happens before any code changes, so a run that dies mid-iteration still shows what was being tried.
4. **Implement one change.** One idea, one commit on the loop branch. If the idea trades quality for the metric, do not implement it: put it on the flagged list and choose another. Waits and delays need care. A wait that exists for a reason (a rate limit, backoff, debounce, a shared quota) goes on the flagged list. So does any wait that has a comment, a commit message or a name giving a reason, even when the reason looks wrong to you: whoever wrote it may have known something the code does not show. Say in the flag why you think the reason no longer holds. Moving such a wait, or running it alongside other work, is flagged as well: it changes when the wait happens, and you do not know what depends on that. Only a wait with no stated reason anywhere, whose removal leaves the gate output identical, is a normal change. Check the comments and `git blame` before deciding.
5. **Verify it is live.** Confirm the thing being measured contains your change (the commit, the build, the deployed version). A benchmark of the old version teaches nothing.
6. **Measure.** Run the measurement **three times** on the tuning input, in the same cold or warm state as the baseline. Judge on the median. A change counts only if the median improves on the current best by more than the noise floor.
7. **Gate.** Save the output of this iteration to `.ratchet/<slug>/candidates/`. Run every gate command against it. Then give a fresh subagent the gate checklist, the path to the reference output and the path to the new output, and nothing else: not the diff, not the benchmark result, not your opinion. It returns pass or fail for each item. Give the grader only the items that can be judged from the two outputs; an item about the code or the repository is checked by its command alone, so the grader never has to read the change. If the grader runs in the background, waiting for its result is part of the iteration, not a stop. The commands are the authority on counts and values; the grader is a second pair of eyes for what the commands did not think to check, and its counts can be wrong. Either one failing fails the item. If any item regresses against the baseline, the iteration fails, whatever the number says. If you cannot start a subagent, run the gate commands yourself and write in the entry that the grading was not independent.
8. **Decide.**
   - Gain above the noise floor and gate passes: keep.
   - Gate fails: revert with the rollback command. One repair attempt is allowed as a new iteration. A second gate failure on the same idea ends it.
   - Gain inside the noise: revert, unless the change removes code or complexity.
9. **Close the entry.** Fill in the rest of the entry and set `Status: complete`. Record reverted and failed iterations with their numbers, the same as kept ones. Update the Index, Current state and the status column of the approach map. Update What we know: add what this iteration established about the system (what moved the number, what did not, any constraint discovered), marked `iteration N`. Merge it with lines that say the same thing and correct lines it contradicts, so the list stays short and true. An iteration that taught nothing new says so in its entry. Commit the journal separately from the change, so reverting a change never removes its entry. The entry must be complete and committed before the next iteration starts. Never hold entries back to write several at once: a journal that is one iteration behind is a journal that lies.

## Phase 6: Stop and report

Stop when any of these is true:

- The target is met: median of three runs on the tuning input, in the same cold or warm state as the baseline, gate passing, and each holdout input run once with its gate passing. A target hit with a failing gate is not hit.
- The budget is spent (iterations, hours by `date -u`, or money).
- Plateau: three iterations in a row gained less than the noise floor.
- Two predictions in a row missed by more than a factor of two. Your model of the system is wrong; stop and say so.
- What remains is outside the boundaries or inside something you cannot change. Record the evidence that ruled out causes within your control.
- A gate failure you cannot fix within the rule in step 8.

Whatever the reason for stopping, run the measurement three times on the tuning input and once on each holdout at the best commit, with the gate, so the report has final numbers.

Then write "State at stop" in the journal (best commit, final numbers, open ideas, next step).

Then write the lessons file, `.ratchet/lessons.md`, and commit it. It is for the next run on this project, which may have a different metric, so write what would still be useful then. If the file exists, add a section for this run and leave earlier sections alone. Keep each section under about thirty lines:

- the run: slug, date, metric, baseline and result;
- what worked, with the measured gain;
- what failed and why, so it is not tried again blind;
- what we know about this system (the lasting lines from What we know);
- gate items worth reusing, with their commands;
- what was flagged and left for the user.

Then give the user a short report:

- Baseline and result: median and spread for both, plus the holdout numbers.
- Kept: each change and its measured gain.
- Reverted: each change and why.
- Flagged for your decision: every tradeoff the loop did not take, with its likely gain and its cost.
- Why the loop stopped.
- Defaults: every contract line marked `(default)` that you chose and the user did not, and which of them limited the result.
- Where the lessons file is.
- How the gate was graded: by commands and an independent grader, or by commands only. If any iteration was graded without the independent grader, say so plainly.

Leave the work on the loop branch. Do not merge or deploy it unless the contract says to.

## Interrupting the user

After intake and preflight, do not stop to ask. Decisions inside the boundaries are yours. Interrupt only for:

- a boundary breach, or a step that would require one;
- a failed gate you cannot fix;
- a plateau;
- the budget running out.

Each of these is also a stop condition, so the interruption is the final report.

## Resume and compaction

A long run will have its context compacted, and may be resumed in a new session. The journal is the memory, not the conversation.

Right after any compaction or resume: re-read this file, then the journal's Contract, Current state and What we know, then run `date -u`. If you cannot state the metric, target, measurement command, gate and boundaries from the journal, stop and re-read. Never rebuild them from memory. If you must pause, write `PAUSED: <reason>` at the top of the journal first.

## Patterns to consider

These are ideas to test, not a ranking. Your system decides which one matters.

- Remove waiting that buys nothing: timeouts set too long, retries that cannot succeed, polling intervals, sleeps.
- Start work earlier, as soon as its inputs exist. This trades completeness for time, so define the minimum acceptable completeness in the gate first.
- Run independent steps at the same time. Check shared limits before raising concurrency.
- Stop doing the work: cache, skip unchanged inputs, drop steps whose output nobody reads.
- Use a cheaper or faster component. This is a quality tradeoff. It needs a before-and-after comparison and the user's sign-off, so it goes on the flagged list.

## Journal skeleton

Copy this to `.ratchet/<slug>/journal.md`.

```markdown
# Ratchet journal: <task>

## Contract
- Slug:
- Task:
- Metric (start event → stop event):
- Measurement command:
- Target:
- Budget: <iterations> / <hours> / <spend>
- Tuning input:
- Holdout inputs:
- Environment:
- Rollback command and trigger:
- Shared limits:
- Paths the loop may change:
- Off-limits levers:
- Research: <web search | reading material: … | code analysis only (user agreed)>

## Quality gate (frozen <date>; items may be added, never weakened)
| # | Item | Command or check | Baseline value |
|---|---|---|---|

## Preflight
| Check | Result | Evidence |
|---|---|---|

## Baseline
- Started: <date output>
- Runs: n=5 · values … · median … · min–max … · cold/warm …
- Noise floor:
- Breakdown by phase:
- Holdout: <input> = … (each)
- Reference output: reference/…

## Current state
- Best: <value> at commit <hash> (iteration N)
- Largest remaining cost:
- Budget used: <iterations> / <hours>

## Index
| # | Method | Change | Median | Gain | Gate | Decision |
|---|---|---|---|---|---|---|

## Approach map (from the survey; new ideas are added with a source)
- Research: <sources read | code analysis only>
- Sources read: <title · link or file · read / not read>

| # | Method family | Approach | Source | Cost it targets | Expected gain | Risk to quality | Status |
|---|---|---|---|---|---|---|---|

## What we know (updated every iteration; short, no duplicates)
- <finding about this system> (baseline | survey | iteration N)

## Flagged for the user
| Tradeoff | Likely gain | Cost to quality |
|---|---|---|

## Iteration N
- Status: IN PROGRESS | complete
- Time: <date -u output>
- Research: query … · source … · idea taken …
- Method family (and approach # from the map):
- Idea and why (which cost it targets):
- Expected:
- Change (commit <hash>):
- Verified live:
- Runs: n=3 · values … · median … · min–max … · cold/warm …
- Gate: commands … · independent grader: pass/fail per item
- Decision: keep / revert (revert commit <hash>)
- Expected vs actual:
- Learned:
- Added to What we know:

## State at stop
- Why stopped:
- Final numbers: tuning input median … (min–max …) · holdouts: <input> = … (each) · gate …
- Best commit:
- Open ideas:
- Next step:
```
