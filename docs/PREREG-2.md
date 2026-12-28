# Study rules, part 2: do the four findings hold on a second dataset?

Status: fixed on 2026-12-23, before anyone working on this study opened a result file of the second dataset. The first dated record of this file, or of its SHA-256 fingerprint, gives its date. Later changes go in a dated "Deviations" section and never replace the text here.

## 1. Question

An eval is a small test: an AI agent tries a few tasks in two versions, and the results are compared. A run is one try at one task. A decision rule turns the results into a verdict: helps, harms or no verdict. A layout is how the runs are split, for example nine tasks tried once or three tasks tried three times.

The first study built many small evals from recorded runs on one public set of tasks, SkillsBench. It found that:

1. most evals of 18 runs miss a real gain;
2. the decision rule matters more than the layout;
3. more runs help more than a better layout;
4. with only 18 runs, nine tasks tried once are narrowly better than three tasks tried three times.

We now ask whether each finding also holds on other tasks, with other agents. The recorded runs in the second dataset involve no skills. We compare an agent with itself, compare agents that really differ, and in some cases add an artificial gain of known size. None of this shows whether skills work.

## 2. What we already know

- The dataset's paper (arXiv 2602.07150, version 3) was read before these rules were written. Its Table 1 is copied in section 3. Those averages fix the size of the differences in part R, so the sizes in section 6 are known here and are not findings.
- The paper reports that repeated runs of one setting differ by 2.2 to 6.0 points over all 500 tasks. It does not test the decision rules of skill-eval tools or evals of a few tasks, as far as we found.
- Two papers use benchmark results to ask how few tasks are enough: arXiv 2607.12338, which the first study reproduces, and arXiv 2603.23749. We found none that compares tasks with repeats under the rules of skill-eval tools, and we don't claim to be first.
- The dataset card, folder names, file names and file sizes were seen. No list of solved tasks, no per-task figure and no trajectory was seen.
- The first study's results are known. Section 7 states them, so that agreement can be judged by a bar set in advance.

## 3. Data

- Source: `ASSERT-KTH/agentic-evals-artifacts` on Hugging Face, revision `5db0c4b69382d160a313d7ceaded915398c63e13`, licence CC BY 4.0. The authors ran the agents. The analysis is ours.
- SWE-bench Verified, 500 tasks. The 12 settings, with 10 runs each, are numbered as below. Settings 1 to 6 use each model's usual temperature and are the main roster. Settings 7 to 12 use temperature 0 and are reported apart.

| # | Folder | Temperature | Mean, lowest and highest run in the paper, % |
|---|---|---|---|
| 1 | `nano-agent-Qwen_Qwen3-32B` | 0.6 | 16.4, 15.0, 17.2 |
| 2 | `nano-agent-agentica-org_DeepSWE-Preview` | 1.0 | 31.4, 28.8, 32.4 |
| 3 | `nano-agent-mistral_devstral-2512` | 0.2 | 63.5, 61.8, 65.0 |
| 4 | `r2e-gym-Qwen_Qwen3-32B` | 0.6 | 23.9, 21.4, 26.4 |
| 5 | `r2e-gym-agentica-org__DeepSWE-preview` | 1.0 | 34.4, 31.6, 37.0 |
| 6 | `r2e-gym-mistral_devstral-2512` | 0.2 | 34.9, 32.2, 37.0 |
| 7 | `nano-agent-Qwen_Qwen3-32B-temp0` | 0 | 16.4, 14.4, 18.0 |
| 8 | `nano-agent-agentica-org_DeepSWE-Preview__temp0` | 0 | 20.4, 18.2, 21.4 |
| 9 | `nano-agent-mistral_devstral-2512__temp0` | 0 | 63.8, 60.6, 66.6 |
| 10 | `r2e-gym-Qwen_Qwen3-32B__temp0` | 0 | 22.3, 19.8, 25.2 |
| 11 | `r2e-gym-agentica-org__DeepSWE-preview__temp0` | 0 | 19.2, 17.0, 21.6 |
| 12 | `r2e-gym-mistral_devstral-2512__temp0` | 0 | 35.4, 32.0, 37.8 |

