# Where skills help

Which tasks did skills help with, and can you tell in advance? This page looks at the same 17 agent setups and 89 tasks as the [main study](../README.md). A setup is an agent tool plus a model. All the questions here were chosen after the results were seen.

## The interactive map

The map shows every task and every agent setup, so you can search for a task and see what each agent gained. This command builds it as one web page:

```
uv run map/skills_map.py
```

It writes `map/out/skills_map.html`, which opens in any browser.

## What predicts a gain?

**The best guide to whether a skill will help with a task is whether it helped other agents with the same task.**

<picture>
  <source media="(max-width: 768px)" srcset="../docs/pictures/predict-phone-dark.svg">
  <img alt="What predicts a skill's gain. The same task with other agents removes 60% of the guessing error, the pass rate without skills 7%, and the difficulty label and the kind of work nothing." width="740" src="../docs/pictures/predict-dark.svg">
</picture>

- Half of the agent setups predicted the gain of the other half, task by task. "Error" is the squared distance from the measured gain, compared with guessing the average gain for every task. The graph covers the 87 tasks that have labels.
- A single agent is a rougher guide. If a task gained 60 points or more with one agent, the others gained 33 to 48 points on it on average, against 9 to 13 on the rest of the tasks.
- The kind of work tells you little. Tasks in natural science gained the most, but gaps this large turned up in 37% of cases when the tasks were put into groups at random.

## When do skills help most?

**Where the skill held a rule that the task left out, skills added 37 points. On the other tasks they still added 11.**

<picture>
  <source media="(max-width: 768px)" srcset="../docs/pictures/hidden-phone-dark.svg">
  <img alt="Where the skill holds a rule the task leaves out, skills added 37 points on average and 8 of the 12 hardest tasks reached 50%. Without such a rule they added 11 points and 3 of 18 did." width="740" src="../docs/pictures/hidden-dark.svg">
</picture>

| | Tasks | Average gain (95% interval) | Hardest tasks that reached 50% |
|---|---|---|---|
| Only the skill states a rule | 22 | 37 points (25 to 49) | 8 of 12 |
| No such rule | 65 | 11 points (7 to 16) | 3 of 18 |

- In the 22 tasks, the grader checks something specific that only the skill states, such as an exact threshold or format.
- The hardest tasks are the 31 that agents passed less than 10% of the time without skills. With skills, 11 of them reached 50% or more and 14 stayed under 10%. One of the 31 has no public files, so the table covers 30.
- Without the 22 tasks, other agents' results remove 40% of the guessing error on a task, and a weaker agent with skills beats a stronger one without them in 25 of 45 pairs. With all the tasks, these are 59% and 35 of 45.

**A skill that already does most of the work helps about as much.** The groups below overlap, because 17 tasks have both a missing rule and a ready-made answer.

| | Tasks | Average gain (95% interval) | Hardest tasks that reached 50% |
|---|---|---|---|
| The skill holds a ready-made answer | 30 | 34 points (24 to 44) | 10 of 13 |
| No ready-made answer | 57 | 9 points (5 to 13) | 1 of 17 |
| Neither a missing rule nor a ready-made answer | 45 | 9 points (5 to 14) | 1 of 15 |
| The grader wants something stated nowhere | 7 | 4 points (-2 to 11) | 0 of 4 |

- A ready-made answer is code or text in the skill that would pass after light changes.
- In the last group, not even the skill states what the grader checks. Seven tasks are too few to say much.
- The third row counts a task out if either reader saw a rule or an answer in it. The other rows need both readers to agree.
- Longer skills gained slightly less, but the link is weak (rank correlation -0.25), so don't judge a skill by its length.

The study's main comparison, nine tasks against three, was repeated without the 22 tasks. It still favours nine tasks, unless effects vary less between tasks than they did here ([the numbers](../docs/RESULTS.md#does-the-answer-hold)).

Two separate Claude readers judged the 87 tasks that have public files, by [a rule fixed in advance](READING-RULE.md) and without seeing the results. They agreed on 85 for the missing rule, 79 for the ready-made answer and 83 for the grader. Their answers and reasons are in [hidden-rules.json](hidden-rules.json). The idea came from [a lab's report](https://benchmarks-last-exam.com/blog/skillsbench-skill-gains/) and [an audit](https://arxiv.org/abs/2611.33943).

## Agents, prices and upgrades

**A cheaper agent with skills usually beats a more expensive one without them, and a stronger agent gains from the skill too.**

- **Best to worst.** On the same 80 tasks, the seven best results of ten setups all had skills and the four worst had none. The best was 60% with skills and the worst 8% without.
- **The gap between agents stays.** The best and the weakest setup were 30 points apart without skills and 30 points apart with them. On tasks with large gains, skills removed 57% of the failures of the five weaker setups and 62% for the five stronger ones. On the other tasks it was 14% and 13%.
- **Gains and losses both repeat.** After a gain of 67 points or more, another setup gained on the same task 64% of the time, against 38% on any task. After a loss of 33 points or more, another setup lost 20% of the time, against 11% on any task. So most losses don't come back.

The next three come from the separate runs by [Vals AI](https://www.vals.ai/benchmarks/skillsbench):

- **Price.** The cheaper agent (by cost per run) with skills passed more tasks than the more expensive one without them in 73% of 741 pairs. When neither had skills it was 34%, and when both had them 35%. When the other agent cost over 30 times as much, it did so in 25% of 40 pairs.
- **Upgrades.** In 9 of 13 upgrades, the newer model gained less from the same skills than the older one. Luck alone gives a split at least this uneven in 27% of cases, so this is weak evidence. An upgrade is the next version of the same line and size, run in the same program.
- **Value by company.** For every $10, a typical DeepSeek setup passed 27 tasks with skills, a Google one 4, an OpenAI one 3 and an Anthropic one 2. Their typical pass rates were 53% to 60%, so most of the gap is cost.

## What does a passed task cost?

**With skills, the cost per passed task fell in 38 of 39 agent setups, typically by a third.**

> cost per passed task = cost per run ÷ pass rate

These are separate runs by [Vals AI](https://www.vals.ai/benchmarks/skillsbench), and the table gives the median change over the setups that report each number.

| Per run, unless stated | Change with skills | Lower in |
|---|---|---|
| Cost per passed task | -33% | 38 of 39 |
| Cost | -6% | 30 of 39 |
| Output tokens | -10% | 25 of 27 |
| Input tokens | -6% | 22 of 27 |
| Time | -6% | 33 of 39 |
| Steps | -2% | 21 of 38 |

Most of the saving comes from passing more often. The cost of writing the skill isn't included.

## Reproduce it

```
uv run python map/where_skills_help.py
uv run python map/hidden_rules.py
uv run python map/without_hidden_rules.py
uv run python map/more_patterns.py
uv run python map/cost_breakdown.py
```

## Limits

- Everything here comes from one benchmark, so a new set of tasks could look different.
- SkillsBench's own labels for the kind of work and the difficulty cover 87 of the 89 tasks. Each kind has only 5 to 16 tasks, so a real difference could be hiding.
- Both readers of the tasks were the same Claude model, so they could share blind spots. Only new runs, with the rule written into the task, could show that the missing rule causes the larger gain.
- The audit found such a rule in three tasks. The two readers confirmed two of them. For the third, `protein-expression-analysis`, one answered no and the other was unsure, so it counts among the 65. An earlier reading of the 18 largest gains by one Claude reader found 11 such rules, and the two readers confirmed 10.
- Vals AI ran three trials for each model and condition, and its setups are not the 17 of this study.
