# Study rules: how far can a small skill eval be trusted? (PREREG, frozen 2026-12-22)

These rules are fixed before the replay code exists. The data and documents named here as part of this repository are released together with the results. Changes after the freeze go in a dated "Deviations" section and never replace the text here. All draws use numpy `Generator(PCG64)` seeded from `SeedSequence([20261222, part, setup, cell, spread, lift])`. Parts are numbered A = 1 to J = 10. Setups and cells are numbered from 1 in sorted order, spreads run low, central, high, none as 1 to 4, and lifts 0, 0.10, 0.20 as 1 to 3. The fixed half-splits of C and J use cell 0. Part H numbers its skill and setup pairs in place of setups. An entry that does not apply is 0.

## 1. Question and claims

Question: with 18 agent runs per eval (9 with the skill, 9 without), should a skill author buy more tasks or more repeats, and how often is the verdict wrong?

We already know, and do not claim as new: SkillCheck's simulated false-verdict table; the rerun in dotnet/skills issue 952, where 3 of 11 verdicts flipped; placebo arms and power planners in other projects.

What was seen before these rules were written: trial counts per setup and task (the data check of 2026-12-22), and this repository's earlier full-data reanalysis (`docs/S2.md`), including its shared odds ratio of about 3.6 and its 16 negative tasks. No small-eval draw had been made.

## 2. Data

- `data/s2-rows-primary.jsonl.gz`, md5 `25414de611eb222ca1ab5934b23981ac`, 19,792 usable trials. Success and exclusions follow `docs/S2.md`.
- Setups: those with at least 40 tasks that have 3 or more usable trials in both arms (17 setups, 14 models). Tasks within a setup: the ones that meet the same condition. This set is used for every k.
- Every SkillsBench task has its own skills. Results describe curated skills across tasks and never one named skill.
- Selection: the benchmark paper (arXiv 2602.12670, appendices D and N) builds its leaderboard from runs that finished and were scored, reruns unscored ones, and uses timeouts only when no healthy run is available. Our file is not cut to that selection, but it may share some of it. Real evals with many timeouts could behave worse than this study shows.

## 3. Grid and draws

T tasks in {3, 5, 6, 9, 10, 18, 20}, k trials per arm in {1, 2, 3}. For each setup and cell: 10,000 evals, tasks drawn without replacement, then k trials per arm without replacement inside each task. The trials carry no pairing, so with and without trials are paired at random within a task. Rows are ordered by task draw, then trial. Every rule sees the same evals.

## 4. Verdict rules

Each rule returns helps, harms, nothing, or "cannot speak" when no possible record at that size gives a verdict. "Cannot speak" is never shown as 0%.

| Rule | Pin | As applied here |
|---|---|---|
| SkillCheck | d237183d, `score.ts` | percentile bootstrap over task-trial pairs, 1,000 resamples, its own generator, seed 1337, bounds rounded to 2 decimals of a point; helps if lower > 0, harms if upper < 0 |
| dotnet sign test | 33c0c744, `eng/eval-quality` | one vote per task from its trial majority, ties dropped, exact one-sided p <= 0.05; helps only. Its 20% practical floor and judge votes are left out |
| vally-cli McNemar | 0.23.0, `compare-stats.js` | pairs pooled over tasks; exact two-sided test up to 25 discordant pairs, then its corrected normal approximation; p < 0.05, direction from the larger discordant count; no discordant pair gives nothing |
| agent-skill-eval | c64a3842, `analysis.py` | bootstrap over task differences, 2,000 resamples, its own seed 7; it prints an interval only, read here as helps if low > 0 and harms if high < 0; cannot speak below 20 tasks |
| skill-eval-harness | 64bc5b2, `effect_estimates.py` | two-sided sign-flip test on task differences, p <= 0.05 |
| NVIDIA SkillEvaluator | 54511aa, `constants.py` | mean difference >= +0.05 helps, <= -0.10 harms. Built for its own score, so this is an adaptation |
| Any positive difference | none | mean difference above 0 helps, below 0 harms |
| Paired t (this repository) | 6612e34, `passrate_diff` | 95% t interval on task differences; zero spread gives no verdict |
| evalstats | bf7beee9, version 0.3.4 | `compare(load_from(rows), factors="prompt")` with every default (alpha 0.05), one row per trial with a run column when k > 1; arms labelled `with` and `without`, read as `pairwise.get("with", "without")`; helps if `ci_low` > 0, harms if `ci_high` < 0; any error other than its size refusal counts as nothing, and those are counted; cannot speak below 15 tasks |

These are called "selected verdict rules". No claim is made about a whole tool.

## 5. Parts

Notation: in one setup, task t has pass rate p_t from both arms pooled.

