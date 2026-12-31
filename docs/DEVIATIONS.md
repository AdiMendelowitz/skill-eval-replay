<h1>
<!-- figure title-deviations -->
<picture>
  <source media="(max-width: 768px)" srcset="img/title-deviations-phone-dark.svg">
  <img alt="Deviations and readings" src="img/title-deviations-dark.svg">
</picture>
<!-- /figure -->
</h1>

What changed after the plan of this study was published? The plan, `docs/PREREG.md`, came out before the results and is frozen. This page lists the choices it left open and the changes made since. Each has its date and says whether any result on the real rows had been seen.

## Before any result was seen (2026-12-22)

### Seeds and the permutation

1. Seed entries, by part.

<!-- table 1
| Where | Seed entries |
|---|---|
| Part A | spread 0 and lift 0 |
| Part A, A/A check | spread 4 ("none") and lift 0 |
| Part B | lift 1 |
| Part E | one stream, `[20261222, 5, 0, 0, 0, 0]`, over tasks in sorted order |
| Bootstrap of section 6 | part 11 with cell 0 |
| Its replay check | cell 3(T - 1) + K |
| Both halves of J | the same entries, on different task pools |
-->
<!-- figure table-deviations-1 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-deviations-1-phone-dark.svg">
  <img alt="Part A, Seed entries: spread 0 and lift 0. Part A, A/A check, Seed entries: spread 4 (&quot;none&quot;) and lift 0. Part B, Seed entries: lift 1. Part E, Seed entries: one stream, [20261222, 5, 0, 0, 0, 0], over tasks in sorted order. Bootstrap of section 6, Seed entries: part 11 with cell 0. Its replay check, Seed entries: cell 3(T - 1) + K. Both halves of J, Seed entries: the same entries, on different task pools." src="img/table-deviations-1-dark.svg">
</picture>
<!-- /figure -->

2. Part E has a primary and a secondary run.

<!-- table 2
| Run | Setups and tasks |
|---|---|
| Primary | every setup and task with at least one usable trial in each arm, as "on all trials" says |
| Secondary | the 17 study setups with their eligible tasks, seed entries `[20261222, 5, 0, 1, 0, 0]` |
-->
<!-- figure table-deviations-2 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-deviations-2-phone-dark.svg">
  <img alt="Primary, Setups and tasks: every setup and task with at least one usable trial in each arm, as &quot;on all trials&quot; says. Secondary, Setups and tasks: the 17 study setups with their eligible tasks, seed entries [20261222, 5, 0, 1, 0, 0]." src="img/table-deviations-2-dark.svg">
</picture>
<!-- /figure -->

```math
P(K = k) = \frac{\binom{S}{k} \binom{N - S}{n - k}}{\binom{N}{n}}
```

- $`N`$, $`S`$: trials and successes of one setup on the task
- $`n`$, $`k`$: trials with skills, and how many of them succeed

This is the chance of each count when the labels "with skills" and "without" are shuffled within a setup.

### Which evals are scored

3. The flip rate is computed on the evaluation half of part C (T <= 10), with two different trials per arm and task.
4. Section 11 is two separate checks: cells of exactly 3 trials per arm, and one setup per model. Both keep the spreads of section 6.
5. Part J compares point estimates with the 1-point bars.
6. The agent-skill-eval bounds are summed exactly over the doubles its code would hold, which is what `sum()` returns on Python 3.12 and newer.
7. The evalstats row of section 4 needs its own environment, so it is not in the core results. Part F reports it.

### What is printed

8. The realised effects of section 7 (mean, spread, correlation with p_t) are averaged over setups with equal weight. A setup with an undefined correlation is left out of that mean.
9. The wrong-sign rate and the exaggeration are means over the setups that had a verdict. The number of setups is printed for both 8 and 9.
10. In the core table evalstats shows "cannot speak" below 15 tasks and "see part F" at 18 and 20. Part F scores the same evals as the core run, from the same seeds.

I settled readings 2 and 8 to 10 after PREREG was public at commit `2de056c` of `AdiMendelowitz/skill-eval-replay` and before any draw from the real rows.

## How the runs were carried out (2026-12-22)

<!-- figure runs -->
<picture>
  <source media="(max-width: 768px)" srcset="img/runs-phone-dark.svg">
  <img alt="Three runs, identical result files. Windows, run 1. Windows, run 2, from scratch. Ubuntu. The same files, byte for byte." src="img/runs-dark.svg">
</picture>
<!-- /figure -->

- The machine stopped jobs when memory ran low, so the runner now saves each finished setup. The second Windows run was computed from scratch in pieces. No rule, seed or number changed.
- GitHub does not dispatch a workflow that is not on the default branch, so `replay.yml` had a `push` trigger on `replay` for the one Ubuntu run.
- Part F needed `PYTHONUTF8=1` for the Windows console. It ran through `scripts/replay_f_harness.py`, which saves each cell and computes only the null cells that the published rate pools. Every cell keeps its own seed, and plots and result files were switched off.
- When part F ran, the core results and parts G, H and I had been seen.

