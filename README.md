<!-- figure hero -->
<picture>
  <source media="(max-width: 768px)" srcset="docs/img/fans-phone-dark.svg">
  <img alt="How far can a small skill eval be trusted? SkillCheck&#x27;s rule at 18 runs. False verdicts: 8.9% at 3 x 3 and 5.2% at 9 x 1, 3.7 points fewer. Correct verdicts: 21.6% at 3 x 3 and 18.3% at 9 x 1, 3.3 points fewer." src="docs/img/fans-dark.svg">
</picture>
<!-- /figure -->

You wrote a skill, a set of instructions for an AI agent. The agent did a few tasks with it and the same tasks without it, and the skill looks better. Is it?

A test like that is called a skill eval. This study drew many small ones from 8,541 real agent runs in SkillsBench, a public benchmark. It judged each one by the rule of an existing tool, SkillCheck, and counted how often the verdict was wrong.

**With 18 runs, nine tasks run once gave more trustworthy verdicts than three tasks run three times. It gives fewer false verdicts, but it also finds fewer real gains.**

The 18 runs are nine with the skill and nine without.

When skills do nothing on average, about 9 evals in 100 still give a verdict with three tasks, and about 5 in 100 with nine.

## Most small evals miss a real gain

Suppose a skill raises the success rate by 20 points, for example from 50% to 70%. With 18 runs, only about 1 eval in 5 notices.

<!-- figure two -->
<picture>
  <source media="(max-width: 768px)" srcset="docs/img/verdict-mix-phone-dark.svg">
  <img alt="What 18 runs report when a skill really adds 20 points, SkillCheck&#x27;s rule. At 3 x 3: 21.6% say it helps, 77.8% give no verdict, 0.6% say it harms. At 9 x 1: 18.3% say it helps, 81.5% give no verdict, 0.2% say it harms." src="docs/img/verdict-mix-dark.svg">
</picture>
<!-- /figure -->

So "no verdict" from a small eval says little about the skill. On the benchmark's recorded runs, where skills gain about 20 points on average, the rule says "helps" in about 21 of 100 three-task evals and 15 of 100 nine-task ones.

## The rule matters more than the layout

<!-- figure rules -->
<picture>
  <source media="(max-width: 768px)" srcset="docs/img/rules-phone-dark.svg">
  <img alt="False and correct verdicts of nine rules at 18 runs. SkillCheck: 3 x 3 8.9% false, 21.6% correct; 9 x 1 5.2% false, 18.3% correct. dotnet sign test: 3 x 3 cannot speak; 9 x 1 0.2% false, 4.7% correct. vally-cli McNemar: 3 x 3 0.5% false, 3.0% correct; 9 x 1 0.1% false, 1.2% correct. agent-skill-eval: 3 x 3 cannot speak; 9 x 1 cannot speak. skill-eval-harness: 3 x 3 cannot speak; 9 x 1 0.1% false, 1.2% correct. NVIDIA thresholds (adapted): 3 x 3 77.0% false, 74.5% correct; 9 x 1 75.2% false, 78.5% correct. Any positive difference: 3 x 3 77.0% false, 74.5% correct; 9 x 1 75.2% false, 78.5% correct. Paired t test: 3 x 3 0.5% false, 2.6% correct; 9 x 1 2.6% false, 12.8% correct. evalstats: 3 x 3 cannot speak; 9 x 1 cannot speak." src="docs/img/rules-dark.svg">
</picture>
<!-- /figure -->

If any improvement counts as proof, about 77 three-task evals in 100 give a verdict even when skills do nothing on average. At the other end, four of these nine rules can never give a verdict on three tasks, whatever the runs show.

A verdict can also change by chance. Judge the same nine tasks again with other recorded runs, and SkillCheck's answer changes about 1 time in 5.

The rules are adapted to pass or fail runs, so this doesn't judge the whole tools ([all answers and notes](docs/RESULTS.md#how-other-tools-judge-the-same-evals)).

## More runs help more than a better layout

<!-- figure budget -->
<picture>
  <source media="(max-width: 768px)" srcset="docs/img/budget-phone-dark.svg">
  <img alt="How often SkillCheck&#x27;s rule notices a real 20-point gain, by number of runs, with three repeats of each task. 18 runs, 3 x 3: 21.6% correct, 8.9% false. 36 runs, 6 x 3: 33.6% correct, 8.9% false. 60 runs, 10 x 3: 46.9% correct, 8.1% false. 120 runs, 20 x 3: 74.4% correct, 6.9% false." src="docs/img/budget-dark.svg">
</picture>
<!-- /figure -->

Going from 18 to 60 runs more than doubles the chance of noticing a real 20-point gain. Even then, more than half of the evals miss it. A 10-point gain is harder still, and 120 runs notice it less than 3 times in 10.

## With only 18 runs, nine tasks win narrowly

<!-- figure layouts -->
<picture>
  <source media="(max-width: 768px)" srcset="docs/img/layouts-phone-dark.svg">
  <img alt="Two ways to spend 18 runs, nine with the skill and nine without. 3 x 3: three tasks, each run three times with and three times without. 9 x 1: nine tasks, each run once with and once without." src="docs/img/layouts-dark.svg">
</picture>
<!-- /figure -->

Nine tasks give fewer false verdicts and three tasks find more real gains. Here it is 3.7 points saved against 3.3 points lost, so the preference is narrow.

- The rule that decides was [published before the results](docs/RESULTS.md#reproduce-it).
- Nine tasks gave fewer false verdicts in all 17 agent setups, but the saving covered the loss in only 12.
- The saving appears when a skill helps some tasks and hurts others. If it changes nothing on any task, both layouts give a false verdict in about 4 evals in 100.
- The recommendation stayed the same when any one setup or model was left out, though [two side checks disagreed](docs/RESULTS.md#does-the-answer-hold).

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
- [Reproduce it](docs/RESULTS.md#reproduce-it), and [what changed along the way](docs/DEVIATIONS.md)
- Licences: `LICENSE` for the code and `NOTICE.md` for what came from others
