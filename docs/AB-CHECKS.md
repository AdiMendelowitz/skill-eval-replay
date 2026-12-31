# The A/B-test checks

Comparing an agent with and without a skill is an A/B test. This page puts the study's own results through the checks used on one, and shows what each check found.

All of them were chosen after the results were seen, so they can test a result but can't replace the rules that were [fixed in advance](PREREG.md).

The intervals come from drawing the tasks again at random, many times over.

## Does the average gain hold?

> average gain = pass rate with skills − pass rate without skills = 46% − 28% = 18 points

| Check | Why it matters | Result |
|---|---|---|
| Lost runs | If one version loses more runs, its pass rate can look better than it is | 106 lost without skills, 82 with them |
| Lost runs counted as fails | A lost run may have failed | 17.8 points, 95% interval 13.1 to 22.8 |
| Runs that ended in an agent error left out | An error may say little about the skill | 17.9 points, 13.2 to 22.8 |
| Tasks counted instead of runs | Runs of one task resemble each other | 17.7 points, 13.0 to 22.7 |
| Three tasks with [questioned grading](https://arxiv.org/abs/2611.33943) left out | They are among the biggest gains | 15.8 points, 11.3 to 20.5 |
| Each agent setup alone | An average can hide a setup that got worse | 8.0 to 24.5 points, positive in 17 of 17 |

The two rows on lost runs cover all tasks of these setups, also the tasks with too few runs for the average.

Counting every run as independent gives 18.3 points, plus or minus 2.0. That interval is less than half as wide as it should be.

In a [simulated A/B test](https://github.com/AdiMendelowitz/ab-test-forensics/blob/main/case_studies/02_metric_that_told_two_stories/README.md) the same mistake gave 16.8% false positives, against 4.5% when users were counted. In [another](https://github.com/AdiMendelowitz/ab-test-forensics/blob/main/case_studies/01_lost_logs_found_lift/README.md), records lost on one side raised them from 5.1% to 10.7%.

## Are the large gains luck?

18 of the 89 tasks gained 30 points or more, and they supply 68% of the total gain. Picking the largest gains also picks the luckiest ones, so the tasks were picked on half of the agent setups and measured on the other half.

| | Share of the gain |
|---|---|
| Where the tasks were picked | 78% |
| On the other setups | 68% |

Of the picked tasks, 77% still gained 30 points or more on the other setups. Three tasks chosen at random miss all 18 half of the time.

Luck isn't the only thing to rule out. On some tasks, only the skill states a rule that the grader checks, and those tasks gained the most. [Where skills help](../map/README.md#when-do-skills-help-most) gives the gain with and without them.

## Where does the gain come from?

Tasks were sorted by their pass rate without skills on half of the setups, and the gain was measured on the other half.

| Pass rate without skills | Gain | Tasks, on average |
|---|---|---|
| 0% to 10% | 26.1 points | 35 |
| 10% to 40% | 15.0 points | 27 |
| 40% to 75% | 12.1 points | 16 |
| 75% to 100% | 5.0 points | 10 |

A task that already passes has little room to gain. Some tasks also stay out of reach, because 14 of the 89 were passed less than 10% of the time both without and with skills.

## Can a skill beat a stronger agent?

This compares the 10 setups with 80 tasks or more. Setups that weren't being compared picked the large-gain tasks.

| Tasks | Weakest agent with skills | Strongest agent without |
|---|---|---|
| Large gains, about 20 | 51% | 21% |
| All the others | 25% | 44% |
| All 80 shared tasks | 29% | 38% |

The first two rows average many random choices of the setups that pick the tasks and the ones that are compared. The last row compares all of the setups at once.

The weakest agent with skills beats the strongest without them only on the tasks where skills help a lot. Between closer agents skills decide more often. Over all 80 tasks, giving the skills to the weaker agent of a pair put it ahead in 35 of 45 pairs. It happens less often [without the tasks where only the skill states a rule](../map/README.md#when-do-skills-help-most).

## What happens if you keep looking?

Suppose you check an eval after 18, 36, 60 and 120 runs and stop at the first verdict. The table uses SkillCheck's rule with three repeats of each task.

| Runs so far | False verdicts, one check | False verdicts, every check so far | 20-point gain noticed, one check | Noticed, every check so far |
|---|---|---|---|---|
| 18 | 8.8% | 8.8% | 21.5% | 21.5% |
| 36 | 9.0% | 14.8% | 33.5% | 39.8% |
| 60 | 8.1% | 18.9% | 47.2% | 56.5% |
| 120 | 6.9% | 22.6% | 74.6% | 80.7% |

Repeated checks notice more real gains, but they give about three times the false verdicts. Choose the number of runs in advance and check once.

## How far off is the size of a gain?

These are the average gains shown by evals that said "helps" when the real gain was 20 points.

| Runs | Gain shown |
|---|---|
| 18 | 49 points |
| 36 | 36 points |
| 60 | 30 points |
| 120 | 23 points |

A small eval needs a large difference to give a verdict, so the gains it reports are the exaggerated ones.

## More tasks or more repeats?

Here the same number of runs is split in two ways. The evals were drawn separately from those in the README and in the table on looking, so the same size can differ by a few tenths of a point.

| Runs | Split | False verdicts | 20-point gain noticed |
|---|---|---|---|
| 36 | 6 tasks, 3 times each | 8.9% | 33.5% |
| 36 | 18 tasks, once each | 4.9% | 29.8% |
| 60 | 10 tasks, 3 times each | 8.0% | 47.0% |
| 60 | 30 tasks, once each | 3.9% | 45.4% |

## Reproduce it

```
uv run python -m scripts.ab_checks
```

## Limits

- Averaged over agent setups, 13 tasks did worse with skills. The [harm test](RESULTS.md#harm-per-task) pools the runs of all setups and counts 14.
- The tables on looking, size and splitting come from simulation on recorded runs, 10,000 evals for each setup.
- The gain of each agent setup counts every task with three or more runs on both sides.
- Everything here comes from one benchmark, and a new one could look different.