- Runs are numbered 0 to 9 by the number that ends the run folder's name. In each run folder the one SWE-bench report is read: the file whose name ends in `__run_<number>__<code>.json` or in `.run_<number>__preds.jsonl__<code>.json`. Settings 8 and 11 use the second form. It was added after a check of the file names, before any report was opened. If no such file or more than one exists, the run counts as a missing report. From the report, `resolved_ids` and `error_ids` are read. The names, sizes and SHA-256 hashes of all files read are saved before any score is computed. The task list is every id named in any `*_ids` field of the reports, and it must hold 500 ids.
- A run passes a task when the task is in `resolved_ids`. Every other outcome is a fail, including an empty patch and an evaluation error, as in the paper's own rates.
- Check before any draw: 10 reports for each setting, and each setting's mean, lowest and highest run equal to the table when rounded to one decimal. A setting with a missing report is left out and named. A setting that is complete and does not match stays in, and the mismatch is published. The one exception is a setting whose three figures match another row of the table and not its own. It is left out and named, because its folder may hold the wrong runs. The reports of setting 11 carry the other agent program's name, so this can happen.

## 4. Draws

- Seeds: numpy `Generator(PCG64)` from `SeedSequence([20261223, part, setting or pair, layout, spread, lift])`. Parts are S = 1, P = 2, R = 3. Layouts are numbered from 1 in the order of the table below, spreads run low, central, high, none as 1 to 4, and lifts 0 and 0.20 as 1 and 3. A 0 marks an entry that does not apply. Parts S and R plant nothing, so their spread and lift are both 0. Check number c in section 10 adds 10c to the part. The cutoffs of section 9 use part 61 with the pair number in part R, and part 62 with the setting number in part P. The repeated evals of section 9 use part 63 with the pair number. The intervals of section 7 use part 71 with the test number, and one generator per test: all settings of part P first, then all pairs of part R. In check c they use part 71 + 10c.
- 10,000 evals for each combination. Tasks are drawn without replacement. Runs are drawn without replacement within a task and never appear twice in one eval.
- Layouts, as tasks x repeats in each arm:

| Runs in the eval | Layouts |
|---|---|
| 18 | 3 x 3, 9 x 1 |
| 30 | 3 x 5, 5 x 3, 15 x 1 |
| 60 | 6 x 5, 10 x 3, 30 x 1 |
| 120 | 12 x 5, 20 x 3, 60 x 1 |

- Every layout uses at most 60 of 500 tasks, so the small task pool of the first study is no longer a limit.

## 5. Decision rules

The first study's code, unchanged: SkillCheck, dotnet sign test, vally-cli McNemar, agent-skill-eval, skill-eval-harness, NVIDIA SkillEvaluator, any positive difference, and paired t. "Cannot speak" keeps its meaning. skill-eval-harness is run up to 20 tasks, because its exact test is too slow beyond that. evalstats is left out, because it needs its own environment and cannot speak at the two main layouts.

## 6. Parts

- **S, the same agent twice.** Both arms come from one setting, as separate runs. The true difference is zero on every task by construction, with no label shuffling. Any verdict is false.
- **P, planted effects.** As parts B and D of the first study: an average effect of 0 or of 20 points, spread over tasks. Part P draws its own evals in the way part S does, with part P's seed, and plants the effects in the same call. The pass rate p_t is taken from all 10 runs.
  - This dataset has no skills, so it cannot tell us how far skill effects spread. The three spreads are therefore the first study's averages over its 17 setups: 0.2249 (low), 0.3286 (central) and 0.4063 (high).
  - Both effects at the central spread, and 20 points at spread 0, run at every layout. Both effects at the low and high spread run at 3 x 3 and 9 x 1 only.
  - The spread names what is drawn, before effects are cut to fit. A task that passed in 0 or 10 of 10 runs can move one way only, so the realised spread is smaller. In the first study the central spread came out at 0.245 with no average effect and 0.261 with 20 points, averaged over setups. The realised spread and the number of such tasks are printed for each setting.
  - A setting where 20 points cannot be reached is listed and left out, in both effects where the two are compared.