- **A, placebo.** For every eval, reshuffle the arm labels of each drawn task, keeping arm sizes, and then draw the k trials per arm. Every task has zero effect. One shuffle per setup would freeze chance differences into the data, so it is not used. Check: an A/A run at k = 1 inside the no-skills arm, comparing one trial with another, without shuffling. Both are reported.
- **B, zero average lift with spread.** Start from A, with its fresh shuffle for every eval. Each eval draws a task effect e_t from Normal(0, s) for every task in the setup, clips it to [-p_t, 1 - p_t], and shifts all effects by one constant, found by bisection and clipped again, until their mean is 0 within 1e-9. A positive effect turns with-skill fails into passes with probability e_t / (1 - p_t). A negative one turns passes into fails with probability |e_t| / p_t. An effect of 0 flips nothing. Spread s takes three values per setup: the central estimate from section 6 and the two ends of its interval.
- **C, real labels, T <= 10.** One fixed random half of each setup's tasks supplies evals and the other half is the reference. Report verdicts, and sign disagreement with the reference. When the reference interval (95% task bootstrap) includes 0, the comparison is "unresolved". Disagreement is never called an error.
- **D, planted lift.** As B, with effects from Normal(L, s) shifted to a mean of L, for L = 0.10 and 0.20, with s = 0 and with the central spread, and for L = 0.20 also at the two ends of the spread interval. A setup where L cannot be reached is listed and left out of that average, in B as well when the two are compared.
- **E, harm per task.** For each task, a permutation test of the with minus without difference on all trials, stratified by setup, 99,999 permutations, one-sided for harm, Benjamini-Hochberg at 10%. The smallest attainable p is printed for each task.
- **J, a rule with three answers.** The candidates are existing tests, so what is new is the third answer and the choice on separate data. Tasks are split once at random into halves within each setup.
  - Candidates: (1) 95% paired t interval; (2) two-sided exact sign-flip test at 0.05; (3) two-sided exact sign test on task differences at 0.05. A candidate says helps or harms when it reaches its threshold, "no gain of 10 points or more" when the upper end of a 90% paired t interval is below +0.10, and otherwise "can't tell yet". Where the t interval is undefined because all differences are equal, candidate 1 gives no helps or harms and no candidate says "no gain"; candidates 2 and 3 still give their own test's verdict.
  - Choice, on the first half: the candidate with the most correct "helps" in D (L = 0.20, central spread), averaged over 9 x 1, 18 x 1 and 6 x 3, among those whose false verdicts are at most 5% at each of the three sizes. False verdicts are helps plus harms in B at the central spread. Candidates 2 and 3 are the same test at k = 1, so 6 x 3 is what can separate them. Ties go to the lower number. If none qualifies, no rule is recommended.
  - Test, on the second half, at 9 x 1 and 6 x 3: the chosen rule beats an existing rule when, at both sizes, it has at least 1 point more correct verdicts with no more than 1 point more false ones. Left out of the comparison: the paired t row if candidate 1 is chosen, the skill-eval-harness row if candidate 2 is chosen, and no row for candidate 3.
  - "No gain" given in D is a false statement, and its rate is printed beside the others. All comparisons are published, including losses.

## 6. Planning figures

Per setup, with n0 and n1 trials per task in the two arms:

- Difference d_t = p1_t - p0_t. Run variance sigma² = mean over t of [p0(1 - p0) n0/(n0 - 1) + p1(1 - p1) n1/(n1 - 1)].
- Noise in d_t: v_t = p0(1 - p0)/(n0 - 1) + p1(1 - p1)/(n1 - 1). Between-task variance tau² = max(0, var(d_t) - mean(v_t)), with the sample variance (divisor N - 1); s = tau.
- Intervals: 2,000 task bootstraps, 2.5% and 97.5%.
- Variance of the mean difference for new tasks, with T tasks and K repeats per arm: (tau² + sigma²/K) / T.
- Check against the replay (seed part 11). In each setup, keep only the tasks with exactly 3 usable trials in each arm, and recompute N, var(d_t) and sigma² on them. For every T up to N/2 and every K, draw 10,000 evals with the real labels as in section 3. Their variance must fall within 10% of [var(d_t)(1 - T/N) + sigma²(1/K - 1/3)] / T, which is the same quantity for a finite pool. Setups and sizes left out are listed. A miss means a coding error, and the planning formula is then not published.
- Best repeats when a new task costs c_task before any run and one pair of runs costs c_run: K* = sqrt(c_task sigma² / (c_run tau²)), rounded to the better neighbouring whole number, at least 1. With tau² = 0 the formula gives no limit and the tool says so.

## 7. Measures

For each part, rule and grid cell, as the equal-weight mean over the 17 setups (a fixed roster), with per-setup values as description:

- false helps and false harms in A; directional verdicts at zero average lift in B;
- correct, opposite and no verdict in D;
- "nothing" and "can't tell yet" reported in their own columns and never counted as errors;
- beside every B and D result, the realised mean and spread of the effects and their correlation with p_t;
- wrong-sign rate, and exaggeration (mean absolute estimate over the planted lift) among evals with a verdict in D;
- flip rate: two evals on the same tasks with different trials at k = 1, share with different verdicts, on real labels.

Monte Carlo intervals are 95%, from the binomial variance of each setup's 10,000 evals. They cover simulation noise only and say nothing about other benchmarks. Tasks are drawn from a pool of N per setup without replacement, and N is printed, because a small pool favours layouts with more tasks.

