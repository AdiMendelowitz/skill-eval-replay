<h1>
<!-- figure title-results -->
<picture>
  <source media="(max-width: 768px)" srcset="img/title-results-phone-dark.svg">
  <img alt="More results" src="img/title-results-dark.svg">
</picture>
<!-- /figure -->
</h1>

The [README](../README.md) gives the main answer. This page shows where it comes from and how it was checked. Then come the tool on real data, a rule of our own, a search for harmful skills, and four published results that we ran again.

## Where the numbers come from

<!-- figure method -->
<picture>
  <source media="(max-width: 768px)" srcset="img/method-phone-dark.svg">
  <img alt="How a verdict is tested. 8,541 real trials from 17 setups. No average lift is planted. A 20-point lift is planted. Small evals are drawn. A verdict rule reads each one. After no lift, any verdict is false. After a 20-point lift, &quot;helps&quot; is correct." src="img/method-dark.svg">
</picture>
<!-- /figure -->

- The runs come from SkillsBench, a public benchmark of agent skills. It holds 19,792 usable trials, and a trial is one run of one task.
- The main result draws on 8,541 of them, from 17 agent setups with 52 to 89 tasks each. A setup is an agent tool plus a model.
- Many small evals were drawn from these trials, and each one was judged by the rule of an existing tool, SkillCheck.
- Within one eval no run is used twice. Different evals share runs, because each task has only a few.
- The 17 setups and their task counts are listed in [METHOD, section 9](METHOD.md#9-the-17-setups).
- Simulation noise moves each of the four rates by at most 0.2 points either way. That says nothing about other benchmarks, and repeated draws from the same trials add no evidence about new tasks.

## Does the answer hold?

<!-- figure decide -->
<picture>
  <source media="(max-width: 768px)" srcset="img/decide-phone-dark.svg">
  <img alt="How the recommendation was decided. 9 x 1 saves 3.7 points of false verdicts and loses 3.3 points of correct ones. Is the saving at least as large as the loss? Yes, so 9 x 1 is recommended. If not, neither would be." src="img/decide-dark.svg">
</picture>
<!-- /figure -->

- The rule was fixed before the results. It prefers the layout with fewer false verdicts when that saving is at least as large as the loss in correct verdicts.
- The saving is larger than the loss by 0.4 points, with a 95% interval from 0.1 to 0.7 for simulation noise alone.
- The recommendation is the same when effects vary less or more between tasks, with only the task and setup pairs that have exactly 3 trials on each side, and with one setup per model.

Four checks were added after the rules were published:

- Without each of the 17 setups in turn, 17 of 17 runs give the same recommendation.
- Without each of the 14 models in turn, 14 of 14 do.
- In 1 of the setup runs and 1 of the model runs, the decision changes when effects vary less or more between tasks.
- Without the three tasks that an audit questioned ([limits](#limits)), the main comparison recommends 9 x 1. False verdicts are 8.3% at 3 x 3 and 5.0% at 9 x 1, and correct ones 21.4% and 18.4%. The same holds when effects vary less or more between tasks.

## What changes from setup to setup?

<!-- figure setups -->
<picture>
  <source media="(max-width: 768px)" srcset="img/setups-phone-dark.svg">
  <img alt="Seventeen agent setups, SkillCheck&#x27;s rule. No average gain: false verdicts, 3 tasks x 3: claude-code anthropic-claude-haiku-4-5-20251001 6.3%, claude-code anthropic-claude-opus-4-5-20251101 9.2%, claude-code anthropic-claude-opus-4-6 7.4%, claude-code anthropic-claude-opus-4-7 11.7%, claude-code anthropic-claude-sonnet-4-5-20250929 7.7%, codex openai-gpt-5.2-codex 11.0%, codex openai-gpt-5.5 7.1%, gemini-cli google-gemini-3-flash-preview 10.0%, gemini-cli google-gemini-3-pro-preview 9.8%, gemini-cli google-gemini-3.1-pro 10.1%, openhands anthropic-claude-opus-4-7 10.6%, openhands gemini-3.5-flash 7.2%, openhands glm-glm-5.1 8.6%, openhands google-gemini-3.1-pro 9.3%, openhands minimax-MiniMax-M3 8.6%, openhands openai-gpt-5.5 9.1%, openhands xai-grok-4.3 7.8%. No average gain: false verdicts, 9 tasks x 1: claude-code anthropic-claude-haiku-4-5-20251001 3.9%, claude-code anthropic-claude-opus-4-5-20251101 5.5%, claude-code anthropic-claude-opus-4-6 4.7%, claude-code anthropic-claude-opus-4-7 5.6%, claude-code anthropic-claude-sonnet-4-5-20250929 4.2%, codex openai-gpt-5.2-codex 6.1%, codex openai-gpt-5.5 4.0%, gemini-cli google-gemini-3-flash-preview 5.8%, gemini-cli google-gemini-3-pro-preview 5.6%, gemini-cli google-gemini-3.1-pro 5.3%, openhands anthropic-claude-opus-4-7 6.1%, openhands gemini-3.5-flash 5.1%, openhands glm-glm-5.1 5.3%, openhands google-gemini-3.1-pro 5.3%, openhands minimax-MiniMax-M3 5.8%, openhands openai-gpt-5.5 5.2%, openhands xai-grok-4.3 4.6%. A planted 20-point gain: noticed, 3 tasks x 3: claude-code anthropic-claude-haiku-4-5-20251001 21.6%, claude-code anthropic-claude-opus-4-5-20251101 21.8%, claude-code anthropic-claude-opus-4-6 21.1%, claude-code anthropic-claude-opus-4-7 22.5%, claude-code anthropic-claude-sonnet-4-5-20250929 21.1%, codex openai-gpt-5.2-codex 22.1%, codex openai-gpt-5.5 21.0%, gemini-cli google-gemini-3-flash-preview 21.9%, gemini-cli google-gemini-3-pro-preview 22.1%, gemini-cli google-gemini-3.1-pro 22.0%, openhands anthropic-claude-opus-4-7 22.6%, openhands gemini-3.5-flash 21.3%, openhands glm-glm-5.1 21.0%, openhands google-gemini-3.1-pro 22.1%, openhands minimax-MiniMax-M3 20.3%, openhands openai-gpt-5.5 21.3%, openhands xai-grok-4.3 22.0%. A planted 20-point gain: noticed, 9 tasks x 1: claude-code anthropic-claude-haiku-4-5-20251001 18.2%, claude-code anthropic-claude-opus-4-5-20251101 18.4%, claude-code anthropic-claude-opus-4-6 18.2%, claude-code anthropic-claude-opus-4-7 18.5%, claude-code anthropic-claude-sonnet-4-5-20250929 18.8%, codex openai-gpt-5.2-codex 17.8%, codex openai-gpt-5.5 18.1%, gemini-cli google-gemini-3-flash-preview 18.1%, gemini-cli google-gemini-3-pro-preview 18.8%, gemini-cli google-gemini-3.1-pro 18.5%, openhands anthropic-claude-opus-4-7 17.9%, openhands gemini-3.5-flash 18.7%, openhands glm-glm-5.1 18.4%, openhands google-gemini-3.1-pro 18.5%, openhands minimax-MiniMax-M3 18.0%, openhands openai-gpt-5.5 18.5%, openhands xai-grok-4.3 18.0%. Recorded runs, nothing planted: &quot;helps&quot;, 3 tasks x 3: claude-code anthropic-claude-haiku-4-5-20251001 21.9%, claude-code anthropic-claude-opus-4-5-20251101 31.2%, claude-code anthropic-claude-opus-4-6 19.6%, claude-code anthropic-claude-opus-4-7 27.9%, claude-code anthropic-claude-sonnet-4-5-20250929 19.9%, codex openai-gpt-5.2-codex 20.3%, codex openai-gpt-5.5 14.4%, gemini-cli google-gemini-3-flash-preview 19.2%, gemini-cli google-gemini-3-pro-preview 20.4%, gemini-cli google-gemini-3.1-pro 28.9%, openhands anthropic-claude-opus-4-7 21.5%, openhands gemini-3.5-flash 9.0%, openhands glm-glm-5.1 14.2%, openhands google-gemini-3.1-pro 16.9%, openhands minimax-MiniMax-M3 30.5%, openhands openai-gpt-5.5 18.3%, openhands xai-grok-4.3 21.1%. Recorded runs, nothing planted: &quot;helps&quot;, 9 tasks x 1: claude-code anthropic-claude-haiku-4-5-20251001 16.9%, claude-code anthropic-claude-opus-4-5-20251101 27.8%, claude-code anthropic-claude-opus-4-6 17.1%, claude-code anthropic-claude-opus-4-7 23.5%, claude-code anthropic-claude-sonnet-4-5-20250929 15.5%, codex openai-gpt-5.2-codex 13.8%, codex openai-gpt-5.5 4.7%, gemini-cli google-gemini-3-flash-preview 12.6%, gemini-cli google-gemini-3-pro-preview 11.4%, gemini-cli google-gemini-3.1-pro 22.8%, openhands anthropic-claude-opus-4-7 11.2%, openhands gemini-3.5-flash 5.2%, openhands glm-glm-5.1 11.7%, openhands google-gemini-3.1-pro 11.9%, openhands minimax-MiniMax-M3 25.9%, openhands openai-gpt-5.5 11.9%, openhands xai-grok-4.3 13.6%." src="img/setups-dark.svg">
</picture>
<!-- /figure -->

- The planted results hardly depend on the setup. A 20-point gain is noticed in 20.3% to 22.6% of three-task evals.
- Nine tasks give fewer false verdicts in 17 of 17 setups. The saving is at least as large as the loss in 12 of 17. Both counts were made after the results.
- On the recorded runs, nine tasks give up more: the rule says "helps" in 20.9% of evals at 3 x 3 and in 15.1% at 9 x 1.
- The recorded results also vary more, because the gains differ between setups. Nothing is planted there, so the true answer isn't known and these are only shares of verdicts.

## How often does a verdict change?

Two evals of the same nine tasks, each with its own runs, gave different SkillCheck verdicts in 20.8% of cases. If any positive difference counts as "helps", they differed in 31.8%.

## What if the gain is smaller, or there is none?

SkillCheck's rule, with three repeats of each task:

<!-- figure table-results-1 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-results-1-phone-dark.svg">
  <img alt="18, Notices a 10-point gain: 10.7%, Notices a 20-point gain: 21.6%. 36, Notices a 10-point gain: 14.5%, Notices a 20-point gain: 33.6%. 60, Notices a 10-point gain: 18.2%, Notices a 20-point gain: 46.9%. 120, Notices a 10-point gain: 28.6%, Notices a 20-point gain: 74.4%." src="img/table-results-1-dark.svg">
</picture>
<!-- /figure -->

The false verdicts of the main result assume that a skill helps some tasks and hurts others, with an average of zero. When it changes nothing on any task, the two layouts are level: 4.0% false verdicts at 3 x 3 and 4.4% at 9 x 1. So the case for nine tasks rests on tasks reacting differently, which [they do in this benchmark](S2.md).

## How other tools judge the same evals

Each tool has its own rule for turning runs into a verdict. The figure in the [README](../README.md#the-rule-matters-more-than-the-layout) shows their false and correct verdicts.

"Cannot speak" means that no possible result of that size gives a verdict. The other answers, when skills really add 20 points:

<!-- figure table-results-2 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-results-2-phone-dark.svg">
  <img alt="SkillCheck, 3 x 3: wrong &quot;harms&quot;: 0.6%, 3 x 3: no verdict: 77.8%, 9 x 1: wrong &quot;harms&quot;: 0.2%, 9 x 1: no verdict: 81.5%. dotnet sign test, 3 x 3: wrong &quot;harms&quot;: cannot speak, 3 x 3: no verdict: cannot speak, 9 x 1: wrong &quot;harms&quot;: 0.0%, 9 x 1: no verdict: 95.3%. vally-cli McNemar, 3 x 3: wrong &quot;harms&quot;: 0.0%, 3 x 3: no verdict: 97.0%, 9 x 1: wrong &quot;harms&quot;: 0.0%, 9 x 1: no verdict: 98.8%. agent-skill-eval, 3 x 3: wrong &quot;harms&quot;: cannot speak, 3 x 3: no verdict: cannot speak, 9 x 1: wrong &quot;harms&quot;: cannot speak, 9 x 1: no verdict: cannot speak. skill-eval-harness, 3 x 3: wrong &quot;harms&quot;: cannot speak, 3 x 3: no verdict: cannot speak, 9 x 1: wrong &quot;harms&quot;: 0.0%, 9 x 1: no verdict: 98.8%. NVIDIA thresholds (adapted), 3 x 3: wrong &quot;harms&quot;: 11.4%, 3 x 3: no verdict: 14.1%, 9 x 1: wrong &quot;harms&quot;: 8.1%, 9 x 1: no verdict: 13.5%. Any positive difference, 3 x 3: wrong &quot;harms&quot;: 11.4%, 3 x 3: no verdict: 14.1%, 9 x 1: wrong &quot;harms&quot;: 8.1%, 9 x 1: no verdict: 13.5%. Paired t test, 3 x 3: wrong &quot;harms&quot;: 0.0%, 3 x 3: no verdict: 97.4%, 9 x 1: wrong &quot;harms&quot;: 0.1%, 9 x 1: no verdict: 87.2%. evalstats, 3 x 3: wrong &quot;harms&quot;: cannot speak, 3 x 3: no verdict: cannot speak, 9 x 1: wrong &quot;harms&quot;: cannot speak, 9 x 1: no verdict: cannot speak." src="img/table-results-2-dark.svg">
</picture>
<!-- /figure -->

- These are selected rules, adapted to pass or fail trials as PREREG section 4 lists. They are not judgements of whole tools.
- NVIDIA's thresholds were built for that tool's own graded score. At 18 runs they reduce to the sign of the difference.
- The dotnet row leaves out that tool's 20% practical floor and its judge votes.

## Worked example: two briefs, 12 tasks

Two sets of instructions (briefs) were given to the same small model, Haiku. Which one passes more often, and which one costs less for each success?

Each brief ran 3 times on each of 12 tasks. That eval's own rules excluded one run, so `data/example-claims-check/runs.json` holds 71 runs.

```math
\mathrm{cost\ per\ success} = \frac{\mathrm{total\ cost\ of\ all\ runs}}{\mathrm{number\ of\ successful\ runs}}
```

<!-- figure worked -->
<picture>
  <source media="(max-width: 768px)" srcset="img/worked-phone-dark.svg">
  <img alt="Two briefs on 12 tasks. Pass-rate difference 0.000, interval -0.156 to 0.156. Cost per success ratio 1.446, interval 0.979 to 2.063. The interval of the ratio includes 1, equal cost." src="img/worked-dark.svg">
</picture>
<!-- /figure -->

- The two briefs passed equally often. The pass-rate difference is 0.000 [-0.156, 0.156], so the interval still allows a gain or a loss of about 16 points.
- The cost per success ratio is 1.446 [0.979, 2.063]. A cost penalty is likely but not established.
- With 12 tasks, read the interval of the ratio as roughly 90 per cent ([METHOD, section 8](METHOD.md#8-coverage-study)).

```
uv run python tools/skill_eval_stats.py ratio data/example-claims-check/runs.json --a claims_check --b plain --seed 20261216
```

The nearest size that the `plan` command covers is 10 tasks x 3 repeats (60 runs). There, SkillCheck's rule gives 8.1% false verdicts. At a 20-point lift it gives 46.9% correct ones and no verdict in 53.0%.

## Our own three-answer rule

Our rule beats none of the existing rules under the published comparison.

<!-- figure split -->
<picture>
  <source media="(max-width: 768px)" srcset="img/split-phone-dark.svg">
  <img alt="How our rule was chosen and tested. Tasks split once at random. One half chooses the rule. The other half is held back. Paired t interval is chosen. Tested at 9 x 1 and 6 x 3. Beats none of the existing rules." src="img/split-dark.svg">
</picture>
<!-- /figure -->

- Most rules can only say "helps", "harms" or nothing. The candidates here are existing tests that can also say "no gain of 10 points or more", so silence and a real "no" are told apart.
- It beats an existing rule only when, at both sizes, it has at least 1 point more correct verdicts with no more than 1 point more false ones.

<!-- figure own -->
<picture>
  <source media="(max-width: 768px)" srcset="img/own-phone-dark.svg">
  <img alt="Our rule beats none of the existing rules. At 9 x 1: Our rule 12.7% correct and 2.4% false, SkillCheck 18.3% correct and 5.0% false, dotnet sign test 4.4% correct and 0.2% false, vally-cli McNemar 1.1% correct and 0.1% false, skill-eval-harness 1.1% correct and 0.1% false, NVIDIA (adapted) 79.2% correct and 75.3% false, Any positive difference 79.2% correct and 75.3% false. At 6 x 3: Our rule 16.4% correct and 2.7% false, SkillCheck 33.5% correct and 8.3% false, dotnet sign test 6.6% correct and 0.3% false, vally-cli McNemar 17.6% correct and 2.2% false, skill-eval-harness 1.0% correct and 0.1% false, NVIDIA (adapted) 87.8% correct and 70.0% false, Any positive difference 87.8% correct and 84.4% false." src="img/own-dark.svg">
</picture>
<!-- /figure -->

### How the rule was chosen and tested

On one half of each setup's tasks, the winner had the most correct "helps" at a 20-point lift, averaged over three sizes, with at most 5% false verdicts at each.

<!-- figure table-results-3 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-results-3-phone-dark.svg">
  <img alt="1. Paired t interval, 9 x 1 false: 2.4%, 9 x 1 correct: 12.7%, 18 x 1 false: 3.9%, 18 x 1 correct: 27.1%, 6 x 3 false: 3.0%, 6 x 3 correct: 16.0%. 2. Sign-flip test, 9 x 1 false: 0.1%, 9 x 1 correct: 1.1%, 18 x 1 false: 0.7%, 18 x 1 correct: 13.6%, 6 x 3 false: 0.1%, 6 x 3 correct: 1.0%. 3. Sign test, 9 x 1 false: 0.1%, 9 x 1 correct: 1.1%, 18 x 1 false: 0.7%, 18 x 1 correct: 13.6%, 6 x 3 false: 0.1%, 6 x 3 correct: 1.0%." src="img/table-results-3-dark.svg">
</picture>
<!-- /figure -->

The other half tested it, and the figure above shows the correct verdicts. These are the false ones:

<!-- figure table-results-4 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-results-4-phone-dark.svg">
  <img alt="Chosen: paired t with three answers, False verdicts, 9 x 1: 2.4%, False verdicts, 6 x 3: 2.7%. Candidate 2, False verdicts, 9 x 1: 0.1%, False verdicts, 6 x 3: 0.1%. Candidate 3, False verdicts, 9 x 1: 0.1%, False verdicts, 6 x 3: 0.1%. SkillCheck, False verdicts, 9 x 1: 5.0%, False verdicts, 6 x 3: 8.3%. dotnet sign test, False verdicts, 9 x 1: 0.2%, False verdicts, 6 x 3: 0.3%. vally-cli McNemar, False verdicts, 9 x 1: 0.1%, False verdicts, 6 x 3: 2.2%. skill-eval-harness, False verdicts, 9 x 1: 0.1%, False verdicts, 6 x 3: 0.1%. NVIDIA thresholds (adapted), False verdicts, 9 x 1: 75.3%, False verdicts, 6 x 3: 70.0%. Any positive difference, False verdicts, 9 x 1: 75.3%, False verdicts, 6 x 3: 84.4%. Paired t test, False verdicts, 9 x 1: 2.4%, False verdicts, 6 x 3: 2.7%." src="img/table-results-4-dark.svg">
</picture>
<!-- /figure -->

- Candidates 2 and 3 were correct in 1.1% of evals at 9 x 1 and in 1.0% at 6 x 3.
- The paired t test alone matches the chosen rule, which only adds the third answer, so it is left out of the comparison.
- agent-skill-eval and evalstats cannot speak at these sizes.
- The third answer can be wrong too. At a planted 20-point lift the chosen rule said "no gain of 10 points or more" in 3.0% of evals at 9 x 1 and in 1.1% at 6 x 3.

## Harm per task

Can a skill make an agent worse? We did not find significant harm on any of the 89 tasks.

<!-- figure harm -->
<picture>
  <source media="(max-width: 768px)" srcset="img/harm-phone-dark.svg">
  <img alt="All setups, 74 setups: 16 of 89 tasks score lower with skills, 0 significantly. The study setups, 17 setups: 14 of 89 tasks score lower with skills, 0 significantly." src="img/harm-dark.svg">
</picture>
<!-- /figure -->

- Each task has its own permutation test for a lower pass rate with skills, stratified by setup, with Benjamini-Hochberg at 10%.
- More tasks score lower with skills than one shared effect would produce, so the benefit varies by task ([the reanalysis](S2.md)).
- A task with no true effect can still score lower by chance. An independent reanalysis ([arXiv 2611.33943](https://arxiv.org/abs/2611.33943)) also found no significant loss on any task.
- Some losses may still be real. In that paper, agent and task pairs picked for an apparent loss averaged about 7 points lower with skills on held-out trials.

## Recreated projects

To check that this code measures what others measure, one published result from each of four projects was recreated, and all four match. The readings for these parts, F to I, were written down after the core results had been seen.

### F, evalstats

The recreated rate of false verdicts (type I error) is a match: 0.0094 is consistent with the published 0.009. The figure shows its default comparison on this study's evals.

<!-- figure evalstats -->
<picture>
  <source media="(max-width: 768px)" srcset="img/evalstats-phone-dark.svg">
  <img alt="evalstats on this study&#x27;s evals. 18 x 1: 2.5% false at zero average lift, 23.8% correct at a 20-point lift. 20 x 1: 2.7% false at zero average lift, 27.3% correct at a 20-point lift. 20 x 3: 1.6% false at zero average lift, 51.9% correct at a 20-point lift." src="img/evalstats-dark.svg">
</picture>
<!-- /figure -->

On placebo evals, where both sides are a mix of the same trials, the false verdicts are 2.3% at 18 x 1, 2.6% at 20 x 1 and 1.3% at 20 x 3.

### G, July replay

This project asks how many runs an eval needs. The rerun is a match (the 8 rows of the minimum-budget file, budgets exactly and unresolved rates to 1e-9).

- On this benchmark every minimum budget is "not estimable" (12 of 12 rows).
- All 17 setups favour skills in the full data, and all but 1 do at a 10-point threshold, so one side of the error rates rests on fewer than 3 setups.

### H, SWE-Skills-Bench

This part asks how often a small eval points the wrong way. The rerun is a match (input md5 as PREREG, 392 skill and setup pairs).

Each drawn set of batches is compared with the remaining ones, which pushes near-zero effects towards opposite signs. A wrong-sign share near 50% is therefore not pure noise.

<!-- figure table-results-5 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-results-5-phone-dark.svg">
  <img alt="Any positive difference, Batches drawn: 3, Evals with a verdict: 63.9%, Verdicts with the wrong sign: 49.5%. Any positive difference, Batches drawn: 5, Evals with a verdict: 75.2%, Verdicts with the wrong sign: 49.3%. NVIDIA thresholds (adapted), Batches drawn: 3, Evals with a verdict: 24.7%, Verdicts with the wrong sign: 50.0%. NVIDIA thresholds (adapted), Batches drawn: 5, Evals with a verdict: 25.5%, Verdicts with the wrong sign: 51.0%. Paired t test, Batches drawn: 3, Evals with a verdict: 0.7%, Verdicts with the wrong sign: 62.4%. Paired t test, Batches drawn: 5, Evals with a verdict: 0.8%, Verdicts with the wrong sign: 68.8%. dotnet sign test, Batches drawn: 5, Evals with a verdict: 0.1%, Verdicts with the wrong sign: 63.3%." src="img/table-results-5-dark.svg">
</picture>
<!-- /figure -->

- Draws left unresolved: 17.9% with 3 batches and 24.9% with 5.
- The dotnet sign test cannot speak with 3 batches, and skill-eval-harness cannot with either number.

### I, skill-placebo

This project compares skills with placebos, files that should have no effect. The rerun is a match (superpowers cost ratio 0.980 [0.911, 1.060] against 0.98 [0.91, 1.06]).

<!-- figure placebo -->
<picture>
  <source media="(max-width: 768px)" srcset="img/placebo-phone-dark.svg">
  <img alt="Placebo against placebo, 10 comparisons. Cost ratio interval excludes 1 in 3. Pass difference interval excludes 0 in 1. SkillCheck&#x27;s rule says &quot;helps&quot; in 4." src="img/placebo-dark.svg">
</picture>
<!-- /figure -->

The 10 comparisons pair its 5 placebo arms.

<!-- figure costs -->
<picture>
  <source media="(max-width: 768px)" srcset="img/costs-phone-dark.svg">
  <img alt="Cost ratios of nine skills with 95% intervals. Per trial, as skill-placebo computes it: agent-skills 0.95 [0.90, 0.99], caveman 0.99 [0.91, 1.06], compound-engineering 1.04 [0.91, 1.23], i-have-adhd 0.92 [0.86, 0.98], karpathy 1.09 [0.93, 1.23], mattpocock 1.05 [0.99, 1.12], planning-with-files 1.05 [0.91, 1.19], ponytail 0.88 [0.76, 0.97], superpowers 0.98 [0.91, 1.06]. Per success, as this repository computes it: agent-skills 0.95 [0.78, 1.05], caveman 0.91 [0.73, 1.01], compound-engineering 1.04 [0.94, 1.30], i-have-adhd 0.92 [0.82, 1.05], karpathy 1.13 [0.96, 1.34], mattpocock 1.09 [1.02, 1.28], planning-with-files 1.31 [1.09, 1.77], ponytail 0.84 [0.69, 0.99], superpowers 1.02 [0.93, 1.16]." src="img/costs-dark.svg">
</picture>
<!-- /figure -->

The exact intervals are in `expected/replay-I.json`.

## Limits

- It is one benchmark, with few trials for each task and setup and at most 3 repeats.
- Every task in the benchmark has its own skills, so the results describe curated skills across tasks and never one named skill.
- The cases where skills do nothing or add 20 points are constructed from real trials. Trials with and without skills are paired at random.
- One part of the study mixes trials with and without skills to act as a placebo. That can make false verdicts more common than in a true placebo: SkillCheck at 9 x 1 says "helps" in 2.2% of those evals, and in 0.8% when the no-skills trials are compared with themselves.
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
uv run python -m scripts.build_readme --public --check
```

- This needs a git clone, because the runner reads the commit history. A zip download fails.
- Over two runs, the core step took 18 to 25 minutes on GitHub's Ubuntu machine and 37 to 44 on its Windows machine.

<!-- figure order -->
<picture>
  <source media="(max-width: 768px)" srcset="img/order-phone-dark.svg">
  <img alt="What was fixed before the results: Study rules frozen, Rules published, commit 2de056c, Code checked on known answers. Then the main results. What came after: Leave-one-out check, Recreated projects read, Plan command and figures." src="img/order-dark.svg">
</picture>
<!-- /figure -->

- The rules were published before the results existed: [PREREG at commit 2de056c](https://github.com/AdiMendelowitz/skill-eval-replay/blob/2de056c3afeab99d18238e6bcc15ca363b5d7cb0/PREREG.md). The copy here is `docs/PREREG.md`.
- Later readings and changes are in [DEVIATIONS](DEVIATIONS.md).
- The header of the results files names a commit of a private repository. `scripts.replay_check` compares everything else.
- PREREG's `6612e34` refers to the function `passrate_diff` in `tools/skill_eval_stats.py`.
- Parts F to I run pinned third-party code in its own environment (PREREG section 10).
- `tools/skill_eval_stats.py` also computes the cost per success ratio and the paired pass-rate difference. [METHOD](METHOD.md) states the formulas.

