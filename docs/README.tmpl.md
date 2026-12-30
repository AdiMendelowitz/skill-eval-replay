How would you know if the skill you wrote made any difference in your AI agent's performance?

A skill is a set of instructions for an AI agent. You test it by giving the agent the same tasks with it and without it. The test of skills' efficacy is called skills evaluation (skills eval).

This study uses {{ data/trials_study_setups :: int }} real agent runs from [SkillsBench](https://www.skillsbench.ai/), a public benchmark. It measures how much skills helped, then draws many small evals from the same runs and counts how often the verdict was wrong. The verdicts come from the rule of a tool called [SkillCheck](https://github.com/sx4im/skillcheck).

## Skills helped on most tasks

> average gain = pass rate with skills − pass rate without skills = {{ ab-checks/average/with_skills :: num0 }}% − {{ ab-checks/average/without :: num0 }}% = {{ ab-checks/average/tasks/gain :: num0 }} points

<picture>
  <source media="(max-width: 768px)" srcset="docs/pictures/tasks-phone-dark.svg">
  <img alt="Pass rates of the 89 tasks without and with skills: 18 gained 30 points or more, 47 gained less, 13 did worse and 11 did not change." width="740" src="docs/pictures/tasks-dark.svg">
</picture>

**{{ ab-checks/luck/large :: int }} of the {{ ab-checks/luck/tasks :: int }} tasks supply {{ ab-checks/luck/large_share :: num0 }}% of the gain, and they lead with every agent and model tested.** So test your skill on tasks that resemble the work you want it for.

The average gain has a 95% interval of {{ ab-checks/average/tasks/low :: num0 }} to {{ ab-checks/average/tasks/high :: num0 }} points. [The A/B-test checks](docs/AB-CHECKS.md) show how sure each of these numbers is.

**Skills helped most where they held a rule that the task left out: 37 points on 22 tasks, against 11 points on the other 65.** This comparison was made after the results, so it can't prove that the rule causes the larger gain. Two tasks have no public files and are left out. [Where skills help](map/README.md) explains how the tasks were read, which ones gained and what predicts it.

- **Ready-made answers help about as much.** Skills that already did most of the work added 34 points on 30 tasks, and 17 of those are among the 22.
- **Skills with neither still helped.** On 45 tasks with no missing rule and no ready-made answer, they added 9 points.
- **A cheaper agent with skills usually beats a more expensive one without.** "Cheaper" means a lower cost per run. It passed more tasks in 73% of 741 pairs, against 34% when neither had skills, in separate runs by [Vals AI](https://www.vals.ai/benchmarks/skillsbench).
- **Test again after an upgrade.** In 9 of 13 upgrades in those runs, the newer model gained less from the same skills, though a count like that could still be luck.

## Most small evals miss a real gain

Would you notice a skill that works? With 18 runs, nine with the skill and nine without, only about 1 eval in 5 notices a skill that raises the success rate by 20 points, for example from 50% to 70%.

<!-- figure two -->

**"No verdict" from a small eval says little about the skill.** Three tasks run three times give no verdict in about {{ replay-core/summary/main/D|central|0.20|3x3/rules/skillcheck/nothing :: per100 }} of 100 evals when the skill adds 20 points, and in about {{ replay-core/summary/main/B|central|0.00|3x3/rules/skillcheck/nothing :: per100 }} of 100 when it adds nothing on average. So don't drop a skill because of it.

The recorded gains are about that size too: {{ ab-checks/average/tasks/gain :: num0 }} points averaged over the tasks. In small evals drawn from the recorded runs as they are, the rule says "helps" in about {{ replay-core/summary/real_labels/3x3/rules/skillcheck/helps :: per100 }} of 100 three-task evals and {{ replay-core/summary/real_labels/9x1/rules/skillcheck/helps :: per100 }} of 100 nine-task ones.

## More runs help more than a better layout

How many runs are enough? The graph shows how often a real gain is noticed.

<!-- figure budget -->

Going from 18 to 60 runs more than doubles the chance of noticing a real 20-point gain, yet more than half of the evals still miss it. Even 120 runs notice a 10-point gain less than 3 times in 10.

**Choose the number of runs before you start, and check the result once.** If you check after 18, 36, 60 and 120 runs and stop at the first verdict, {{ ab-checks/looking/3/false_every :: num0 }}% of evals end in a false one when skills add nothing on average. A single check at 120 runs gives {{ ab-checks/looking/3/false_once :: num0 }}%.

## The rule matters more than the layout

<!-- figure rules -->

If any improvement counts as proof, about {{ replay-core/summary/main/B|central|0.00|3x3/rules/any_difference/helps + replay-core/summary/main/B|central|0.00|3x3/rules/any_difference/harms :: per100 }} of 100 three-task evals give a verdict when skills do nothing on average. Four of these nine rules can never give a verdict on three tasks. Find out which rule your tool uses before you trust its answer.

Would the same eval give the same answer twice? SkillCheck's answer changes about 1 time in 5 when the same nine tasks are judged on other recorded runs.

The rules are adapted to pass or fail runs, so this doesn't judge the whole tools ([all answers and notes](docs/RESULTS.md#how-other-tools-judge-the-same-evals)).

## With only 18 runs, nine tasks win narrowly

<!-- figure layouts -->

**{{ @outcome }}** {{ @require_narrow }}The rule we fixed in advance prefers nine tasks by only {{ derived/saving_minus_loss :: pp1 }} points.

When skills do nothing on average, three tasks still give a verdict in about {{ replay-core/summary/main/B|central|0.00|3x3/rules/skillcheck/helps + replay-core/summary/main/B|central|0.00|3x3/rules/skillcheck/harms :: per100 }} evals of 100, and nine tasks in about {{ replay-core/summary/main/B|central|0.00|9x1/rules/skillcheck/helps + replay-core/summary/main/B|central|0.00|9x1/rules/skillcheck/harms :: per100 }}.

<!-- figure hero -->

Nine tasks save {{ leave-one-out/full/margins/false_3x3_minus_9x1 :: pp1 }} points of false verdicts and lose {{ leave-one-out/full/margins/correct_3x3_minus_9x1 :: pp1 }} points of real gains. The margin has a 95% interval from {{ derived/gap_low :: pp1 }} to {{ derived/gap_high :: pp1 }} points for simulation noise alone.

- The rule that decides was [published before the results](docs/RESULTS.md#reproduce-it).
- Nine tasks gave fewer false verdicts in all {{ derived/setups :: int }} agent setups. The saving covered the loss in only {{ derived/covered :: int }}.
- The saving appears when a skill helps some tasks and hurts others. If it changes nothing on any task, both layouts give a false verdict in about 4 evals of 100.
- The recommendation stayed the same when any one setup or model was left out, but [two side checks disagreed](docs/RESULTS.md#does-the-answer-hold).{{ @audit_note }} Without the 22 tasks where only the skill states a rule, it depends on how much effects vary.

## Do these findings hold elsewhere?

We tested the four findings again on {{ second/total_runs :: int }} recorded runs of coding agents, collected by [other researchers](https://arxiv.org/abs/2602.07150). The tests and the sentences below were fixed before we opened the results.

{{ second-dataset/sentences/above :: text }}

- {{ second-dataset/sentences/findings/1 :: text }}
- {{ second-dataset/sentences/findings/2 :: text }}
- {{ second-dataset/sentences/findings/3 :: text }}
- {{ second-dataset/sentences/findings/4 :: text }} It is also the weakest of the four, and these runs don't settle which layout is better. Nine tasks win by only {{ second/net :: num1 }} points, with a 95% interval from {{ second/net_low :: num1 }} to {{ second/net_high :: num1 }} for simulation noise alone. Three of the four repeat checks choose neither layout. The main comparison also chooses neither if we exchange two source folders that are probably swapped ([all the numbers](docs/RESULTS.md#a-second-set-of-runs)).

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
- [Reproduce it](docs/RESULTS.md#reproduce-it), and [what changed along the way](docs/DEVIATIONS.md){{ @licence }}
