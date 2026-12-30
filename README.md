How would you know if the skill you wrote made any difference in your AI agent's performance?

A skill is a set of instructions for an AI agent. You test it by giving the agent the same tasks with it and without it. The test of skills' efficacy is called skills evaluation (skills eval).

This study uses 8,541 real agent runs from [SkillsBench](https://www.skillsbench.ai/), a public benchmark. It measures how much skills helped, then draws many small evals from the same runs and counts how often the verdict was wrong. The verdicts come from the rule of a tool called [SkillCheck](https://github.com/sx4im/skillcheck).

## Skills helped on most tasks

> average gain = pass rate with skills − pass rate without skills = 46% − 28% = 18 points

<picture>
  <source media="(max-width: 768px)" srcset="docs/pictures/tasks-phone-dark.svg">
  <img alt="Pass rates of the 89 tasks without and with skills: 18 gained 30 points or more, 47 gained less, 13 did worse and 11 did not change." width="740" src="docs/pictures/tasks-dark.svg">
</picture>

**18 of the 89 tasks supply 68% of the gain, and they lead with every agent and model tested.** So test your skill on tasks that resemble the work you want it for.

The average gain has a 95% interval of 13 to 23 points. [The A/B-test checks](docs/AB-CHECKS.md) show how sure each of these numbers is.

**Skills helped most where they held a rule that the task left out: 37 points on 22 tasks, against 11 points on the other 65.** This comparison was made after the results, so it can't prove that the rule causes the larger gain. Two tasks have no public files and are left out. [Where skills help](map/README.md) explains how the tasks were read, which ones gained and what predicts it.

- **Ready-made answers help about as much.** Skills that already did most of the work added 34 points on 30 tasks, and 17 of those are among the 22.
- **Skills with neither still helped.** On 45 tasks with no missing rule and no ready-made answer, they added 9 points.
- **A cheaper agent with skills usually beats a more expensive one without.** "Cheaper" means a lower cost per run. It passed more tasks in 73% of 741 pairs, against 34% when neither had skills, in separate runs by [Vals AI](https://www.vals.ai/benchmarks/skillsbench).
- **Test again after an upgrade.** In 9 of 13 upgrades in those runs, the newer model gained less from the same skills, though a count like that could still be luck.

## Most small evals miss a real gain

Would you notice a skill that works? With 18 runs, nine with the skill and nine without, only about 1 eval in 5 notices a skill that raises the success rate by 20 points, for example from 50% to 70%.

<!-- figure two -->
<picture>
  <source media="(max-width: 768px)" srcset="docs/img/verdict-mix-phone-dark.svg">
  <img alt="What 18 runs report when a skill really adds 20 points, SkillCheck&#x27;s rule. At 3 x 3: 21.6% say it helps, 77.8% give no verdict, 0.6% say it harms. At 9 x 1: 18.3% say it helps, 81.5% give no verdict, 0.2% say it harms." width="740" src="docs/img/verdict-mix-dark.svg">
</picture>
<!-- /figure -->

**"No verdict" from a small eval says little about the skill.** Three tasks run three times give no verdict in about 78 of 100 evals when the skill adds 20 points, and in about 91 of 100 when it adds nothing on average. So don't drop a skill because of it.

The recorded gains are about that size too: 18 points averaged over the tasks. In small evals drawn from the recorded runs as they are, the rule says "helps" in about 21 of 100 three-task evals and 15 of 100 nine-task ones.

## More runs help more than a better layout

How many runs are enough? The graph shows how often a real gain is noticed.

<!-- figure budget -->
<picture>
  <source media="(max-width: 768px)" srcset="docs/img/budget-phone-dark.svg">
  <img alt="How often SkillCheck&#x27;s rule notices a real 20-point gain, by number of runs, with three repeats of each task. 18 runs, 3 x 3: 21.6% correct, 8.9% false. 36 runs, 6 x 3: 33.6% correct, 8.9% false. 60 runs, 10 x 3: 46.9% correct, 8.1% false. 120 runs, 20 x 3: 74.4% correct, 6.9% false." width="740" src="docs/img/budget-dark.svg">
</picture>
<!-- /figure -->

Going from 18 to 60 runs more than doubles the chance of noticing a real 20-point gain, yet more than half of the evals still miss it. Even 120 runs notice a 10-point gain less than 3 times in 10.

**Choose the number of runs before you start, and check the result once.** If you check after 18, 36, 60 and 120 runs and stop at the first verdict, 23% of evals end in a false one when skills add nothing on average. A single check at 120 runs gives 7%.

## The rule matters more than the layout

<!-- figure rules -->
<picture>
  <source media="(max-width: 768px)" srcset="docs/img/rules-phone-dark.svg">
  <img alt="False and correct verdicts of nine rules at 18 runs. SkillCheck: 3 x 3 8.9% false, 21.6% correct; 9 x 1 5.2% false, 18.3% correct. dotnet sign test: 3 x 3 cannot speak; 9 x 1 0.2% false, 4.7% correct. vally-cli McNemar: 3 x 3 0.5% false, 3.0% correct; 9 x 1 0.1% false, 1.2% correct. agent-skill-eval: 3 x 3 cannot speak; 9 x 1 cannot speak. skill-eval-harness: 3 x 3 cannot speak; 9 x 1 0.1% false, 1.2% correct. NVIDIA thresholds (adapted): 3 x 3 77.0% false, 74.5% correct; 9 x 1 75.2% false, 78.5% correct. Any positive difference: 3 x 3 77.0% false, 74.5% correct; 9 x 1 75.2% false, 78.5% correct. Paired t test: 3 x 3 0.5% false, 2.6% correct; 9 x 1 2.6% false, 12.8% correct. evalstats: 3 x 3 cannot speak; 9 x 1 cannot speak." width="740" src="docs/img/rules-dark.svg">
</picture>
<!-- /figure -->

If any improvement counts as proof, about 77 of 100 three-task evals give a verdict when skills do nothing on average. Four of these nine rules can never give a verdict on three tasks. Find out which rule your tool uses before you trust its answer.

Would the same eval give the same answer twice? SkillCheck's answer changes about 1 time in 5 when the same nine tasks are judged on other recorded runs.

The rules are adapted to pass or fail runs, so this doesn't judge the whole tools ([all answers and notes](docs/RESULTS.md#how-other-tools-judge-the-same-evals)).

## With only 18 runs, nine tasks win narrowly

<!-- figure layouts -->
<picture>
  <source media="(max-width: 768px)" srcset="docs/img/layouts-phone-dark.svg">
  <img alt="Two ways to spend 18 runs, nine with the skill and nine without. 3 x 3: three tasks, each run three times with and three times without. 9 x 1: nine tasks, each run once with and once without." width="740" src="docs/img/layouts-dark.svg">
</picture>
<!-- /figure -->

**With 18 runs, nine tasks run once gave more trustworthy verdicts than three tasks run three times. It gives fewer false verdicts, but it also finds fewer real gains.** The rule we fixed in advance prefers nine tasks by only 0.4 points.

When skills do nothing on average, three tasks still give a verdict in about 9 evals of 100, and nine tasks in about 5.

<!-- figure hero -->
<picture>
  <source media="(max-width: 768px)" srcset="docs/img/fans-phone-dark.svg">
  <img alt="How far can a small skill eval be trusted? SkillCheck&#x27;s rule at 18 runs. False verdicts: 8.9% at 3 x 3 and 5.2% at 9 x 1, 3.7 points fewer. Correct verdicts: 21.6% at 3 x 3 and 18.3% at 9 x 1, 3.3 points fewer." width="740" src="docs/img/fans-dark.svg">
</picture>
<!-- /figure -->

Nine tasks save 3.7 points of false verdicts and lose 3.3 points of real gains. The margin has a 95% interval from 0.1 to 0.7 points for simulation noise alone.

- The rule that decides was [published before the results](docs/RESULTS.md#reproduce-it).
- Nine tasks gave fewer false verdicts in all 17 agent setups. The saving covered the loss in only 12.
- The saving appears when a skill helps some tasks and hurts others. If it changes nothing on any task, both layouts give a false verdict in about 4 evals of 100.
- The recommendation stayed the same when any one setup or model was left out, but [two side checks disagreed](docs/RESULTS.md#does-the-answer-hold). Without the 22 tasks where only the skill states a rule, it depends on how much effects vary.

## Do these findings hold elsewhere?

We tested the four findings again on 60,000 recorded runs of coding agents, collected by [other researchers](https://arxiv.org/abs/2602.07150). The tests and the sentences below were fixed before we opened the results.

This second check doesn't test whether any skill works. We expected the first three findings to hold, so seeing them hold adds only a little confidence.

- This finding also holds on a second set of recorded runs, from coding agents that were given no skills: most evals of 18 runs miss a real gain.
- This finding also holds on a second set of recorded runs, from coding agents that were given no skills: the rule used to judge an eval matters more than how its runs are split between tasks and repeats.
- This finding also holds on a second set of recorded runs, from coding agents that were given no skills: adding runs helps more than splitting them better.
- This finding also holds on a second set of recorded runs, from coding agents that were given no skills: with 18 runs, nine tasks tried once are narrowly better than three tasks tried three times. This answer depends on how much a gain varies from task to task, which these runs can't tell us. The advantage is small. It is also the weakest of the four, and these runs don't settle which layout is better. Nine tasks win by only 0.2 points, with a 95% interval from -0.3 to 0.8 for simulation noise alone. Three of the four repeat checks choose neither layout. The main comparison also chooses neither if we exchange two source folders that are probably swapped ([all the numbers](docs/RESULTS.md#a-second-set-of-runs)).

## Try it

You need [uv](https://docs.astral.sh/uv/) to run it. Give the command your number of runs, with and without the skill counted together. It looks up the error rates in the published results, for sizes from 6 to 120 runs that the study simulated. It recommends a layout only for the study's main comparison, 18 runs with a 20-point gain.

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

The [full list of limits](docs/RESULTS.md#limits) has seven more.

## Read more

- [How skilful is your agent?](https://blog.adimendelowitz.dev/skills/how-skilful-is-your-agent.html), the blog post about this study, and [Where do skills help?](https://blog.adimendelowitz.dev/skills/where-do-skills-help.html), its companion page with interactive graphs
- [More results](docs/RESULTS.md): every check, the second set of runs, a worked example and a search for harmful skills
- [The A/B-test checks](docs/AB-CHECKS.md): does the average gain hold, and can a skill beat a stronger agent?
- [Where skills help](map/README.md): what predicts a gain, what skills cost, and an interactive map of every task and agent setup
- [Method](docs/METHOD.md): every formula of the statistics tool
- [Reanalysis](docs/S2.md): does the benefit of skills vary by task?
- [Earlier work](docs/RESULTS.md#what-was-already-known) that this study builds on
- [Reproduce it](docs/RESULTS.md#reproduce-it), and [what changed along the way](docs/DEVIATIONS.md)
- Licences: `LICENSE` for the code and `NOTICE.md` for what came from others