- **R, real differences.** The two arms are two settings that differ in temperature, in agent program or in model. Model pairs at the usual temperatures also differ in temperature, because each model has its own. Nothing is planted. The setting with the higher published average is always the "with" arm, so "helps" is the right verdict. The reference is the difference over all 500 tasks and 10 runs. Its error is the standard error from run-to-run variation with the 500 tasks held fixed: the square root of the sum over tasks and arms of p(1 - p)/9, divided by 500, where p is the task's pass rate in that arm.

| # | Settings, higher first | What differs | Published gap, points |
|---|---|---|---|
| 1 | 1 and 7 | temperature | 0.0 |
| 2 | 9 and 3 | temperature | 0.3 |
| 3 | 12 and 6 | temperature | 0.5 |
| 4 | 6 and 5 | model and temperature | 0.5 |
| 5 | 4 and 10 | temperature | 1.6 |
| 6 | 5 and 2 | program | 3.0 |
| 7 | 4 and 1 | program | 7.5 |
| 8 | 5 and 4 | model and temperature | 10.5 |
| 9 | 6 and 4 | model and temperature | 11.0 |
| 10 | 2 and 8 | temperature | 11.0 |
| 11 | 2 and 1 | model and temperature | 15.0 |
| 12 | 5 and 11 | temperature | 15.2 |
| 13 | 3 and 6 | program | 28.6 |
| 14 | 3 and 2 | model and temperature | 32.1 |
| 15 | 3 and 1 | model and temperature | 47.1 |

  Nine more pairs, all at temperature 0, are run and shown apart. They are numbered 16 to 24, again with the higher average first: 12 and 11, 8 and 11, 10 and 7, 10 and 11, 12 and 10, 8 and 7, 9 and 12, 9 and 8, 9 and 7. That makes 24 pairs, of which 18 differ in one thing.

  Pairs 1 to 4 are called "close to zero", pairs 8 to 12 "medium" and pairs 13 to 15 "large". Pairs 5 to 7 are shown and belong to no group. If the reference of a pair falls outside its group's range (under 1 point, 10 to 16 points, over 25 points), the pair stays in its group and the difference is published.

  For each pair the spread of the task differences is estimated as in section 6 of the first study. It is printed beside the planted spreads.

## 7. Four tests, one per finding

In plain words, with every pass mark set before we look:

- Finding 1 holds if fewer than half of 18-run evals notice a real gain.
- Finding 2 holds if changing the rule moves the share of false verdicts more than changing the layout does.
- Finding 3 holds if adding 12 runs helps more than splitting 18 runs in the better way.
- Finding 4 holds if nine tasks tried once are still the recommended choice.

A false verdict means "helps" or "harms" when there is no average difference. A result too close to its mark to separate from chance is reported as unsettled.

The exact tests follow. All use SkillCheck's rule unless stated. Rates are equal-weight means over the main roster, or over the five medium pairs. All results are published.

