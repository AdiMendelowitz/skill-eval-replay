<h1>
<!-- figure title-deviations -->
<picture>
  <source media="(max-width: 768px)" srcset="img/title-deviations-phone-dark.svg">
  <img alt="Deviations and readings" src="img/title-deviations-dark.svg">
</picture>
<!-- /figure -->
</h1>

The plan of this study was published before its results, so that the rules could not be bent to fit them. That plan, `docs/PREREG.md`, is frozen. This page lists the choices it left open and the changes made since, with the date and whether any result on the real rows had been seen.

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

The author settled readings 2 and 8 to 10 after PREREG was public at commit `2de056c` of `AdiMendelowitz/skill-eval-replay` and before any draw from the real rows.

## How the runs were carried out (2026-12-22)

<!-- figure runs -->
<picture>
  <source media="(max-width: 768px)" srcset="img/runs-phone-dark.svg">
  <img alt="Three runs, identical result files. Windows, run 1. Windows, run 2, from scratch. Ubuntu. The same files, byte for byte." src="img/runs-dark.svg">
</picture>
<!-- /figure -->

- The machine stopped jobs when memory ran low, so the runner now saves each finished setup. The second Windows run was computed from scratch in pieces. No rule, seed or number changed.
- GitHub does not dispatch a workflow that is not on the default branch, so `replay.yml` had a `push` trigger on `replay` for the one Ubuntu run.
- Part F needed `PYTHONUTF8=1` for the Windows console. It ran through `scripts/replay_f_harness.py`, which saves each cell and computes only the null cells that the published rate pools. Every cell keeps its own seed. Plots and result files were switched off.
- When part F ran, the core results and parts G, H and I had been seen.

## After the core results were seen

### Readings for parts F to I (2026-12-22)

- F scores one record per distinct (number of tasks, sum, sum of squares, discordant runs), with a second record per key and 200 task-order checks.
- G takes a task's outcome in an arm as its pass rate over all usable trials. There is one stratum, and each setup draws from `[20261222, 7, setup, 0, 0, 0]`. A threshold with fewer than 3 setups on either side of the full-data decision prints "not estimable" for that error rate and for the minimum budget.
- H numbers skill and setup pairs by (skill, setup). Cell 1 is 3 batches and cell 2 is 5.
- I runs two checks. Check 1 counts, over the 10 placebo pairs, each section 4 rule's verdicts on pass or fail, and the cost-ratio and pass-difference intervals that exclude no difference. Check 2 computes their ratio and interval from the records with this repository's code, and prints this repository's cost-per-success interval (stream `[20261222, 9, skill, 0, 0, 0]`).

### Leave-one-out check (2026-12-22)

`scripts/leave_one_out.py` repeats the section 8 decision without each of the 17 setups and without each of the 14 models, and writes `expected/leave-one-out.json`. It is not in PREREG, and it cannot change the headline or the outcome sentence.

### Check without three questioned tasks (2026-12-23)

`scripts/without_audit_tasks.py` repeats the section 8 decision without `earthquake-plate-calculation`, `flood-risk-analysis` and `protein-expression-analysis`, whose grading an audit questioned ([arXiv 2611.33943](https://arxiv.org/abs/2611.33943)). It is not in PREREG. The method and the wording of its result were committed before it ran, and it cannot change the headline or the outcome sentence.

### Counts over setups (2026-12-23)

RESULTS counts the setups in which nine tasks give fewer false verdicts, and those in which the saving covers the loss. It also gives an interval for the saving minus the loss. All three were worked out after the results were seen.

### Plan command, worked example and figures (2026-12-23)

These read the results and change none.

### Text of the public pages (2026-12-23)

The README, RESULTS, METHOD, S2 and this file were edited for readers without a statistics background, and most tables became figures. No result, rule or seed changed. These statements were corrected or added:

- METHOD section 2 now says that the analysis stops when a compared task lacks valid runs in one arm. The earlier text implied that such tasks were skipped.
- METHOD section 8 gives the grid U average at T = 12 as about 0.91, where it said about 0.90, and its rerun command now has the required `--out`.
- S2 now prints the secondary model's results and links to the test of each task.
- RESULTS gives the run times of two runs.
