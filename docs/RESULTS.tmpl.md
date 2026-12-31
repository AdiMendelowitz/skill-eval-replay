# More results

<!-- figure title-results -->

Where do the numbers in the [README](../README.md) come from? This page shows the evidence behind them.

## Where the numbers come from

<!-- figure method -->

- SkillsBench, a public benchmark of agent skills, holds {{ s2-result-primary/rows :: int }} usable trials. A trial is one run of one task.
- The main result draws on {{ data/trials_study_setups :: int }} of them, from {{ replay-core/summary/headline/main/central/setups :: int }} agent setups with {{ replay-core/setups :: min:tasks }} to {{ replay-core/setups :: max:tasks }} tasks each. A setup is an agent tool plus a model ([the full list](METHOD.md#9-the-17-setups)).
- We drew many small evals from these trials and judged each one by the rule of SkillCheck, an existing tool.
- Within one eval no run is used twice. Different evals share runs, because each task has only a few.
- Simulation noise moves each of the four rates by at most 0.2 points either way. More draws from the same trials would tell us nothing about new tasks or other benchmarks.

## Does the answer hold?

<!-- figure decide -->

- The rule was fixed before the results. It prefers the layout with fewer false verdicts when that saving is at least as large as the loss in correct verdicts.
- The rule counts a point of false verdicts and a point of missed gains as equally bad. That is a choice, so weigh them by what each mistake would cost you.
- The saving is larger than the loss by {{ derived/saving_minus_loss :: pp1 }} points, with a 95% interval from {{ derived/gap_low :: pp1 }} to {{ derived/gap_high :: pp1 }} for simulation noise alone.
- {{ @require_robust }}The recommendation is the same when effects vary less or more between tasks, with only the task and setup pairs that have exactly 3 trials on each side, and with one setup per model.

Five checks were added after the rules were published:

- With one setup left out at a time, {{ leave-one-out/setups/same :: int }} of {{ leave-one-out/setups/total :: int }} runs give the same recommendation.
- With one model left out at a time, {{ leave-one-out/models/same :: int }} of {{ leave-one-out/models/total :: int }} do.
- In {{ leave-one-out/setups/runs :: count_true:spread_dependent }} of the setup runs and {{ leave-one-out/models/runs :: count_true:spread_dependent }} of the model runs, the decision changes when effects vary less or more between tasks.
{{ @audit_check }}
- Without the 22 tasks where [only the skill states a rule that the grader checks](../map/README.md#when-do-skills-help-most), the main comparison also recommends 9 x 1. False verdicts are 7.1% at 3 x 3 and 4.4% at 9 x 1, and correct ones 20.6% and 18.2%. The recommendation changes to neither layout when effects vary less between tasks.

## What changes from setup to setup?

<!-- figure setups -->

- An added 20-point gain is noticed in {{ derived/noticed_low :: pct1 }} to {{ derived/noticed_high :: pct1 }} of three-task evals, so this hardly depends on the setup.
- Nine tasks give fewer false verdicts in {{ derived/fewer_false :: int }} of {{ derived/setups :: int }} setups. The saving is at least as large as the loss in {{ derived/covered :: int }} of {{ derived/setups :: int }}. Both counts were made after the results.
- On the recorded runs, nine tasks give up more. The rule says "helps" in {{ replay-core/summary/real_labels/3x3/rules/skillcheck/helps :: pct1 }} of evals at 3 x 3 and in {{ replay-core/summary/real_labels/9x1/rules/skillcheck/helps :: pct1 }} at 9 x 1. These evals come from one random half of each setup's tasks. Separately written code that used all of the tasks gave 22.9% and 17.6%, about 2 points more each, in the same order.
- The recorded results also vary more, because the gains differ between setups. The true answer isn't known for recorded runs, so these are only shares of verdicts.

## How often does a verdict change?

Two evals of the same nine tasks, each with its own runs, gave different SkillCheck verdicts in {{ replay-core/summary/real_labels/9x1/rules/skillcheck/flip_rate :: pct1 }} of cases. If any positive difference counts as "helps", they differed in {{ replay-core/summary/real_labels/9x1/rules/any_difference/flip_rate :: pct1 }}. These evals come from the same random halves. Separately written code that used all of the tasks gave 23.4% for SkillCheck, 2.6 points more.

## What if the gain is smaller, or there is none?

SkillCheck's rule, with three repeats of each task:

| Runs | Notices a 10-point gain | Notices a 20-point gain |
|---|---|---|
| 18 | {{ replay-core/summary/main/D|central|0.10|3x3/rules/skillcheck/helps :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|3x3/rules/skillcheck/helps :: pct1 }} |
| 36 | {{ replay-core/summary/main/D|central|0.10|6x3/rules/skillcheck/helps :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|6x3/rules/skillcheck/helps :: pct1 }} |
| 60 | {{ replay-core/summary/main/D|central|0.10|10x3/rules/skillcheck/helps :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|10x3/rules/skillcheck/helps :: pct1 }} |
| 120 | {{ replay-core/summary/main/D|central|0.10|20x3/rules/skillcheck/helps :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|20x3/rules/skillcheck/helps :: pct1 }} |

Three more sizes, with the same rule, averaged over the 17 setups:

| Layout | Notices a 5-point gain | Notices a 15-point gain | Notices a 30-point gain |
|---|---|---|---|
| 30 x 1 (60 runs) | {{ more-sizes/sizes/30x1|0.05/helps :: pct1 }} | {{ more-sizes/sizes/30x1|0.15/helps :: pct1 }} | {{ more-sizes/sizes/30x1|0.30/helps :: pct1 }} |
| 40 x 1 (80 runs) | {{ more-sizes/sizes/40x1|0.05/helps :: pct1 }} | {{ more-sizes/sizes/40x1|0.15/helps :: pct1 }} | {{ more-sizes/sizes/40x1|0.30/helps :: pct1 }} |
| 30 x 3 (180 runs) | {{ more-sizes/sizes/30x3|0.05/helps :: pct1 }} | {{ more-sizes/sizes/30x3|0.15/helps :: pct1 }} | {{ more-sizes/sizes/30x3|0.30/helps :: pct1 }} |

The false verdicts of the main result assume that a skill helps some tasks and hurts others, with an average of zero. When it changes nothing on any task, the two layouts are level: {{ replay-core/summary/main/A|3x3/rules/skillcheck/helps + replay-core/summary/main/A|3x3/rules/skillcheck/harms :: pct1 }} false verdicts at 3 x 3 and {{ replay-core/summary/main/A|9x1/rules/skillcheck/helps + replay-core/summary/main/A|9x1/rules/skillcheck/harms :: pct1 }} at 9 x 1. So the case for nine tasks rests on tasks reacting differently, which [they do in this benchmark](S2.md).

More tasks also beat more repeats on false verdicts at 36 and 60 runs, but they notice slightly fewer real gains ([the table](AB-CHECKS.md)).

## A second set of runs

Do the four findings hold on other tasks, with other agents? The second dataset holds {{ second/settings :: int }} agent setups that each tried the same {{ second/tasks :: int }} programming tasks {{ second/runs_each :: int }} times. None of them used a skill.

- To count false verdicts, we gave an agent artificial gains and losses that average zero, so any verdict is wrong.
- To count missed gains, we added an artificial 20 points on average, called a planted gain. We also compared agents that really differ by about {{ second/medium_low :: per100 }} to {{ second/medium_high :: per100 }} points.

<!-- figure second-gaps -->

With 18 runs, a real gap of {{ second/medium_low :: per100 }} to {{ second/medium_high :: per100 }} points goes unnoticed in about {{ second/missed_in_10 :: int }} of 10 evals. With 120 runs (20 tasks, 3 times each), it is noticed in {{ second/noticed_low :: per100 }}% to {{ second/noticed_high :: per100 }}% of them, depending on the pair.

### The four tests

All four findings met the mark set in advance. The fourth, nine tasks over three, met it by {{ second/net :: num1 }} points, which is within simulation noise. These runs don't settle which layout is better ([why](#where-the-second-dataset-is-less-clear)). The last column repeats each test with whole runs kept together, as in a real eval.

| Finding and measure | It holds when | Result | Whole runs |
|---|---|---|---|
| 1. Planted gain noticed, 3 x 3 | under 50% | {{ second-dataset/tests/1/quantities/P 3x3/point :: pct1 }} | {{ second-dataset/checks/2/1/quantities/P 3x3/point :: pct1 }} |
| 1. Planted gain noticed, 9 x 1 | under 50% | {{ second-dataset/tests/1/quantities/P 9x1/point :: pct1 }} | {{ second-dataset/checks/2/1/quantities/P 9x1/point :: pct1 }} |
| 1. Real gap noticed, 3 x 3 | under 50% | {{ second-dataset/tests/1/quantities/R 3x3/point :: pct1 }} | {{ second-dataset/checks/2/1/quantities/R 3x3/point :: pct1 }} |
| 1. Real gap noticed, 9 x 1 | under 50% | {{ second-dataset/tests/1/quantities/R 9x1/point :: pct1 }} | {{ second-dataset/checks/2/1/quantities/R 9x1/point :: pct1 }} |
| 2. Rule over layout, four rules | above 0 | {{ second-dataset/tests/2/quantities/all four rules/point :: pp1 }} points | {{ second-dataset/checks/2/2/quantities/all four rules/point :: pp1 }} points |
| 2. Rule over layout, three rules | above 0 | {{ second-dataset/tests/2/quantities/without any positive difference/point :: pp1 }} points | {{ second-dataset/checks/2/2/quantities/without any positive difference/point :: pp1 }} points |
| 3. More runs, planted gain | above 0 | {{ second-dataset/tests/3/quantities/P/point :: pp1 }} points | {{ second-dataset/checks/2/3/quantities/P/point :: pp1 }} points |
| 3. More runs, real gap | above 0 | {{ second-dataset/tests/3/quantities/R/point :: pp1 }} points | {{ second-dataset/checks/2/3/quantities/R/point :: pp1 }} points |
| 4. Net advantage of nine tasks | chooses 9 x 1 | {{ second-dataset/tests/4/spreads/central/net_advantage_of_9x1 :: num1 }} points | {{ second-dataset/checks/2/4/spreads/central/net_advantage_of_9x1 :: num1 }} points |

- Test 2 measures how much more the choice of rule moves false verdicts than the choice of layout does. The second line leaves out "any improvement counts".
- Test 3 measures how much more 12 extra runs help than splitting 18 runs in the better way.
- For tests 1 to 3, every 95% interval stays on the same side of its mark. The intervals cover simulation noise only. The results file doesn't store the verdict of each eval, so checking the intervals takes a new run of the study.

### Where the second dataset is less clear

- **Nine tasks against three.** The advantage is {{ second/net :: num1 }} points, with a 95% interval from {{ second/net_low :: num1 }} to {{ second/net_high :: num1 }} for simulation noise alone. Three of the four repeat checks choose neither layout. They are the checks for the six setups labelled temperature 0, with whole runs kept together, and without the tasks from the Django project. Only the check without tasks that ended in an error still chooses nine tasks.
- **Two folders are probably swapped.** Both hold runs of the model DeepSWE, one labelled with the agent program nano-agent and one with r2e-gym at temperature 0. The reports in each are named after the other program. The pass rates of the tasks point the same way. We kept the labels, as the rules require. If the two are exchanged, nine tasks save {{ swapped-folders/test4/exchanged/main/central/saving :: int }} false verdicts and lose {{ swapped-folders/test4/exchanged/main/central/loss :: int }} correct ones in {{ swapped-folders/evals_each_group :: int }} evals, so neither layout is chosen. At temperature 0, nine tasks are then chosen. On planted gains, the first three findings still meet their marks ([the evidence](DEVIATIONS.md#the-second-dataset-2026-12-23-and-2026-12-24)).
- **An exact tie.** When gains vary little from task to task, nine tasks save exactly as much as they lose. The rule gives a tie to nine tasks, but the program reported a trade-off because of a rounding error ([what changed](DEVIATIONS.md)).
- **The rule misses gains too.** At 9 x 1, SkillCheck's rule notices {{ second-dataset/summary/R/medium/9x1/rules/skillcheck/helps :: pct1 }} of the real gaps of {{ second/medium_low :: per100 }} to {{ second/medium_high :: per100 }} points. A simple cutoff on the average difference notices {{ second-dataset/summary/R/medium/9x1/above_cutoff :: pct1 }} and gives fewer false "helps". Both miss most gaps, so 18 runs are too few under either rule.
- **Agents that hardly differ.** In four pairs less than 1 point apart, the rule still gives a verdict in {{ second/close_3_low :: pct1 }} to {{ second/close_3_high :: pct1 }} of evals at 3 x 3 and in {{ second/close_9_low :: pct1 }} to {{ second/close_9_high :: pct1 }} at 9 x 1, depending on the pair.
- **A check on the true gaps.** When half of the runs supply the evals and the other half the true gap, {{ second/sign_kept :: int }} of {{ second/sign_total :: int }} pairs keep the same sign. The one that flips is less than 1 point apart.

The tests were fixed in [part 2 of the rules](PREREG-2.md) before any result file was opened. In those rules, "spread" means how much a gain varies from task to task, and the "main roster" is the six setups that aren't labelled temperature 0. That file stayed private at first. Its fingerprint was saved [in this gist](https://gist.github.com/AdiMendelowitz/362f8fae4fc325fcd507a63c369e1305) on 24 December, before the download, so anyone can check that the two match. The remaining numbers are in `expected/second-dataset.json`.

## How other tools judge the same evals

The figure in the [README](../README.md#the-rule-matters-more-than-the-layout) shows the false and correct verdicts of each tool's rule.

"Cannot speak" means that no possible result of that size gives a verdict. The other answers, when skills really add 20 points:

| Rule | 3 x 3: wrong "harms" | 3 x 3: no verdict | 9 x 1: wrong "harms" | 9 x 1: no verdict |
|---|---|---|---|---|
| SkillCheck | {{ replay-core/summary/main/D|central|0.20|3x3/rules/skillcheck/harms :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|3x3/rules/skillcheck/nothing :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/skillcheck/harms :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/skillcheck/nothing :: pct1 }} |
| dotnet sign test | {{ replay-core/summary/main/D|central|0.20|3x3/rules/dotnet :: text }} | {{ replay-core/summary/main/D|central|0.20|3x3/rules/dotnet :: text }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/dotnet/harms :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/dotnet/nothing :: pct1 }} |
| vally-cli McNemar | {{ replay-core/summary/main/D|central|0.20|3x3/rules/vally/harms :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|3x3/rules/vally/nothing :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/vally/harms :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/vally/nothing :: pct1 }} |
| agent-skill-eval | {{ replay-core/summary/main/D|central|0.20|3x3/rules/agent_skill_eval :: text }} | {{ replay-core/summary/main/D|central|0.20|3x3/rules/agent_skill_eval :: text }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/agent_skill_eval :: text }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/agent_skill_eval :: text }} |
| skill-eval-harness | {{ replay-core/summary/main/D|central|0.20|3x3/rules/harness :: text }} | {{ replay-core/summary/main/D|central|0.20|3x3/rules/harness :: text }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/harness/harms :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/harness/nothing :: pct1 }} |
| NVIDIA thresholds (adapted) | {{ replay-core/summary/main/D|central|0.20|3x3/rules/nvidia/harms :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|3x3/rules/nvidia/nothing :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/nvidia/harms :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/nvidia/nothing :: pct1 }} |
| Any positive difference | {{ replay-core/summary/main/D|central|0.20|3x3/rules/any_difference/harms :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|3x3/rules/any_difference/nothing :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/any_difference/harms :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/any_difference/nothing :: pct1 }} |
| Paired t test | {{ replay-core/summary/main/D|central|0.20|3x3/rules/paired_t/harms :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|3x3/rules/paired_t/nothing :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/paired_t/harms :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/paired_t/nothing :: pct1 }} |
| evalstats | {{ replay-core/summary/main/D|central|0.20|3x3/rules/evalstats :: text }} | {{ replay-core/summary/main/D|central|0.20|3x3/rules/evalstats :: text }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/evalstats :: text }} | {{ replay-core/summary/main/D|central|0.20|9x1/rules/evalstats :: text }} |

- These are selected rules, adapted to pass or fail trials (PREREG section 4), so this doesn't judge whole tools.
- NVIDIA's thresholds were built for that tool's own graded score. At 18 runs they reduce to the sign of the difference.
- The dotnet row leaves out that tool's 20% practical floor and its judge votes.

## Worked example: two briefs, 12 tasks

Which of two sets of instructions (briefs) passes more often, and which one costs less for each success?

Both were given to the same small model, Haiku. Each brief ran 3 times on each of 12 tasks. That eval's own rules excluded one run, so `data/example-claims-check/runs.json` holds {{ data/example_runs :: int }} runs.

```math
\mathrm{cost\ per\ success} = \frac{\mathrm{total\ cost\ of\ all\ runs}}{\mathrm{number\ of\ successful\ runs}}
```

<!-- figure worked -->

- The two briefs passed equally often. The pass-rate difference is {{ example-claims-check/itt/pass_rate/mean :: num3 }} [{{ example-claims-check/itt/pass_rate/interval/0 :: num3 }}, {{ example-claims-check/itt/pass_rate/interval/1 :: num3 }}], so the interval still allows a gain or a loss of about {{ example-claims-check/itt/pass_rate/interval/1 :: pp0 }} points.
- The cost per success ratio is {{ example-claims-check/itt/ratio/ratio :: num3 }} [{{ example-claims-check/itt/ratio/ratio_interval/0 :: num3 }}, {{ example-claims-check/itt/ratio/ratio_interval/1 :: num3 }}]. A cost penalty is likely but not established.
- With {{ example-claims-check/itt/ratio/tasks :: int }} tasks, read the interval of the ratio as roughly 90 per cent ([METHOD, section 8](METHOD.md#8-coverage-study)).

```
uv run python tools/skill_eval_stats.py ratio data/example-claims-check/runs.json --a claims_check --b plain --seed 20261216
```

The nearest size that the `plan` command covers is 10 tasks x 3 repeats (60 runs). At that size, SkillCheck's rule gives {{ replay-core/summary/main/B|central|0.00|10x3/rules/skillcheck/helps + replay-core/summary/main/B|central|0.00|10x3/rules/skillcheck/harms :: pct1 }} false verdicts. At a 20-point lift it gives {{ replay-core/summary/main/D|central|0.20|10x3/rules/skillcheck/helps :: pct1 }} correct ones and no verdict in {{ replay-core/summary/main/D|central|0.20|10x3/rules/skillcheck/nothing :: pct1 }}.

## Our own three-answer rule

Can a rule of our own do better? {{ @j_verdict }}

<!-- figure split -->

- Most rules can only say "helps", "harms" or nothing. The candidates here are existing tests that can also say "no gain of 10 points or more", which tells silence apart from a real "no".
- It beats an existing rule only when, at both sizes, it has at least 1 point more correct verdicts with no more than 1 point more false ones.

<!-- figure own -->

### How the rule was chosen and tested

On one half of each setup's tasks, the winner had the most correct "helps" at a 20-point lift, averaged over three sizes, with at most 5% false verdicts at each.

| Candidate | 9 x 1 false | 9 x 1 correct | 18 x 1 false | 18 x 1 correct | 6 x 3 false | 6 x 3 correct |
|---|---|---|---|---|---|---|
| 1. Paired t interval | {{ replay-core/summary/part_j/choice/j1_paired_t/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/choice/j1_paired_t/9x1/correct :: pct1 }} | {{ replay-core/summary/part_j/choice/j1_paired_t/18x1/false :: pct1 }} | {{ replay-core/summary/part_j/choice/j1_paired_t/18x1/correct :: pct1 }} | {{ replay-core/summary/part_j/choice/j1_paired_t/6x3/false :: pct1 }} | {{ replay-core/summary/part_j/choice/j1_paired_t/6x3/correct :: pct1 }} |
| 2. Sign-flip test | {{ replay-core/summary/part_j/choice/j2_sign_flip/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/choice/j2_sign_flip/9x1/correct :: pct1 }} | {{ replay-core/summary/part_j/choice/j2_sign_flip/18x1/false :: pct1 }} | {{ replay-core/summary/part_j/choice/j2_sign_flip/18x1/correct :: pct1 }} | {{ replay-core/summary/part_j/choice/j2_sign_flip/6x3/false :: pct1 }} | {{ replay-core/summary/part_j/choice/j2_sign_flip/6x3/correct :: pct1 }} |
| 3. Sign test | {{ replay-core/summary/part_j/choice/j3_sign_test/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/choice/j3_sign_test/9x1/correct :: pct1 }} | {{ replay-core/summary/part_j/choice/j3_sign_test/18x1/false :: pct1 }} | {{ replay-core/summary/part_j/choice/j3_sign_test/18x1/correct :: pct1 }} | {{ replay-core/summary/part_j/choice/j3_sign_test/6x3/false :: pct1 }} | {{ replay-core/summary/part_j/choice/j3_sign_test/6x3/correct :: pct1 }} |

The other half tested it, and the figure above shows the correct verdicts. These are the false ones:

| Rule | False verdicts, 9 x 1 | False verdicts, 6 x 3 |
|---|---|---|
| Chosen: paired t with three answers | {{ replay-core/summary/part_j/test/j1_paired_t/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/test/j1_paired_t/6x3/false :: pct1 }} |
| Candidate 2 | {{ replay-core/summary/part_j/test/j2_sign_flip/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/test/j2_sign_flip/6x3/false :: pct1 }} |
| Candidate 3 | {{ replay-core/summary/part_j/test/j3_sign_test/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/test/j3_sign_test/6x3/false :: pct1 }} |
| SkillCheck | {{ replay-core/summary/part_j/test/skillcheck/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/test/skillcheck/6x3/false :: pct1 }} |
| dotnet sign test | {{ replay-core/summary/part_j/test/dotnet/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/test/dotnet/6x3/false :: pct1 }} |
| vally-cli McNemar | {{ replay-core/summary/part_j/test/vally/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/test/vally/6x3/false :: pct1 }} |
| skill-eval-harness | {{ replay-core/summary/part_j/test/harness/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/test/harness/6x3/false :: pct1 }} |
| NVIDIA thresholds (adapted) | {{ replay-core/summary/part_j/test/nvidia/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/test/nvidia/6x3/false :: pct1 }} |
| Any positive difference | {{ replay-core/summary/part_j/test/any_difference/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/test/any_difference/6x3/false :: pct1 }} |
| Paired t test | {{ replay-core/summary/part_j/test/paired_t/9x1/false :: pct1 }} | {{ replay-core/summary/part_j/test/paired_t/6x3/false :: pct1 }} |

- Candidates 2 and 3 were correct in {{ replay-core/summary/part_j/test/j2_sign_flip/9x1/correct :: pct1 }} of evals at 9 x 1 and in {{ replay-core/summary/part_j/test/j2_sign_flip/6x3/correct :: pct1 }} at 6 x 3.
- The paired t test alone matches the chosen rule, which only adds the third answer, so it is left out of the comparison.
- agent-skill-eval and evalstats cannot speak at these sizes.
- The third answer can be wrong too. At a planted 20-point lift the chosen rule said "no gain of 10 points or more" in {{ replay-core/summary/part_j/test/j1_paired_t/9x1/no_gain_false :: pct1 }} of evals at 9 x 1 and in {{ replay-core/summary/part_j/test/j1_paired_t/6x3/no_gain_false :: pct1 }} at 6 x 3.

## Harm per task

Can a skill make an agent worse? We did not find significant harm on any of the {{ replay-core/summary/part_e/all_setups/tasks :: count }} tasks.

<!-- figure harm -->

- Averaged over the agent setups instead of over all runs, 13 of the 89 tasks score lower with skills, as the [README](../README.md#skills-helped-on-most-tasks) shows. One task changes sides.
- Each task has its own permutation test for a lower pass rate with skills, stratified by setup, with Benjamini-Hochberg at 10%.
- More tasks score lower with skills than one shared effect would produce, so the benefit varies by task ([the reanalysis](S2.md)).
- A task with no true effect can still score lower by chance. An independent reanalysis ([arXiv 2611.33943](https://arxiv.org/abs/2611.33943)) also found no significant loss on any task.
- Some losses may still be real. In that paper, agent and task pairs picked for an apparent loss averaged about 7 points lower with skills on held-out trials. For 15 of the 89, even the runs of all setups together could not have shown harm on their own. The task closest to being flagged was suricata-custom-exfil. It scored 11 points lower with skills over all setups (p = 0.004) and 19 points lower in the 17 setups of this study (p = 0.0014), where a task flagged alone needs 0.0011.

## Recreated projects

Does this code reproduce what others published? We recreated one result from each of three projects, and all three match. For the fourth, SWE-Skills-Bench, we didn't recreate a published result. We checked that we had the right data file and drew new small evals from it. The readings for these parts, F to I, were written down after the core results had been seen.

### F, evalstats

The recreated rate of false verdicts (type I error) is a {{ replay-F/result :: text }}. The figure shows its default comparison on this study's evals.

<!-- figure evalstats -->

On placebo evals, where both sides are a mix of the same trials, the false verdicts are {{ replay-F/transfer/cells/A|18x1/helps + replay-F/transfer/cells/A|18x1/harms :: pct1 }} at 18 x 1, {{ replay-F/transfer/cells/A|20x1/helps + replay-F/transfer/cells/A|20x1/harms :: pct1 }} at 20 x 1 and {{ replay-F/transfer/cells/A|20x3/helps + replay-F/transfer/cells/A|20x3/harms :: pct1 }} at 20 x 3.

### G, July replay

How many runs does an eval need? This project studies that question, and the rerun is a {{ replay-G/result :: paren }}.

- On this benchmark every minimum budget is "not estimable" ({{ replay-G/transfer/minimum_budget :: count_equal:minimum_sufficient_budget=not estimable }} of {{ replay-G/transfer/minimum_budget :: count }} rows).
- All {{ replay-G/transfer/minimum_budget/0/positive_full_decisions :: int }} setups favour skills in the full data, and all but {{ replay-G/transfer/minimum_budget/8/negative_full_decisions :: int }} do at a 10-point threshold, so one side of the error rates rests on fewer than 3 setups.

### H, SWE-Skills-Bench

How often does a small eval point the wrong way? We drew small evals from this project's data, 1,000 for each size and each of its {{ replay-H/pairs :: int }} pairs of a skill and an agent setup.

Each drawn set of batches is compared with the remaining ones, which pushes near-zero effects towards opposite signs. A wrong-sign share near 50% is therefore not pure noise.

| Rule | Batches drawn | Evals with a verdict | Wrong sign, all verdicts together | Wrong sign, average of the pairs | Pairs with a verdict |
|---|---|---|---|---|---|
| Any positive difference | 3 | {{ counted/any_difference|3/verdict_rate :: pct1 }} | {{ counted/any_difference|3/wrong_sign_share :: pct1 }} | {{ replay-H/rules/any_difference|3/wrong_sign_share :: pct1 }} | {{ replay-H/rules/any_difference|3/pairs_with_a_verdict :: int }} |
| Any positive difference | 5 | {{ counted/any_difference|5/verdict_rate :: pct1 }} | {{ counted/any_difference|5/wrong_sign_share :: pct1 }} | {{ replay-H/rules/any_difference|5/wrong_sign_share :: pct1 }} | {{ replay-H/rules/any_difference|5/pairs_with_a_verdict :: int }} |
| NVIDIA thresholds (adapted) | 3 | {{ counted/nvidia|3/verdict_rate :: pct1 }} | {{ counted/nvidia|3/wrong_sign_share :: pct1 }} | {{ replay-H/rules/nvidia|3/wrong_sign_share :: pct1 }} | {{ replay-H/rules/nvidia|3/pairs_with_a_verdict :: int }} |
| NVIDIA thresholds (adapted) | 5 | {{ counted/nvidia|5/verdict_rate :: pct1 }} | {{ counted/nvidia|5/wrong_sign_share :: pct1 }} | {{ replay-H/rules/nvidia|5/wrong_sign_share :: pct1 }} | {{ replay-H/rules/nvidia|5/pairs_with_a_verdict :: int }} |
| Paired t test | 3 | {{ counted/paired_t|3/verdict_rate :: pct1 }} | {{ counted/paired_t|3/wrong_sign_share :: pct1 }} | {{ replay-H/rules/paired_t|3/wrong_sign_share :: pct1 }} | {{ replay-H/rules/paired_t|3/pairs_with_a_verdict :: int }} |
| Paired t test | 5 | {{ counted/paired_t|5/verdict_rate :: pct1 }} | {{ counted/paired_t|5/wrong_sign_share :: pct1 }} | {{ replay-H/rules/paired_t|5/wrong_sign_share :: pct1 }} | {{ replay-H/rules/paired_t|5/pairs_with_a_verdict :: int }} |
| dotnet sign test | 5 | {{ counted/dotnet|5/verdict_rate :: pct1 }} | {{ counted/dotnet|5/wrong_sign_share :: pct1 }} | {{ replay-H/rules/dotnet|5/wrong_sign_share :: pct1 }} | {{ replay-H/rules/dotnet|5/pairs_with_a_verdict :: int }} |

- The two wrong-sign columns count differently. "All verdicts together" counts every verdict once, so the pairs with many verdicts weigh most. "Average of the pairs" gives every pair with a verdict the same weight, even a pair with only one verdict.
- With 5 batches, the two strictest rules, paired t and the dotnet sign test, have the lowest shares in the first of these columns and the highest in the second. They rarely give a verdict, and only 41 and 15 of the 392 pairs got any. So this data doesn't settle which rule points the wrong way least often.
- Draws whose remaining batches point neither way are left out of all the shares.
- The remaining batches point neither way in {{ replay-H/rules/any_difference|3/unresolved_share :: pct1 }} of draws with 3 batches and {{ replay-H/rules/any_difference|5/unresolved_share :: pct1 }} with 5.
- The dotnet sign test cannot speak with 3 batches, and skill-eval-harness cannot with either number.

### I, skill-placebo

Does a skill do more than a placebo, a file that should have no effect? The rerun of this project is a {{ replay-I/result :: paren }}.

<!-- figure placebo -->

<!-- figure costs -->

In the first figure, the {{ replay-I/placebo_pairs/comparisons :: int }} comparisons pair the project's {{ replay-I/placebo_pairs/placebo_arms :: int }} placebo arms. The exact intervals of the second one are in `expected/replay-I.json`.

- The project has only 15 tasks, so its 95% intervals of the cost ratio may be too narrow. In a simulation with 12 tasks they held the true value about 90% of the time ([METHOD, section 8](METHOD.md#8-coverage-study)). 15 tasks weren't simulated.
- The comparisons share the same placebo arms, so they aren't separate tests, and the share of them with a verdict is not an error rate.

## My own skills

What does the same rule say about real skills? I put three evals of my own skills through SkillCheck's rule. They are separate from the SkillsBench results above, and no number there uses them.

| Tested | Tasks x tries | Passed without it | Passed with it | Gain | Verdict |
|---|---|---|---|---|---|
| Four skills for reviews, handoffs, retrospectives and closing a session | 12 x 1 | 3 of 12 | 9 of 12 | 50 points | helps |
| A search skill, against plain text search | 24 x 1 | 15 of 24 | 19 of 24 | 17 points | helps, narrowly |
| A detailed brief for checking code comments, against a short one | 12 x 3 | 31 of 36 | 30 of 35 | about 0 | no verdict |

- In the first eval, a task passed only when every check passed. In 8 of the 12 tasks, a check asked for something that only the skill states, such as a file name or a fixed section. The agent passed 7 of those with the skill and none without it. On the other 4 it passed 2 with the skill and 3 without.
- So that gain shows the agent following the skill's own rules. Whether its work got better is still open.
- The third eval is the [worked example](#worked-example-two-briefs-12-tasks) above. Its own rules excluded one run, and SkillCheck's verdict is the same whether that run counts as a pass or a fail.
- These evals were picked after their results were known. Of the eight rules tried, three gave no verdict on the first eval, and three gave none on the second.
- Claude labelled the 8 tasks, with no second reader, and in that eval the agent that did each task also graded it.
- A fourth eval isn't in the table, because its data is private. All of its 600 runs on 12 tasks passed, with and without the skill, so it had nothing left to gain.

`uv run python map/own_runs.py` repeats the table from `map/own-evals.json` and the runs of the worked example.

## Limits

- The skill results come from one benchmark, with few trials for each task and setup and at most 3 repeats. The [second set of runs](#a-second-set-of-runs) has no skills in it, and its planted gains borrow their spread from the first.
- Each setup has only {{ replay-core/setups :: min:tasks }} to {{ replay-core/setups :: max:tasks }} tasks. An eval of 40 tasks uses {{ second/share_low :: per100 }}% to {{ second/share_high :: per100 }}% of them, so the rates at larger sizes may look better than they would on new tasks.
- Every task in the benchmark has its own skills, so the results describe curated skills across tasks and never one named skill.
- The cases where skills do nothing or add 20 points are constructed from real trials. Trials with and without skills are paired at random.
- One part of the study mixes trials with and without skills to act as a placebo. That can make false verdicts more common than in a true placebo: SkillCheck at 9 x 1 says "helps" in {{ replay-core/summary/main/A|9x1/rules/skillcheck/helps :: pct1 }} of those evals, and in {{ replay-core/summary/main/AA|9x1/rules/skillcheck/helps :: pct1 }} when the no-skills trials are compared with themselves.
- A task that always fails can only gain, and one that always passes can only lose, so planted effects depend on how hard the task is.
- The leaderboard favours runs that finished and were scored ([arXiv 2602.12670](https://arxiv.org/abs/2602.12670), appendices D and N). These trials may share that selection, and evals with many timeouts could behave worse.
- An audit ([arXiv 2611.33943](https://arxiv.org/abs/2611.33943)) found three tasks whose grading depends on something that only the skill states. Two were confirmed by running the grader and one by reading the source. They carry about 17% of the summed lift in its data. The main result keeps them.
- Two Claude readers later found such a rule in 22 of the 87 tasks that have public files. Skills added 37 points on those and 11 on the other 65, so [part of the average gain](../map/README.md#when-do-skills-help-most) may come from being told what the grader checks.
- The same audit found that one agent tool, OpenHands, listed 48 built-in skills in 155 of 184 runs with skills that it checked. Seven of the 17 setups here use OpenHands, so their runs may include skills other than the ones under test. It also found four tasks whose skill folders hold only placeholders. We kept all of them.

## What was already known

- The [SkillsBench paper](https://arxiv.org/abs/2602.12670) already reports that skills raise the average pass rate, and that some tasks score lower with them.
- Zhang and Long ([arXiv 2611.33943](https://arxiv.org/abs/2611.33943)) audited the benchmark and analysed its trials again. They also find a real average gain and no task with a significant loss.
- SkillCheck publishes a simulated table of its own false verdicts.
- [dotnet/skills issue 952](https://github.com/dotnet/skills/issues/952) reran a real gate and saw verdicts flip.
- Miller ([arXiv 2411.00640](https://arxiv.org/abs/2411.00640)) already splits the uncertainty of an eval between questions and repeats. The planning figures here apply that idea to skills.
- Wrong-sign and exaggeration rates follow Gelman and Carlin (2014, doi 10.1177/1745691614551642).
- Placebo arms and power planners exist in other projects.
- Bjarnason et al. ([arXiv 2602.07150](https://arxiv.org/abs/2602.07150)) measured how much coding agents vary over ten runs of the same tasks.
- Jalaian and Dasari ([arXiv 2612.36359](https://arxiv.org/abs/2612.36359)) replay eleven decision rules on repeated runs of an automated research loop, and find that the noise of the score has to be measured first.
- Bielakova ([arXiv 2612.17256](https://arxiv.org/abs/2612.17256)) studies the choice between more tasks and more generations per task, with costs, for LLM comparisons.
- Xiao ([arXiv 2612.33988](https://arxiv.org/abs/2612.33988)) finds that under random task draws even small differences between tasks outweigh the gain from extra rollouts.
- Hardy et al. ([arXiv 2610.00651](https://arxiv.org/abs/2610.00651)) show that more tasks can't fix every kind of uncertainty in agent rankings.

## Reproduce it

```
uv sync
uv run python tools/run_tests.py
uv run python tools/test_replay.py
uv run python tools/test_study_scripts.py
uv run python -m scripts.replay_gates
uv run python -m scripts.s2_verify
uv run python -m scripts.replay_run --out out/mine/replay-core
uv run python -m scripts.replay_check out/mine/replay-core
uv run python -m scripts.build_readme{{ @public_flag }} --check
uv run python tools/test_second_dataset.py
uv run python -m scripts.second_dataset --out out/mine/second-dataset.json --parts out/mine/parts
uv run python -m scripts.more_sizes
uv run python -m scripts.ab_checks
```

- `scripts.more_sizes` writes over `expected/more-sizes.json`, so run `git diff` afterwards to see whether anything changed.
- Use a git clone. A zip download fails, because the runner reads the commit history.
- Over two runs, the core step took 18 to 25 minutes on GitHub's Ubuntu machine and 37 to 44 on its Windows machine.
- The second study took about 70 minutes on one Windows laptop, mostly with one worker. Its code is tested on Ubuntu too, but the full study ran on Windows only.

<!-- figure order -->

- The rules were published before the results existed: [PREREG at commit 2de056c](https://github.com/AdiMendelowitz/skill-eval-replay/blob/2de056c3afeab99d18238e6bcc15ca363b5d7cb0/PREREG.md). The copy here is `docs/PREREG.md`.
- The [A/B-test checks](AB-CHECKS.md) and the page on [where skills help](../map/README.md) were chosen after the results.
- Later readings and changes are in [DEVIATIONS](DEVIATIONS.md).
- The header of the results files names a commit of a private repository. `scripts.replay_check` compares everything else for the main study. For the second one, compare all but the header.
- PREREG's `6612e34` refers to the function `passrate_diff` in `tools/skill_eval_stats.py`.
- Parts F to I run pinned third-party code in its own environment (PREREG section 10).
- [METHOD](METHOD.md) states the formulas of `tools/skill_eval_stats.py`.
{{ @earlier }}