| Finding | Test | It holds when | First study |
|---|---|---|---|
| 1 | Share of "helps" at 3 x 3 and at 9 x 1, in part P (20 points, central spread) and in part R (medium pairs) | all four shares are under 50% | 21.6% and 18.3%, planted 20 points |
| 2 | Part P, no average effect, central spread, 3 x 3 and 9 x 1, with SkillCheck, vally-cli, any positive difference and paired t. Average gap in false verdicts between two rules on one layout, minus the average gap between the two layouts under one rule | above 0, both with and without any positive difference | 38.8 against 2.0 points, and 4.5 against 2.1 without it |
| 3 | Rise in "helps" from the better 18-run layout to 5 x 3, minus the gap between the two 18-run layouts, in part P (20 points, central spread) and in part R (medium pairs) | above 0 in both | 8.0 against 3.3 points, planted 20 points |
| 4 | Part P, the decision of section 8 of the first study, word for word, at the central spread | the decision is 9 x 1 | 9 x 1 at all three spreads |

- Gaps are absolute differences between two roster means. In test 2 the first average is over all pairs of the named rules and both layouts, and the second is over the named rules. In test 3 "better" means the higher share of "helps".
- The other rules are left out of test 2. NVIDIA's gives the same verdicts as any positive difference at these sizes, and the rest can't speak at 3 x 3.
- Test 3 covers the step from 18 to 30 runs. It uses 5 x 3 because that was the first study's 30-run layout. The steps to 60 and 120 runs are printed beside it.
- **Unsettled.** For tests 1 to 3, the 10,000 evals of each combination are resampled 2,000 times, with all rules' verdicts on one eval kept together. The whole quantity is computed again each time, and the 2.5% and 97.5% points give its interval. A quantity fails when its interval lies wholly on the wrong side of the mark. A test holds when every interval lies wholly on the right side, fails when any quantity fails, and is unsettled otherwise. A part with no usable setting or pair leaves tests 1 and 3 unsettled, unless the other part fails.
- Test 4 uses its own decision, which already contains intervals, computed as in section 7 of the first study. When rule 3 of that decision gives no recommendation, the test is unsettled.
- Test 4 is repeated at the low and high spread. The net advantage of 9 x 1 over 3 x 3 (fewer false verdicts minus fewer correct ones, in points) is always printed.

We expect tests 1 to 3 to pass, so a pass is weak evidence and a fail would be news. Test 4 can go either way. The sizes matter more than the four yes-or-no answers.

## 8. Sentences fixed now

These go on the README together, whatever they say. The first study's headline stays as it is.

Above them: "This second check doesn't test whether any skill works. We expected the first three findings to hold, so seeing them hold adds only a little confidence."

The finding is always spelled out, in these words:

1. "most evals of 18 runs miss a real gain"
2. "the rule used to judge an eval matters more than how its runs are split between tasks and repeats"
3. "adding runs helps more than splitting them better"
4. "with 18 runs, nine tasks tried once are narrowly better than three tasks tried three times"

- Holds: "This finding also holds on a second set of recorded runs, from coding agents that were given no skills: [finding]."
- Fails: "This finding did not hold on a second set of recorded runs, from coding agents that were given no skills: [finding]. Treat it as shown only for SkillsBench."
- Unsettled: "The second set of recorded runs can't settle this finding: [finding]."

For finding 4, two decisions have their own sentence in place of "Fails":

- 3 x 3: "On the second set of runs the advice reverses: three tasks tried three times are the better choice."
- A trade-off with no recommendation: "On the second set of runs we can't recommend either layout, because each is better at one thing."

Three additions apply where they are true:

