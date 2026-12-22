<!-- figure hero -->

You wrote a skill, a set of instructions for an AI agent. The agent did a few tasks with it and the same tasks without it, and the skill looks better. Is it?

A test like that is called a skill eval. This study drew many small ones from {{ data/trials_study_setups :: int }} real agent runs in SkillsBench, a public benchmark. It judged each one by the rule of an existing tool, SkillCheck, and counted how often the verdict was wrong.

**{{ @outcome }}**

{{ @require_narrow }}The 18 runs are nine with the skill and nine without.

When skills do nothing on average, about {{ replay-core/summary/main/B|central|0.00|3x3/rules/skillcheck/helps + replay-core/summary/main/B|central|0.00|3x3/rules/skillcheck/harms :: per100 }} evals in 100 still give a verdict with three tasks, and about {{ replay-core/summary/main/B|central|0.00|9x1/rules/skillcheck/helps + replay-core/summary/main/B|central|0.00|9x1/rules/skillcheck/harms :: per100 }} in 100 with nine.

## Most small evals miss a real gain

Suppose a skill raises the success rate by 20 points, for example from 50% to 70%. With 18 runs, only about 1 eval in 5 notices.

<!-- figure two -->

So "no verdict" from a small eval says little about the skill. On the benchmark's recorded runs, where skills gain about 20 points on average, the rule says "helps" in about {{ replay-core/summary/real_labels/3x3/rules/skillcheck/helps :: per100 }} of 100 three-task evals and {{ replay-core/summary/real_labels/9x1/rules/skillcheck/helps :: per100 }} of 100 nine-task ones.

## The rule matters more than the layout

<!-- figure rules -->

If any improvement counts as proof, about {{ replay-core/summary/main/B|central|0.00|3x3/rules/any_difference/helps + replay-core/summary/main/B|central|0.00|3x3/rules/any_difference/harms :: per100 }} three-task evals in 100 give a verdict even when skills do nothing on average. At the other end, four of these nine rules can never give a verdict on three tasks, whatever the runs show.

A verdict can also change by chance. Judge the same nine tasks again with other recorded runs, and SkillCheck's answer changes about 1 time in 5.

The rules are adapted to pass or fail runs, so this doesn't judge the whole tools ([all answers and notes](docs/RESULTS.md#how-other-tools-judge-the-same-evals)).

## More runs help more than a better layout

<!-- figure budget -->

Going from 18 to 60 runs more than doubles the chance of noticing a real 20-point gain. Even then, more than half of the evals miss it. A 10-point gain is harder still, and 120 runs notice it less than 3 times in 10.

## With only 18 runs, nine tasks win narrowly

<!-- figure layouts -->

Nine tasks give fewer false verdicts and three tasks find more real gains. Here it is {{ leave-one-out/full/margins/false_3x3_minus_9x1 :: pp1 }} points saved against {{ leave-one-out/full/margins/correct_3x3_minus_9x1 :: pp1 }} points lost, so the preference is narrow.

- The rule that decides was [published before the results](docs/RESULTS.md#reproduce-it).
- Nine tasks gave fewer false verdicts in all {{ derived/setups :: int }} agent setups, but the saving covered the loss in only {{ derived/covered :: int }}.
- The saving appears when a skill helps some tasks and hurts others. If it changes nothing on any task, both layouts give a false verdict in about 4 evals in 100.
- The recommendation stayed the same when any one setup or model was left out, though [two side checks disagreed](docs/RESULTS.md#does-the-answer-hold).{{ @audit_note }}

## Try it

Give the command your number of runs, with and without the skill counted together. It looks up the error rates in the published results and recommends a layout.

```
git clone https://github.com/AdiMendelowitz/skill-eval-replay
cd skill-eval-replay
uv sync
uv run python -m scripts.plan --runs 18 --lift 0.20
```

## What this does not show

- It is one benchmark, with at most 3 repeats of each task.
- It describes curated skills across tasks and never one named skill.
- The cases where skills do nothing or add 20 points are constructed from real runs.

The [full list of limits](docs/RESULTS.md#limits) has five more.

## Read more

- [More results](docs/RESULTS.md): the checks, a worked example, a search for harmful skills, and four published results run again
- [Method](docs/METHOD.md): every formula
- [Reanalysis](docs/S2.md): does the benefit of skills vary by task?
- [Earlier work](docs/RESULTS.md#what-was-already-known) that this study builds on
- [Reproduce it](docs/RESULTS.md#reproduce-it), and [what changed along the way](docs/DEVIATIONS.md){{ @licence }}