## After the core results were seen

### Readings for parts F to I (2026-12-22)

- F scores one record per distinct (number of tasks, sum, sum of squares, discordant runs), with a second record per key and 200 task-order checks.
- G takes a task's outcome in an arm as its pass rate over all usable trials. There is one stratum, and each setup draws from `[20261222, 7, setup, 0, 0, 0]`. A threshold with fewer than 3 setups on either side of the full-data decision prints "not estimable" for that error rate and for the minimum budget.
- H numbers skill and setup pairs by (skill, setup). Cell 1 is 3 batches and cell 2 is 5.
- I runs two checks. Check 1 counts, over the 10 placebo pairs, each section 4 rule's verdicts on pass or fail, and the cost-ratio and pass-difference intervals that exclude no difference. Check 2 computes their ratio and interval from the records with this repository's code, and prints this repository's cost-per-success interval (stream `[20261222, 9, skill, 0, 0, 0]`).

### Leave-one-out check (2026-12-22)

`scripts/leave_one_out.py` repeats the section 8 decision without each of the 17 setups and without each of the 14 models, and writes `expected/leave-one-out.json`. It is not in PREREG and cannot change the headline or the outcome sentence.

### Check without three questioned tasks (2026-12-23)

`scripts/without_audit_tasks.py` repeats the section 8 decision without `earthquake-plate-calculation`, `flood-risk-analysis` and `protein-expression-analysis`, whose grading an audit questioned ([arXiv 2611.33943](https://arxiv.org/abs/2611.33943)). The method and the wording of its result were committed before it ran. It is not in PREREG and cannot change the headline or the outcome sentence.

### Counts over setups (2026-12-23)

RESULTS counts the setups in which nine tasks give fewer false verdicts, and those in which the saving covers the loss. It also gives an interval for the saving minus the loss. All three were worked out after the results were seen.

### Plan command, worked example and figures (2026-12-23)

These read the results and change none.

### Text of the public pages (2026-12-23)

The README, RESULTS, METHOD, S2 and this file were edited for readers without a statistics background, and most tables became figures. No result, rule or seed changed. The following statements were corrected or added:

- METHOD section 2 now says that the analysis stops when a compared task lacks valid runs in one arm. The earlier text implied that such tasks were skipped.
- METHOD section 8 gives the grid U average at T = 12 as about 0.91, where it said about 0.90, and its rerun command now has the required `--out`.
- S2 now prints the secondary model's results and links to the test of each task.
- RESULTS gives the run times of two runs.

On 2026-12-25 the pages were edited again. No number, result or rule changed, and the sentences fixed in advance stayed word for word.

On 2026-12-28 four statements were corrected or added. No number, result or rule changed.

- The README said that the `plan` command recommends a layout. It does so only for 18 runs with a 20-point gain, and the README now says that.
- The README gives the margin of 0.4 points right after its main finding.
- RESULTS says that the rule counts a false verdict and a missed gain as equally bad, and that this is a choice.
- S2 names the paper whose count it reproduces.

### Later checks and the order of the README (2026-12-29)

No number, result or rule changed.

- The A/B-test checks, the skills map and the page on where skills help were added. All of them were chosen after the results.
- The README now opens with what skills added on the benchmark. The outcome sentence of the main comparison is unchanged and moved to the section on nine tasks against three.
- RESULTS now says that four tasks have only placeholders in their skill folders, as an audit found, and why it counts 14 tasks lower with skills where the README counts 13.
- Two Claude readers judged the public files of 87 tasks by [a rule written before they started](../map/READING-RULE.md). They looked for rules that only the skill states, ready-made answers and graders that check something stated nowhere. The page on where skills help shows the results, and `map/without_hidden_rules.py` repeats the section 8 decision without the 22 tasks that have such a rule. It is not in PREREG and cannot change the headline or the outcome sentence.
- The same page gained a section on agents, prices and upgrades. Its questions were chosen after the results.

### My own skills (2026-12-30)

RESULTS gained a section that applies the rules to three evals of my own skills, with `map/own_runs.py` and `map/own-evals.json`. The evals were finished before the section was planned. No result of the study uses them.

### Corrections after a review of all pages (2026-12-30)

No result or rule changed. These statements were corrected:

- The README said that the recorded gains are 20 points averaged over the agent setups. That figure came from a random half of each setup's tasks, and it is gone. The 18 points over all tasks stay.
- AB-CHECKS called counting lost runs as fails the worst case. It isn't, because the lost runs could have gone against skills more often than that.
- AB-CHECKS now says that two rows of its table on stronger agents average random choices of setups, and the third compares all of them at once.
- RESULTS said that part of the average gain comes from being told what the grader checks. It now says "may come", because the comparison was made after the results.
- The page on where skills help said that gains repeat more than losses. Gains repeat at 1.7 times their usual rate and losses at 1.8 times.
- The same page counted 10 of 13 upgrades from a list made by hand. The upgrades are now picked by a rule written before their gains were looked at: the next version of the same line and size, run in the same program. That gives 9 of 13.
- The same page now says which of the audit's three tasks the two readers didn't confirm, and how their answers compare with the earlier reading.
- The skills map said that on the easiest tasks 48% of pairs stayed the same because runs already passed. It counted every unchanged pair with at least one pass. Every run passed in 43%.

### Corrections after a full check (2026-12-31)

Every Python script of this repository at v1.1.1 was checked for comments that don't match the code, and the side analyses were reviewed. The main numbers were calculated again from the raw data with separately written code, which isn't in this repository. No saved result or rule changed.

- **What agreed:** the counts of runs, tasks and setups, the average gain, the harm test, the numbers of S2, and the choice of nine tasks at the low, central and high spread.
- **What came out differently:** in most cases SkillCheck gave a verdict slightly more often in the new code. With planted gains and placebos the gap was at most 1.1 points. On recorded runs, where the new code used all tasks and not a random half, it was 2.0 to 2.6 points. We haven't tested what causes these gaps.
- **What wasn't calculated again:** the second dataset, parts F to I, and the checks that leave setups, models or tasks out.

These statements were corrected:

- RESULTS said that one result from each of four projects was recreated. For SWE-Skills-Bench only the data file was checked.
- The table of part H showed the wrong-sign share averaged over the pairs without saying so. It now also shows the share of all verdicts, which was added after the results. "Evals with a verdict" now counts all evals together too.
- RESULTS now says that its figures for recorded runs come from a random half of each setup's tasks, and gives the new code's figures for all tasks too.
- AB-CHECKS now says that its two rows on lost runs cover all tasks of the 17 setups.
- RESULTS and S2 name more limits: few tasks and shared arms in part I, two changes at once in the check without three tasks, 15 tasks where the data could not have shown harm, and what the second model and the two nulls in S2 leave out.
- Thirteen comments in the code were corrected, and part F now reports a match only when all its replications are there.

## The second dataset (2026-12-23 and 2026-12-24)

- The rules of part 2 were corrected twice before their fingerprint was saved: once for the names of the report files, and once because a check failed by chance on made-up data. No result file had been opened.
- Both full runs stopped once because the computer ran low on memory. They went on from the saved parts with one worker instead of two. Each part has its own fixed random seed, so this can't change a number. The two runs gave identical files.
- The code didn't change after the first result file was opened.

Added on 2026-12-25, after the results:

- **A tie that the program missed.** When gains vary little from task to task, nine tasks save exactly as many false verdicts as they lose correct ones: 1,270 in 60,000 evals. The rules prefer nine tasks when the saving is "at least as large", so they would recommend 9 x 1. The program compared rounded computer fractions and reported a trade-off. Its output stays as it is. That is also why the README says "This answer depends on how much a gain varies from task to task", which the rules would not have added. We kept that sentence because it is the more careful reading.
- **An interval for the fourth finding.** The rules ask only for the net advantage of nine tasks. We added its 95% interval, worked out as for the first study.
- **Words written after the results.** The sentences fixed in the rules are on the README word for word. The rest of what the README and RESULTS say about this dataset was written after the results. That includes the statements that the fourth finding is the weakest and that these runs don't settle which layout is better.
- **Two folders are probably swapped in the source.** `nano-agent-agentica-org_DeepSWE-Preview` (setting 2, usual temperature) holds 10 reports whose names contain `r2egym` and `temp_0.0`. `r2e-gym-agentica-org__DeepSWE-preview__temp0` (setting 11) holds 10 reports whose names start with `nano-agent`. In the five other r2e-gym folders, the temperature in the names is the one on the label. Over the 500 tasks, the pass rates of setting 2 follow r2e-gym with DeepSWE (correlation 0.91) more closely than nano-agent with DeepSWE (0.76). Setting 11 does the opposite (0.75 and 0.91). The source doesn't mention a swap, so this is our inference. The rules noted the names of setting 11 before any report was opened, but we saw what they imply only after the results. Each folder's averages match the published ones for its label, so the rules keep both in place, and no registered result changes. That match doesn't settle the question, because the published table may carry the same swap.
- **What an exchange would change.** `scripts/swapped_folders.py` moves setting 11 to the main roster and setting 2 to the temperature 0 one, and counts the stored evals again. At the central spread the main comparison goes from 2,199 saved and 2,060 lost (nine tasks) to 2,102 saved and 2,202 lost (neither layout). At temperature 0 it goes from 2,063 and 2,136 (neither) to 2,160 and 1,994 (nine tasks). The planted-gain results of tests 1 to 3 stay on the same side of their marks, without new intervals. The noticed share for each pair with a real gap stays the same, because each pair still compares the same runs, but the rules' column "What differs" would be wrong for every pair with setting 2 or 11. Checks 2 to 4 can't be repeated this way, because setting 11 was never run through them.