- When the low, central and high spread don't all give the same sentence for finding 4: "This answer depends on how much a gain varies from task to task, which these runs can't tell us."
- For finding 4, when one layout is recommended and its net advantage over the other is under 5 points: "The advantage is small."
- For findings 2 and 4, when the realised central spread with no average effect at 3 x 3, averaged over the main roster, is below 0.179 (what the first study's low spread came to): "The planted gains varied less from task to task here than in the first study."

## 9. Also reported, with no test

- Every rule and layout in parts S, P and R, with helps, harms and no verdict in their own columns.
- **Budget or rule?** For each pair and layout, the cutoff is the smallest value c for which "average difference above c" occurs in at most 2.5% of separate part S evals of the lower setting. Its share of "helps" is shown beside SkillCheck's in part R, in the pairs close to zero, and in part P with no average effect at the central spread, where the cutoff comes from the same setting. For a lower setting at temperature 0, those part P evals are the ones of check 1 in section 10, which runs them at every layout for this purpose. If both miss the gain, the budget is too small. A gain that only SkillCheck misses counts against the rule only where the cutoff gives no more false "helps" than SkillCheck in part P.
- Part P with an average gain of 20 points and a drawn spread of 0.
- The chance of "helps" against the size of the real difference, for the 15 pairs at 18, 30, 60 and 120 runs. This is one chart.
- Verdicts in the pairs close to zero. Their average difference is within its own error of zero, so neither verdict is supported.
- Repeats up to 5 at equal cost, from the table in section 4.
- How often two evals on the same tasks give different verdicts (9 x 1, part R).

## 10. Checks on the result

Each repeats the tests it applies to and is published whether or not it agrees. No check can rescue a test that failed in section 7.

1. Temperature 0 roster (settings 7 to 12) in place of the main one, for part P. Tests 1 and 3 are then judged on their part P quantities alone.
2. Whole runs: each arm uses the same k run numbers for all its tasks, as a real eval would. This keeps anything shared by one run in place. The main draws follow the first study, whose data has no run numbers, so that the two can be compared. This check is shown right beside the four tests.
3. Without the tasks whose id starts with `django__`, a project that supplies a large share of this benchmark.
4. Without tasks that are in `error_ids` in any run of the settings compared: the one setting in part P, the two settings in part R. The number of tasks left out is printed for each setting and pair.
5. Split reference: in part R, runs 0 to 4 of each setting supply the evals and runs 5 to 9 the reference. For the 15 main pairs at every layout, reported are the sign and size of that mean difference beside the full one, and the share of all evals whose "helps" or "harms" disagrees with its sign. A reference of exactly 0 has no sign, so no share is given. It changes no test.

## 11. Gates

0. The code and its tests, run on made-up data, are committed before the result files are downloaded.
1. Part S at 9 x 1 for any positive difference must match a direct calculation from the pass counts within four standard errors, for "helps" and for "harms" in each setting. The standard error is that of a share over 10,000 evals. A fixed limit of 1 point was dropped after the run on made-up data, because it would often fail by chance.
2. In part P, the mean of the planted effects over all tasks of the setting must be within 0.1 point of 0 or of 20. The mean difference seen over the evals must agree with 0 or 20 points within five standard errors, taken over evals, in every cell of part P, checks included. Five is used because there are about 600 such cells.
3. Two runs of the script must give the same file, byte for byte.
4. The first study's own checks must still pass, with no change to its files.

A failed gate after two fix rounds stops the study, and that is published.

## 12. Limits

- One benchmark of Python bug fixes, three open models and two agent programs. The settings share models and tasks, so the 15 pairs aren't 15 independent tests.
- Differences between agents may not behave like the effect of a skill.
- The planted spread comes from the first study, and cutting effects to fit changes it. Tests 2 and 4 rest on it.
- The reference uses the same runs that the evals are drawn from. With 5,000 runs in each setting its error is small, and it is printed.
- The task and run draws estimate rates for this archive. 10,000 draws don't add new agents or tasks.
- 10 runs per task limit repeats to 5 in each arm.
- The intervals cover simulation noise only.

## 13. More sizes for the first dataset

A separate, descriptive table for the `plan` command, from the first study's data and code: 30 x 1, 30 x 3 and 40 x 1 tasks, and average gains of 5, 15 and 30 points. It uses SkillCheck's rule and each setup's central spread, drawn with `draws.placebo` and seeds `[20261223, 7, setup, layout, 2, lift]`, where layouts and gains are numbered 1 to 3 in the order given. A setup is left out of a layout when it has fewer tasks than the layout, and of a gain it cannot reach, and is counted. It tests nothing and changes no result.
