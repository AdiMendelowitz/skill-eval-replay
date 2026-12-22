# More results

<!-- figure title-results -->

The [README](../README.md) gives the main answer. This page shows where it comes from and how it was checked. Then come the tool on real data, a rule of our own, a search for harmful skills, and four published results that we ran again.

## Where the numbers come from

<!-- figure method -->

- The runs come from SkillsBench, a public benchmark of agent skills. It holds {{ s2-result-primary/rows :: int }} usable trials, and a trial is one run of one task.
- The main result draws on {{ data/trials_study_setups :: int }} of them, from {{ replay-core/summary/headline/main/central/setups :: int }} agent setups with {{ replay-core/setups :: min:tasks }} to {{ replay-core/setups :: max:tasks }} tasks each. A setup is an agent tool plus a model.
- Many small evals were drawn from these trials, and each one was judged by the rule of an existing tool, SkillCheck.
- Within one eval no run is used twice. Different evals share runs, because each task has only a few.
- The 17 setups and their task counts are listed in [METHOD, section 9](METHOD.md#9-the-17-setups).
- Simulation noise moves each of the four rates by at most 0.2 points either way. That says nothing about other benchmarks, and repeated draws from the same trials add no evidence about new tasks.

## Does the answer hold?

<!-- figure decide -->

- The rule was fixed before the results. It prefers the layout with fewer false verdicts when that saving is at least as large as the loss in correct verdicts.
- The saving is larger than the loss by {{ derived/saving_minus_loss :: pp1 }} points, with a 95% interval from {{ derived/gap_low :: pp1 }} to {{ derived/gap_high :: pp1 }} for simulation noise alone.
- {{ @require_robust }}The recommendation is the same when effects vary less or more between tasks, with only the task and setup pairs that have exactly 3 trials on each side, and with one setup per model.

Four checks were added after the rules were published:

- Without each of the {{ leave-one-out/setups/total :: int }} setups in turn, {{ leave-one-out/setups/same :: int }} of {{ leave-one-out/setups/total :: int }} runs give the same recommendation.
- Without each of the {{ leave-one-out/models/total :: int }} models in turn, {{ leave-one-out/models/same :: int }} of {{ leave-one-out/models/total :: int }} do.
- In {{ leave-one-out/setups/runs :: count_true:spread_dependent }} of the setup runs and {{ leave-one-out/models/runs :: count_true:spread_dependent }} of the model runs, the decision changes when effects vary less or more between tasks.
{{ @audit_check }}

## What changes from setup to setup?

<!-- figure setups -->

- The planted results hardly depend on the setup. A 20-point gain is noticed in {{ derived/noticed_low :: pct1 }} to {{ derived/noticed_high :: pct1 }} of three-task evals.
- Nine tasks give fewer false verdicts in {{ derived/fewer_false :: int }} of {{ derived/setups :: int }} setups. The saving is at least as large as the loss in {{ derived/covered :: int }} of {{ derived/setups :: int }}. Both counts were made after the results.
- On the recorded runs, nine tasks give up more: the rule says "helps" in {{ replay-core/summary/real_labels/3x3/rules/skillcheck/helps :: pct1 }} of evals at 3 x 3 and in {{ replay-core/summary/real_labels/9x1/rules/skillcheck/helps :: pct1 }} at 9 x 1.
- The recorded results also vary more, because the gains differ between setups. Nothing is planted there, so the true answer isn't known and these are only shares of verdicts.

## How often does a verdict change?

Two evals of the same nine tasks, each with its own runs, gave different SkillCheck verdicts in {{ replay-core/summary/real_labels/9x1/rules/skillcheck/flip_rate :: pct1 }} of cases. If any positive difference counts as "helps", they differed in {{ replay-core/summary/real_labels/9x1/rules/any_difference/flip_rate :: pct1 }}.

## What if the gain is smaller, or there is none?

SkillCheck's rule, with three repeats of each task:

| Runs | Notices a 10-point gain | Notices a 20-point gain |
|---|---|---|
| 18 | {{ replay-core/summary/main/D|central|0.10|3x3/rules/skillcheck/helps :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|3x3/rules/skillcheck/helps :: pct1 }} |
| 36 | {{ replay-core/summary/main/D|central|0.10|6x3/rules/skillcheck/helps :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|6x3/rules/skillcheck/helps :: pct1 }} |
| 60 | {{ replay-core/summary/main/D|central|0.10|10x3/rules/skillcheck/helps :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|10x3/rules/skillcheck/helps :: pct1 }} |
| 120 | {{ replay-core/summary/main/D|central|0.10|20x3/rules/skillcheck/helps :: pct1 }} | {{ replay-core/summary/main/D|central|0.20|20x3/rules/skillcheck/helps :: pct1 }} |

The false verdicts of the main result assume that a skill helps some tasks and hurts others, with an average of zero. When it changes nothing on any task, the two layouts are level: {{ replay-core/summary/main/A|3x3/rules/skillcheck/helps + replay-core/summary/main/A|3x3/rules/skillcheck/harms :: pct1 }} false verdicts at 3 x 3 and {{ replay-core/summary/main/A|9x1/rules/skillcheck/helps + replay-core/summary/main/A|9x1/rules/skillcheck/harms :: pct1 }} at 9 x 1. So the case for nine tasks rests on tasks reacting differently, which [they do in this benchmark](S2.md).

## How other tools judge the same evals

Each tool has its own rule for turning runs into a verdict. The figure in the [README](../README.md#the-rule-matters-more-than-the-layout) shows their false and correct verdicts.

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

- These are selected rules, adapted to pass or fail trials as PREREG section 4 lists. They are not judgements of whole tools.
- NVIDIA's thresholds were built for that tool's own graded score. At 18 runs they reduce to the sign of the difference.
- The dotnet row leaves out that tool's 20% practical floor and its judge votes.

## Worked example: two briefs, 12 tasks

Two sets of instructions (briefs) were given to the same small model, Haiku. Which one passes more often, and which one costs less for each success?

Each brief ran 3 times on each of 12 tasks. That eval's own rules excluded one run, so `data/example-claims-check/runs.json` holds {{ data/example_runs :: int }} runs.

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

The nearest size that the `plan` command covers is 10 tasks x 3 repeats (60 runs). There, SkillCheck's rule gives {{ replay-core/summary/main/B|central|0.00|10x3/rules/skillcheck/helps + replay-core/summary/main/B|central|0.00|10x3/rules/skillcheck/harms :: pct1 }} false verdicts. At a 20-point lift it gives {{ replay-core/summary/main/D|central|0.20|10x3/rules/skillcheck/helps :: pct1 }} correct ones and no verdict in {{ replay-core/summary/main/D|central|0.20|10x3/rules/skillcheck/nothing :: pct1 }}.

## Our own three-answer rule

{{ @j_verdict }}

<!-- figure split -->

- Most rules can only say "helps", "harms" or nothing. The candidates here are existing tests that can also say "no gain of 10 points or more", so silence and a real "no" are told apart.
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

- Each task has its own permutation test for a lower pass rate with skills, stratified by setup, with Benjamini-Hochberg at 10%.
- More tasks score lower with skills than one shared effect would produce, so the benefit varies by task ([the reanalysis](S2.md)).
- A task with no true effect can still score lower by chance. An independent reanalysis ([arXiv 2611.33943](https://arxiv.org/abs/2611.33943)) also found no significant loss on any task.
- Some losses may still be real. In that paper, agent and task pairs picked for an apparent loss averaged about 7 points lower with skills on held-out trials.

## Recreated projects

To check that this code measures what others measure, one published result from each of four projects was recreated, and all four match. The readings for these parts, F to I, were written down after the core results had been seen.

### F, evalstats

The recreated rate of false verdicts (type I error) is a {{ replay-F/result :: text }}. The figure shows its default comparison on this study's evals.

<!-- figure evalstats -->

On placebo evals, where both sides are a mix of the same trials, the false verdicts are {{ replay-F/transfer/cells/A|18x1/helps + replay-F/transfer/cells/A|18x1/harms :: pct1 }} at 18 x 1, {{ replay-F/transfer/cells/A|20x1/helps + replay-F/transfer/cells/A|20x1/harms :: pct1 }} at 20 x 1 and {{ replay-F/transfer/cells/A|20x3/helps + replay-F/transfer/cells/A|20x3/harms :: pct1 }} at 20 x 3.

### G, July replay

This project asks how many runs an eval needs. The rerun is a {{ replay-G/result :: paren }}.

- On this benchmark every minimum budget is "not estimable" ({{ replay-G/transfer/minimum_budget :: count_equal:minimum_sufficient_budget=not estimable }} of {{ replay-G/transfer/minimum_budget :: count }} rows).
- All {{ replay-G/transfer/minimum_budget/0/positive_full_decisions :: int }} setups favour skills in the full data, and all but {{ replay-G/transfer/minimum_budget/8/negative_full_decisions :: int }} do at a 10-point threshold, so one side of the error rates rests on fewer than 3 setups.

### H, SWE-Skills-Bench

This part asks how often a small eval points the wrong way. The rerun is a {{ replay-H/result :: paren }}.

Each drawn set of batches is compared with the remaining ones, which pushes near-zero effects towards opposite signs. A wrong-sign share near 50% is therefore not pure noise.

| Rule | Batches drawn | Evals with a verdict | Verdicts with the wrong sign |
|---|---|---|---|
| Any positive difference | 3 | {{ replay-H/rules/any_difference|3/verdict_rate :: pct1 }} | {{ replay-H/rules/any_difference|3/wrong_sign_share :: pct1 }} |
| Any positive difference | 5 | {{ replay-H/rules/any_difference|5/verdict_rate :: pct1 }} | {{ replay-H/rules/any_difference|5/wrong_sign_share :: pct1 }} |
| NVIDIA thresholds (adapted) | 3 | {{ replay-H/rules/nvidia|3/verdict_rate :: pct1 }} | {{ replay-H/rules/nvidia|3/wrong_sign_share :: pct1 }} |
| NVIDIA thresholds (adapted) | 5 | {{ replay-H/rules/nvidia|5/verdict_rate :: pct1 }} | {{ replay-H/rules/nvidia|5/wrong_sign_share :: pct1 }} |
| Paired t test | 3 | {{ replay-H/rules/paired_t|3/verdict_rate :: pct1 }} | {{ replay-H/rules/paired_t|3/wrong_sign_share :: pct1 }} |
| Paired t test | 5 | {{ replay-H/rules/paired_t|5/verdict_rate :: pct1 }} | {{ replay-H/rules/paired_t|5/wrong_sign_share :: pct1 }} |
| dotnet sign test | 5 | {{ replay-H/rules/dotnet|5/verdict_rate :: pct1 }} | {{ replay-H/rules/dotnet|5/wrong_sign_share :: pct1 }} |

- Draws left unresolved: {{ replay-H/rules/any_difference|3/unresolved_share :: pct1 }} with 3 batches and {{ replay-H/rules/any_difference|5/unresolved_share :: pct1 }} with 5.
- The dotnet sign test cannot speak with 3 batches, and skill-eval-harness cannot with either number.

### I, skill-placebo

This project compares skills with placebos, files that should have no effect. The rerun is a {{ replay-I/result :: paren }}.

<!-- figure placebo -->

The {{ replay-I/placebo_pairs/comparisons :: int }} comparisons pair its {{ replay-I/placebo_pairs/placebo_arms :: int }} placebo arms.

<!-- figure costs -->

The exact intervals are in `expected/replay-I.json`.

## Limits

- It is one benchmark, with few trials for each task and setup and at most 3 repeats.
- Every task in the benchmark has its own skills, so the results describe curated skills across tasks and never one named skill.
- The cases where skills do nothing or add 20 points are constructed from real trials. Trials with and without skills are paired at random.
- One part of the study mixes trials with and without skills to act as a placebo. That can make false verdicts more common than in a true placebo: SkillCheck at 9 x 1 says "helps" in {{ replay-core/summary/main/A|9x1/rules/skillcheck/helps :: pct1 }} of those evals, and in {{ replay-core/summary/main/AA|9x1/rules/skillcheck/helps :: pct1 }} when the no-skills trials are compared with themselves.
- A task that always fails can only gain, and one that always passes can only lose, so planted effects depend on how hard the task is.
- The leaderboard favours runs that finished and were scored ([arXiv 2602.12670](https://arxiv.org/abs/2602.12670), appendices D and N), and these trials may share that selection. Evals with many timeouts could behave worse.
- An audit ([arXiv 2611.33943](https://arxiv.org/abs/2611.33943)) found three tasks whose grading depends on something that only the skill states, two confirmed by running the grader and one by reading the source. They carry about 17% of the summed lift in its data. The main result keeps them.
- The same audit found that one agent tool, OpenHands, listed 48 built-in skills in 155 of 184 runs with skills that it checked. Seven of the 17 setups here use OpenHands, so their runs may include skills other than the ones under test.

## What was already known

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
```

- This needs a git clone, because the runner reads the commit history. A zip download fails.
- Over two runs, the core step took 18 to 25 minutes on GitHub's Ubuntu machine and 37 to 44 on its Windows machine.

<!-- figure order -->

- The rules were published before the results existed: [PREREG at commit 2de056c](https://github.com/AdiMendelowitz/skill-eval-replay/blob/2de056c3afeab99d18238e6bcc15ca363b5d7cb0/PREREG.md). The copy here is `docs/PREREG.md`.
- Later readings and changes are in [DEVIATIONS](DEVIATIONS.md).
- The header of the results files names a commit of a private repository. `scripts.replay_check` compares everything else.
- PREREG's `6612e34` refers to the function `passrate_diff` in `tools/skill_eval_stats.py`.
- Parts F to I run pinned third-party code in its own environment (PREREG section 10).
- `tools/skill_eval_stats.py` also computes the cost per success ratio and the paired pass-rate difference. [METHOD](METHOD.md) states the formulas.
{{ @earlier }}
