<!-- figure hero -->

How would you know if the skill you wrote made any difference in your AI agent's performance?

A skill is a set of instructions for an AI agent. You test it by giving the agent the same tasks with it and without it. The test of skills' efficacy is called skills evaluation (skills eval).

This study drew many small evals from {{ data/trials_study_setups :: int }} real agent runs and counted how often the verdict was wrong. The runs come from SkillsBench, a public benchmark, and the verdicts from the rule of a tool called SkillCheck.

**{{ @outcome }}** {{ @require_narrow }}The rule we fixed in advance prefers nine tasks by only {{ derived/saving_minus_loss :: pp1 }} points. The 18 runs are nine with the skill and nine without.

When skills do nothing on average, three tasks still give a verdict in about {{ replay-core/summary/main/B|central|0.00|3x3/rules/skillcheck/helps + replay-core/summary/main/B|central|0.00|3x3/rules/skillcheck/harms :: per100 }} evals of 100, and nine tasks in about {{ replay-core/summary/main/B|central|0.00|9x1/rules/skillcheck/helps + replay-core/summary/main/B|central|0.00|9x1/rules/skillcheck/harms :: per100 }}.

## Most small evals miss a real gain

Would you notice a skill that works? With 18 runs, only about 1 eval in 5 notices a skill that raises the success rate by 20 points, for example from 50% to 70%.

<!-- figure two -->

"No verdict" from a small eval therefore says little about the skill. The gains recorded in the benchmark also average about 20 points. On those runs, the rule says "helps" in about {{ replay-core/summary/real_labels/3x3/rules/skillcheck/helps :: per100 }} of 100 three-task evals and {{ replay-core/summary/real_labels/9x1/rules/skillcheck/helps :: per100 }} of 100 nine-task ones.

## The rule matters more than the layout

<!-- figure rules -->

If any improvement counts as proof, about {{ replay-core/summary/main/B|central|0.00|3x3/rules/any_difference/helps + replay-core/summary/main/B|central|0.00|3x3/rules/any_difference/harms :: per100 }} of 100 three-task evals give a verdict when skills do nothing on average. Four of these nine rules can never give a verdict on three tasks. Find out which rule your tool uses before you trust its answer.

Would the same eval give the same answer twice? SkillCheck's answer changes about 1 time in 5 when the same nine tasks are judged on other recorded runs.

The rules are adapted to pass or fail runs, so this doesn't judge the whole tools ([all answers and notes](docs/RESULTS.md#how-other-tools-judge-the-same-evals)).

## More runs help more than a better layout

How many runs are enough? The graph shows how often a real gain is noticed.

<!-- figure budget -->

Going from 18 to 60 runs more than doubles the chance of noticing a real 20-point gain, yet more than half of the evals still miss it. Even 120 runs notice a 10-point gain less than 3 times in 10.

## With only 18 runs, nine tasks win narrowly

<!-- figure layouts -->

Nine tasks save {{ leave-one-out/full/margins/false_3x3_minus_9x1 :: pp1 }} points of false verdicts and lose {{ leave-one-out/full/margins/correct_3x3_minus_9x1 :: pp1 }} points of real gains. They win by only {{ derived/saving_minus_loss :: pp1 }} points, with a 95% interval from {{ derived/gap_low :: pp1 }} to {{ derived/gap_high :: pp1 }} for simulation noise alone.

- The rule that decides was [published before the results](docs/RESULTS.md#reproduce-it).
- Nine tasks gave fewer false verdicts in all {{ derived/setups :: int }} agent setups. The saving covered the loss in only {{ derived/covered :: int }}.
- The saving appears when a skill helps some tasks and hurts others. If it changes nothing on any task, both layouts give a false verdict in about 4 evals of 100.
- The recommendation stayed the same when any one setup or model was left out, but [two side checks disagreed](docs/RESULTS.md#does-the-answer-hold).{{ @audit_note }}

## Do these findings hold elsewhere?

We tested the four findings again on {{ second/total_runs :: int }} recorded runs of coding agents, collected by [other researchers](https://arxiv.org/abs/2602.07150). The tests and the sentences below were fixed before we opened the results.

{{ second-dataset/sentences/above :: text }}

- {{ second-dataset/sentences/findings/1 :: text }}
- {{ second-dataset/sentences/findings/2 :: text }}
- {{ second-dataset/sentences/findings/3 :: text }}
- {{ second-dataset/sentences/findings/4 :: text }} It is also the weakest of the four, and these runs don't settle which layout is better. Nine tasks win by only {{ second/net :: num1 }} points, with a 95% interval from {{ second/net_low :: num1 }} to {{ second/net_high :: num1 }} for simulation noise alone. Three of the four repeat checks choose neither layout. The main comparison also chooses neither if we exchange two source folders that are probably swapped ([all the numbers](docs/RESULTS.md#a-second-set-of-runs)).

## Try it

Give the command your number of runs, with and without the skill counted together. It looks up the error rates in the published results, for sizes from 6 to 120 runs that the study simulated. It recommends a layout only for the study's main comparison, 18 runs with a 20-point gain.

```
git clone https://github.com/AdiMendelowitz/skill-eval-replay
cd skill-eval-replay
uv sync
uv run python -m scripts.plan --runs 18 --lift 0.20
```

## What this does not show

- The skill results come from one benchmark, with at most 3 repeats of each task.
- It describes curated skills across tasks and never one named skill.
- The cases where skills do nothing or add 20 points are constructed from real runs.

The [full list of limits](docs/RESULTS.md#limits) has six more.

## Read more

- [More results](docs/RESULTS.md): every check, the second set of runs, a worked example and a search for harmful skills
- [Method](docs/METHOD.md): every formula
- [Reanalysis](docs/S2.md): does the benefit of skills vary by task?
- [Earlier work](docs/RESULTS.md#what-was-already-known) that this study builds on
- [Reproduce it](docs/RESULTS.md#reproduce-it), and [what changed along the way](docs/DEVIATIONS.md){{ @licence }}