## 8. The main result

SkillCheck's rule at 3 x 3 against 9 x 1. Two rates, both at the central spread: verdicts in B (false), and correct "helps" in D at L = 0.20.

Decision, on roster means, where "better" means the Monte Carlo interval of the difference lies wholly beyond 1 point:

1. Better on one rate, and the point estimate of the other rate is not worse by more than 1 point: recommend it.
2. Each layout better on one rate: recommend the one with fewer false verdicts when its advantage there is at least as large as its loss in correct verdicts. Otherwise show the trade-off and recommend neither.
3. Anything else: no recommendation.

The same decision is repeated at the low and high spread. If it changes, the result is called spread-dependent. No other rule or cell can replace this as the headline.

## 9. Gates before any real result is read

1. **Port gate.** The SkillCheck port reproduces the published totals of its own simulation (seed 42, 2,500 repeats): 3 x 3 at spreads 0, 0.15, 0.30, 0.50 gives 7.56, 9.80, 12.76, 18.72%; 10 x 1 gives 6.48, 6.84, 6.84, 6.28%. Exact at spread 0, within 0.08 points elsewhere. The gate copies the script's own generator and its per-repeat bootstrap seed (r x 10007 + 1337), so the port takes the seed as a parameter; the replay then uses the shipped seed 1337.
2. **Real verdicts.** The rule the dotnet gate used in July 2026 (mean > 0 and lower 95% t bound > 0, from `meanWithCi`) reproduces all 22 pass and fail marks in issue 952. Trial scores come from {1.0, 0.4, 0, -0.4, -1.0}. Every score set that fits a row's wins, ties, losses and rounded mean is listed. The row passes when at least one set gives the published mark, and rows with sets on both sides are counted apart, as ambiguous. This checks our reading of the July rule only. It validates no row of section 4.
3. **Planted truth.** On synthetic data with known zero, +20 and -20 points, each rule's verdict rates match a direct calculation or an independent simulation within 1 point.
4. One golden fixture and one killed mutant per rule.

If gate 1, 3 or 4 fails after two fix rounds, the study stops. If gate 2 fails, the mismatch is published and the replay goes on.

## 10. Reproductions and transfers

Their code runs from the pinned version, in its own environment, and is not copied here. A failed reproduction is reported beside its transfer.

- **F, evalstats** (arXiv 2609.35815, Table 6). Reproduce: binary, single run, McNemar mid-p, Type I error at 20 items, published as 0.009. Command: harness case `pvalues --mode pairwise --eval-types binary --reps 300 --sizes 20 --seed 42 --workers 1`. The paper does not state its exact command, so a match means 0.004 to 0.014 and is worded as "consistent with". The rate is pooled over the harness's null scenarios (12 base rates at 5 correlation levels, 300 repeats each), so chance alone moves it far less than this band. Transfer: its default comparison at 18 x 1, 20 x 1 and 20 x 3.
- **G, July replay** (1117405c, arXiv 2607.12338). Reproduce: `run_appworld_count_budget_replay.py` with its defaults (seed 20260610) on its shipped table (md5 `6403c15b58eed4d24804622d0295998b`), matching the 8 rows of its minimum-budget file (md5 `104915ff8d483a86df49f744b250c95f`): budgets exactly, unresolved rates to 1e-9. Transfer: with against without skills in each of the 17 setups, thresholds 0, 5 and 10 points, at most 5% wrong decisions each way and 25% unresolved. An error rate resting on fewer than 3 setups prints "not estimable".
- **H, SWE-Skills-Bench** (4d3450d, `ALL_combined_cells.csv`, md5 `245ffcba4014024627bbbdccba378552`). The unit is one skill in one of the 4 setups. Draw 3 or 5 of its 10 batches, 1,000 times, and compare the verdict with the sign of the mean over all batches not drawn, "unresolved" when that mean is 0. Rules applied: any positive difference, NVIDIA thresholds, paired t, and the dotnet sign test at 5. The sign-flip test cannot speak at 3 or 5 batches. The others need pass or fail trials and are left out.
- **I, skill-placebo** (caeb74c, main run). Check 1: the 10 comparisons among its 5 placebo arms, as counts, provided all five ran in the same harness; otherwise only pairs that did. Check 2: reproduce its cost ratio for superpowers, 0.98 [0.91, 1.06], within 0.01 on each number, then print this repository's cost interval beside theirs for all 9 skills.

## 11. Sensitivity checks

Only cells with exactly 3 trials per arm; one setup per model (the first by name). Each repeats section 8 and is reported whether or not it agrees.

## 12. Known limits

One benchmark, thin cells, k at most 3, constructed truth in A, B and D, and random pairing. Pooling both arms in A pulls pass rates towards the middle, which can make false verdicts more common than in a true placebo, and the A/A check shows by how much for one arm. The planted effects are not independent of how hard a task is: a task that always fails can only gain, and one that always passes can only lose, which also shrinks the spread below its label. The realised figures are printed for that reason.
