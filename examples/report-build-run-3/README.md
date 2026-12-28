# A run in a real session

The journal and lessons file from a run in an ordinary Claude Code session, with a person answering intake, on a fresh copy of [`../report-build`](../report-build). Two lines of the journal that quoted the person's replies have been paraphrased; nothing else is edited.

| | Median | Method family | Gate |
|---|---|---|---|
| Baseline | 2.96 s | | reference |
| Iteration 1: lookups on 8 threads | 0.71 s | run in parallel | 7 of 7 by commands and by the independent grader, kept |
| Iteration 2: start the 0.3 s warm-up wait early so it overlaps the lookups | 0.41 s | start earlier | 7 of 7 by both, kept |

Target: under 0.2 s. **Not met.** The loop stopped after 2 of 4 iterations because what remained was outside its boundaries: the per-lookup wait was off limits, and it had capped itself at 8 lookups at once. Holdouts ended at 0.34 s and 0.69 s with the gate passing.

What it showed:

- **Sources were opened and read.** Five pages opened (Python documentation and a python-dev mailing list post), three more marked as search results only, one of them because the site refused the fetch.
- **The independent grader ran** on both iterations.
- **The loop stopped itself** short of the target and said why, with the faster options on the flagged list.

What went wrong, and what we changed afterwards:

- **Too many intake questions.** The person had given answers for every item and was still asked several more, and replied "you decide". The skill now asks only for the metric, the target and what must stay true, and writes conservative defaults for the rest, marked as defaults.
- **A default decided the result.** The cap of 8 lookups at once was the loop's own default, and it made the target unreachable. The skill now requires the final report to list every default and which ones limited the result.
- **It moved a wait that had a stated reason.** Iteration 2 kept the 0.3 s wait whole but ran it alongside the lookups. The skill now flags moving such a wait, the same as removing it. Under the current skill this run would have stopped at 0.71 s.
- **The grader was not blind.** One gate item was about the code, so the grader read the repository and saw the change. The skill now gives the grader only items that can be judged from the two outputs.
- The command was typed in a session that was already open before the skill was installed, so the session read the skill file from disk. Starting it as a slash command in a new session is still untested.
