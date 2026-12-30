<h1>
<!-- figure title-method -->
<picture>
  <source media="(max-width: 768px)" srcset="img/title-method-phone-dark.svg">
  <img alt="Method: skill-evaluation statistics" src="img/title-method-dark.svg">
</picture>
<!-- /figure -->
</h1>

What does a success cost, and how often does the agent succeed? `tools/skill_eval_stats.py` compares two versions of an agent on both, usually with and without a skill. This page gives its exact formulas.

<!-- figure map -->
<picture>
  <source media="(max-width: 768px)" srcset="img/map-phone-dark.svg">
  <img alt="How the parts of the method fit together. Real runs (section 1). Synthetic runs (section 7). Cost per success ratio (section 3). Pass-rate difference (section 4). Skill assigned or forced (section 5). Power of the decision (section 6). Coverage of the interval (section 8)." src="img/map-dark.svg">
</picture>
<!-- /figure -->

- Python 3.13 with numpy 2.5.3 and scipy 1.18.1 produced the shipped coverage files and the archived-record analysis. `uv.lock` now pins numpy 2.5.5 and the same scipy.
- The archived records behind the first analysis are not in the public repository.
- This page covers the tool only. The rules of the study itself are in [PREREG](PREREG.md) and [PREREG-2](PREREG-2.md), and its later checks in [AB-CHECKS](AB-CHECKS.md).

## 1. Data model

What goes in? A run is one attempt of one task by one version of the agent, called an arm.

<!-- table 1
| Field | Type | Meaning |
|---|---|---|
| `task` | string | the task |
| `arm` | string | named by the caller |
| `success` | bool | the run passed |
| `cost` | positive float | US dollars |
| `exposed` | bool, optional | the skill was loaded in that run |
-->
<!-- figure table-method-1 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-method-1-phone-dark.svg">
  <img alt="task, Type: string, Meaning: the task. arm, Type: string, Meaning: named by the caller. success, Type: bool, Meaning: the run passed. cost, Type: positive float, Meaning: US dollars. exposed, Type: bool, optional, Meaning: the skill was loaded in that run." src="img/table-method-1-dark.svg">
</picture>
<!-- /figure -->

### Input checks

Every run is checked first, including runs of arms that are not compared. A bad run stops the tool with a ValueError that names its index and field:

- the run is not a mapping, or lacks `task`, `arm`, `success` or `cost`
- `task` or `arm` is not a non-empty string
- `success` is not a bool
- `cost` is a bool, not a number, not finite, or not above 0

## 2. Archived-record analysis

How were the first, archived runs analysed?

<!-- figure records -->
<picture>
  <source media="(max-width: 768px)" srcset="img/records-phone-dark.svg">
  <img alt="From an archived record to a test. One JSON file per run. Flagged records are excluded. Track B: cost and pass or fail. Track A: tokens a skill file adds. Paired tests over tasks. Rule 4: a Welch test." src="img/records-dark.svg">
</picture>
<!-- /figure -->

### Which records count

- Records are one JSON file per run. Cost is `computed_cost_total`, and success is `check_exit_code == 0`.
- A record is excluded when its `flags` list contains `cost_assertion` or `permission_denied`. Every other record is valid.
- Only valid records with `track == "B"` enter the cost comparisons.
- The analysis stops when a version pin does not match, when exclusions exceed the pre-registered cap, or when a compared task has no valid run in one of the two arms.

### The task difference

```math
L_{t,x} = \ln \frac{C_{t,x}}{D_{t,x}}, \qquad D_{t,x} = \begin{cases} S_{t,x} & S_{t,x} > 0 \\ 0.5 & S_{t,x} = 0 \end{cases}
```

```math
d_t = L_{t,a} - L_{t,b}, \qquad \bar{d} = \frac{1}{T} \sum_t d_t
```

- $`a`$, $`b`$: the arm under test and the arm it is compared with
- $`t`$: one of $`T`$ tasks
- $`C_{t,x}`$: total cost of task $`t`$ in arm $`x`$
- $`S_{t,x}`$: its number of successes
- $`\bar{d}`$: below 0 when arm $`a`$ is cheaper per success

### The paired test

```math
\mathrm{se} = \frac{s}{\sqrt{T}}, \qquad \bar{d} \pm t_{1-\alpha,\,T-1}\,\mathrm{se}, \qquad p = P\!\left(t_{T-1} \le \frac{\bar{d}}{\mathrm{se}}\right)
```

- $`s`$: standard deviation of $`d_t`$ (ddof 1)
- $`\alpha`$: 0.025
- The test passes when the upper bound is below 0. Every variant below uses it.
- When se is 0, the t statistic is reported as null, and p is 0 when the mean is below 0 and 1 otherwise.

### What each comparison reports

Constants come from `CONSTANTS`, and the pre-registration file overrides them.

<!-- table 2
| Quantity | What it uses | Passes when |
|---|---|---|
| Primary | D = 0.5 at zero successes (`zero_pass_divisor`) | upper bound below 0 |
| Sentinel | D = 1 at zero successes (`sentinel_divisor`) | upper bound below 0 |
| Exclusion variant | only tasks where both arms have a success | upper bound below 0 |
| Practical bar | the mean of d | mean at or below `minimum_effect` |
| Quality guard | pass-rate differences, a minus b | lower bound above minus `quality_margin` (0.10) |
| Cache-adjusted | costs at one shared cache-read share | upper bound below 0 |
-->
<!-- figure table-method-2 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-method-2-phone-dark.svg">
  <img alt="Primary, What it uses: D = 0.5 at zero successes (zero_pass_divisor), Passes when: upper bound below 0. Sentinel, What it uses: D = 1 at zero successes (sentinel_divisor), Passes when: upper bound below 0. Exclusion variant, What it uses: only tasks where both arms have a success, Passes when: upper bound below 0. Practical bar, What it uses: the mean of d, Passes when: mean at or below minimum_effect. Quality guard, What it uses: pass-rate differences, a minus b, Passes when: lower bound above minus quality_margin (0.10). Cache-adjusted, What it uses: costs at one shared cache-read share, Passes when: upper bound below 0." src="img/table-method-2-dark.svg">
</picture>
<!-- /figure -->

- `rule1_pass` is true when the primary test, the exclusion variant and the practical bar all pass.
- `minimum_effect` is ln 0.85 by default and ln 0.80 in the shipped pre-registration.
- The quality guard keeps the pre-registered `paired` method, so equal differences on every task give a zero-width interval, such as [0, 0] in the shipped result. The zero-spread rule of section 4 applies to new evaluations only.
- A bootstrap of the mean of d reports the 2.5 and 97.5 per cent quantiles (`bootstrap_resamples`, 10,000, drawn with `numpy.random.default_rng(bootstrap_seed).integers`). It is labelled as limited, because few tasks give few distinct resamples.

### The cache-adjusted cost

Text the model has read before is cheaper. An arm can look cheap only because more of its input was cached, so each run's cost is recomputed at one shared cache-read share.

```math
N = \mathrm{input} + \mathrm{read} + \mathrm{creation}, \qquad w = \frac{\mathrm{creation}}{\mathrm{input} + \mathrm{creation}}
```

```math
\begin{gathered} r_{\mathrm{new}} = (1 - w)\, r_{\mathrm{input}} + w\, r_{\mathrm{write}} \\ \mathrm{cost} = N s\, r_{\mathrm{read}} + N (1 - s)\, r_{\mathrm{new}} + \mathrm{output} \cdot r_{\mathrm{output}} \end{gathered}
```

- $`s`$: the shared share, the mean over the two arms of cache-read tokens divided by all input-side tokens
- $`w`$: the written part of the uncached input, 0 when its denominator is 0
- $`r`$: price per token of each kind. $`r_{\mathrm{write}}`$ blends the 5-minute and 1-hour write rates by the run's `cache_write_5m` and `cache_write_1h` counts. It is the 5-minute rate when both are 0.

### Context runs and rule 4

Track A measures how many tokens a skill file adds. The size of a run is the mean over its triples, whose number is fixed by the caller's `structure`:

```math
\mathrm{size} = \mathrm{mean}\left( \mathrm{FILE} - \mathrm{BASE} - \mathrm{WRAP} \right)
```

- The probe threshold of a fixture is the minimum of its pre-registered unedited scores.
- A run whose first pass is below the threshold needs a second pass. When both are below, the run is scored at the fixture's `unedited_content_tokens` and flagged `scored_at_unedited_size`.
- Fixtures without thresholds are skipped and counted. The in-sample fixture is labelled as never gating. Dry-run records are refused.

Rule 4 asks whether the new file is at least 10 per cent smaller, with a Welch test.

```math
t = \frac{\bar{x} - 0.9\,\bar{y}}{\sqrt{\mathrm{var}(x)/n_x + \mathrm{var}(0.9\,y)/n_y}}, \qquad p = P(t_{\mathrm{df}} \le t)
```

- $`x`$, $`y`$: sizes of the new file and of the one it is compared with
- 0.9: the setting `comparator`
- Variances use ddof 1, and the degrees of freedom are Welch-Satterthwaite. The rule passes when $`p < \alpha`$.
- It needs at least `preregistered_r` and at least 2 runs per arm, and reports "underpowered" below that. Zero variance in both arms does not pass.

How many runs per arm does that need? The spread of a reference sample, raised to a cautious upper bound, gives the answer.

```math
\begin{gathered} \mathrm{cv}_{up} = \mathrm{cv} \sqrt{\frac{n - 1}{\chi^2_{0.20,\,n-1}}} \\ v_1 = \frac{(0.85\,\mathrm{cv}_{up})^2}{r}, \qquad v_2 = \frac{(0.9\,\mathrm{cv}_{up})^2}{r} \end{gathered}
```

- $`n`$: number of sizes in the reference sample
- $`\mathrm{cv}`$: their standard deviation over their mean (ddof 1), and $`\mathrm{cv}_{up}`$ its upper 80 per cent chi-square bound
- Power at $`r`$ runs per arm is the noncentral t survival at the one-sided critical value, with Welch degrees of freedom and noncentrality $`(0.9 - 0.85)/\sqrt{v_1 + v_2}`$.
- The answer is the smallest $`r`$ with power at least 0.80.
- Trigger rates are reported per fixture with a Clopper-Pearson interval. The pilot-stage `power_report` is a planning aid with no gate, documented in the code only.

### What the pre-registration does not fix

Stated on 2026-12-12 about an earlier evaluation, whose files `data/s1-prereg.json` and `scripts/reproduce.py` are not in this public copy. `data/s1-prereg.json` is unchanged and pins versions, seeds, thresholds and constants. Two choices live outside it:

- `expected_cells` is absent, so only cells seen in the records are checked for a valid run. `scripts/reproduce.py` prints any fixture with probe thresholds that has no context verdict.
- `S1_CONFIG` in `scripts/reproduce.py` sets the five comparisons, their order and the primary one. Each is tested at one-sided 0.025 with no correction for the family. None passes, so a correction would change no conclusion.

## 3. Ratio of aggregate cost per success (new evaluations)

How much does one success cost in each arm? All costs are added up and divided by all successes.

```math
\mathrm{CPS}(x) = \frac{\sum_t C_{t,x}}{\sum_t S_{t,x}}, \qquad \theta = \ln \frac{\mathrm{CPS}(a)}{\mathrm{CPS}(b)}
```

The ratio is $`e^{\theta}`$, and below 1 means that arm $`a`$ is cheaper per success. It is undefined when either arm has no success at all.

The interval is a BCa bootstrap over tasks, with B = 1,999 resamples by default. A drawn task brings every run of both arms, because the task is the pairing unit.

<!-- figure bca -->
<picture>
  <source media="(max-width: 768px)" srcset="img/bca-phone-dark.svg">
  <img alt="How the interval is built. Draw T tasks with replacement. Work out the ratio on that draw. Repeat, and order all the ratios. Adjust for bias and skew. Read the two bounds." src="img/bca-dark.svg">
</picture>
<!-- /figure -->

### Resamples without a success

```math
\theta^{*} = \begin{cases} +\infty & \mathrm{no\ success\ in\ arm\ } a \mathrm{\ only} \\ -\infty & \mathrm{no\ success\ in\ arm\ } b \mathrm{\ only} \\ \mathrm{undefined} & \mathrm{no\ success\ in\ either\ arm} \end{cases}
```

- Infinite values stay in the ordering and count in the bias correction and the quantiles. Versions before 2026-12-12 dropped them, which cut off the tail that blocks a "cheaper" verdict.
- Undefined values are left out, and `B_defined` counts the rest. If more than 5 per cent of the B values are undefined, the interval is reported as undefined.
- A quantile next to an infinite value is infinite, so a bound can be infinite.

### The adjusted quantiles

```math
z_0 = \Phi^{-1}\!\left( \frac{\#\{\theta^{*} < \theta\} + 0.5\,\#\{\theta^{*} = \theta\}}{B_{\mathrm{defined}}} \right)
```

```math
\begin{gathered} \hat{a} = \frac{\sum_i (m - \theta_{(i)})^3}{6 \left[ \sum_i (m - \theta_{(i)})^2 \right]^{1.5}} \\ \alpha_j = \Phi\!\left( z_0 + \frac{z_0 + z_j}{1 - \hat{a}\,(z_0 + z_j)} \right) \end{gathered}
```

- $`\theta_{(i)}`$ is the estimate without task $`i`$, and $`m`$ is the mean of those values. When the denominator of $`\hat{a}`$ is 0, $`\hat{a}`$ is 0.
- $`z_j`$ is $`\Phi^{-1}(0.025)`$ for the lower bound and $`\Phi^{-1}(0.975)`$ for the upper one. The bounds are the $`\alpha_j`$ quantiles of $`\theta^{*}`$, by numpy's default linear method.
- The interval is also undefined when any $`\theta_{(i)}`$ is undefined, when the fraction inside $`z_0`$ is 0 or 1, or when $`1 - \hat{a}(z_0 + z_j) \le 0`$ for either bound.
- The output holds theta, the ratio, the 95 per cent interval on both scales, z0, a, B, `B_defined` and the seed.

### A check of the acceleration by hand

Three tasks have costs a = (1, 2, 3) and b = (1, 1, 1), with one success per task in both arms.

<!-- table 3
| Task left out | Estimate without it | Deviation from the mean 0.671634 |
|---|---|---|
| 1 | ln 2.5 | -0.244656 |
| 2 | ln 2 | -0.021513 |
| 3 | ln 1.5 | 0.266169 |
-->
<!-- figure table-method-3 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-method-3-phone-dark.svg">
  <img alt="1, Estimate without it: ln 2.5, Deviation from the mean 0.671634: -0.244656. 2, Estimate without it: ln 2, Deviation from the mean 0.671634: -0.021513. 3, Estimate without it: ln 1.5, Deviation from the mean 0.671634: 0.266169." src="img/table-method-3-dark.svg">
</picture>
<!-- /figure -->

```math
\hat{a} = \frac{0.0042027}{6 \times 0.1311656^{1.5}} = 0.014745
```

## 4. Pass-rate difference, paired by task

Which arm succeeds more often on the same tasks?

```math
\begin{gathered} p_{t,x} = \frac{S_{t,x}}{n_{t,x}}, \qquad \delta_t = p_{t,a} - p_{t,b} \\ \bar{\delta} \pm t_{0.975,\,T-1}\,\frac{s_\delta}{\sqrt{T}} \end{gathered}
```

- $`n_{t,x}`$: number of runs of task $`t`$ in arm $`x`$
- $`s_\delta`$: standard deviation of the task differences $`\delta_t`$

"Not worse by more than a margin $`m`$" (non-inferiority) holds when the lower bound exceeds $`-m`$. That is a one-sided test at 2.5 per cent, the level of section 2 and of the ratio rule in section 6.

<!-- figure margin -->
<picture>
  <source media="(max-width: 768px)" srcset="img/margin-phone-dark.svg">
  <img alt="Pass-rate difference 0.000, interval -0.156 to 0.156. The lower bound is below the margin of -0.05, so non-inferiority is not shown." src="img/margin-dark.svg">
</picture>
<!-- /figure -->

- When every task has the same difference, the interval is undefined and non-inferiority does not hold. A few equal tasks say little about the spread of the task population.
- Versions before 2026-12-12 returned a zero-width interval, and section 2 still does as part of the archived method.

## 5. Intention-to-treat and forced exposure

An agent can have a skill and never open it. Does the skill help when it is available, and does it help when it is certainly read?

<!-- figure exposure -->
<picture>
  <source media="(max-width: 768px)" srcset="img/exposure-phone-dark.svg">
  <img alt="Two effects against the same comparator. Assigned the skill, loaded or not. Comparator arm. Skill forced into context. Intention-to-treat effect. Forced-exposure effect." src="img/exposure-dark.svg">
</picture>
<!-- /figure -->

- Intention-to-treat counts every run, whether or not the skill loaded.
- Both effects use section 3 and are reported side by side. The tool never combines them or rescales one by the trigger rate.

The trigger rate is the share of runs that loaded the skill. It comes with two 95 per cent intervals:

- Read the task-cluster percentile bootstrap (`cluster_interval`), because triggering usually depends on the task. It resamples tasks with replacement, with B as in section 3.
- The Clopper-Pearson interval treats runs as independent, and is too narrow when triggering depends on the task.

The rate counts every run of the assigned arm that records `exposed`, so its task set can differ from the intention-to-treat one.

The forced-exposure effect measures exposure only under two assumptions. The tool checks neither, so the caller states how both hold:

1. Forcing the skill into context acts like natural loading: having its tokens present from the first turn has no effect of its own on cost or success.
2. The forced arm and the comparator run on the same tasks, under the same harness, model and pinned versions.

## 6. Power and minimum detectable effect, by simulation

How likely is an eval of a given size to find a real saving?

<!-- figure power -->
<picture>
  <source media="(max-width: 768px)" srcset="img/power-phone-dark.svg">
  <img alt="When a simulated dataset passes. Ratio: upper bound below 1.00. Ratio at or below 0.90. Pass rate: lower bound above -0.05. The dataset passes." src="img/power-dark.svg">
</picture>
<!-- /figure -->

- The bar (0.90) and the margin (0.05) are defaults. An undefined interval is a failure.
- The defaults are S = 1,000 datasets and B = 1,999 resamples, as in section 8.

`power` returns the share of datasets that pass, with its Monte Carlo standard error:

```math
\mathrm{power} = \frac{\mathrm{datasets\ that\ pass}}{S}, \qquad \mathrm{se} = \sqrt{\frac{p\,(1 - p)}{S}}
```

<!-- table 4
| Command | What it scans | What it returns |
|---|---|---|
| `mde` | true ratios 0.95, 0.90, ..., 0.50 | the largest ratio with power at least 0.80, or none |
| `runs_for_power` | 3, 5, 8, 10, 15, 20 and 30 trials per task | the smallest number with power at least 0.80, or none |
-->
<!-- figure table-method-4 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-method-4-phone-dark.svg">
  <img alt="mde, What it scans: true ratios 0.95, 0.90, ..., 0.50, What it returns: the largest ratio with power at least 0.80, or none. runs_for_power, What it scans: 3, 5, 8, 10, 15, 20 and 30 trials per task, What it returns: the smallest number with power at least 0.80, or none." src="img/table-method-4-dark.svg">
</picture>
<!-- /figure -->

Both scans return the power and its standard error at every step. Near 0.80 that error is about 0.013, so a scan can stop one step early or late by chance.

### The real size of the test

The nominal size is one-sided 2.5 per cent. The interval covers less than 95 per cent in many cells (section 8), so the real size differs:

- With 12 tasks the interval covers about 90 per cent. If the tails share the miss evenly, each holds about 5 per cent, roughly double the nominal size. That split was not measured.
- With 87 tasks the mean coverage is 0.943 over 42 cells. Of those, 9 under-cover by the rule of section 8, so the size is near the nominal level but not always at it.

## 7. Data-generating process for coverage and power

Sections 6 and 8 need runs whose true answer is known, so the tool makes them.

<!-- figure dgp -->
<picture>
  <source media="(max-width: 768px)" srcset="img/dgp-phone-dark.svg">
  <img alt="How a synthetic dataset is made. Task pass rates, correlated arms. Task cost effect, shared by the arms. Each run passes or fails. Run noise added to each cost. A ratio whose true value is known." src="img/dgp-dark.svg">
</picture>
<!-- /figure -->

<!-- table 5
| Parameter | Value | Meaning |
|---|---|---|
| T, n | per cell | tasks, and trials per task per arm |
| p | per cell | true pass rate, equal in both arms |
| r | per cell | true ratio of mean cost, a over b |
| kappa | 10 | concentration of the task pass rates |
| rho | 0.5 | correlation of the two arms' pass rates |
| tau | 0.5 | sd of the task cost effect |
| sigma | 0.5 | sd of the run cost noise |
-->
<!-- figure table-method-5 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-method-5-phone-dark.svg">
  <img alt="T, n, Value: per cell, Meaning: tasks, and trials per task per arm. p, Value: per cell, Meaning: true pass rate, equal in both arms. r, Value: per cell, Meaning: true ratio of mean cost, a over b. kappa, Value: 10, Meaning: concentration of the task pass rates. rho, Value: 0.5, Meaning: correlation of the two arms&#x27; pass rates. tau, Value: 0.5, Meaning: sd of the task cost effect. sigma, Value: 0.5, Meaning: sd of the run cost noise." src="img/table-method-5-dark.svg">
</picture>
<!-- /figure -->

```math
p_{t,x} = F^{-1}_{\mathrm{Beta}(p\kappa,\,(1-p)\kappa)}\!\left( \Phi(z_x) \right)
```

- $`(z_a, z_b)`$: a normal pair with correlation $`\rho`$, one per task
- $`p_{t,x}`$: the pass rate of the task, and each run succeeds independently with that chance

```math
\begin{gathered} \ln \mathrm{cost} = \ln m_x - \frac{\tau^2 + \sigma^2}{2} + u_t + e \\ m_a = r, \quad m_b = 1 \end{gathered}
```

- $`u_t \sim N(0, \tau^2)`$: a task effect that both arms share
- $`e \sim N(0, \sigma^2)`$: noise of each run
- Cost does not depend on success.

The mean cost is then exactly $`m_x`$, and the true value of $`\theta`$ is $`\ln r`$.

### Two optional extensions

Their defaults leave every draw above unchanged.

- Unequal pass rates centre arm a on $`p_a`$ and arm b on $`p_b`$, from the same pair of normals. The default is $`p_a = p_b = p`$.
- With success-dependent cost, a failed run costs $`f`$ times what a successful run of the same task would cost. The default is $`f = 1`$, and $`\ln f`$ is added to the log cost of a failed run. The $`n`$ base costs are drawn as before, and the first $`S`$ of them are the successful runs, so the cost sum is `sum(c[:S]) + f sum(c[S:])`.

```math
\theta = \ln r + \ln \frac{p_a + f\,(1 - p_a)}{p_a} - \ln \frac{p_b + f\,(1 - p_b)}{p_b}
```

With both, this is the true value. It is $`\ln(r\,p_b / p_a)`$ when $`f = 1`$, and $`\ln r`$ for any $`f`$ when $`p_a = p_b`$.

## 8. Coverage study

Does a 95 per cent interval hold the true value 95 times in 100? Coverage is the share of synthetic datasets whose interval does. An undefined estimate or interval counts as a miss.

```math
\begin{gathered} c = \frac{\mathrm{datasets\ covered}}{R}, \qquad \mathrm{se}_c = \sqrt{\frac{c\,(1 - c)}{R}} \\ \mathrm{under\text{-}covers\ when\ } c + 2\,\mathrm{se}_c < 0.95 \end{gathered}
```

- $`R`$: number of datasets, and $`\mathrm{se}_c`$ the simulation error of the coverage

<!-- figure coverage -->
<picture>
  <source media="(max-width: 768px)" srcset="img/coverage-phone-dark.svg">
  <img alt="Measured coverage of the nominal 95 per cent interval of the cost ratio. 12 tasks, pass rates of 0.5 or 0.95: 0.881 to 0.933. 87 tasks: 0.925 to 0.965." src="img/coverage-dark.svg">
</picture>
<!-- /figure -->

- T = 87: 0.925 to 0.965 in every cell.
- T = 12 with pass rates of 0.5 or 0.95: 0.881 to 0.933, about 0.90 on average, so with few tasks read the interval as roughly 90 per cent.
- Grid U: 0.927 to 0.958 at T = 87, and 0.892 to 0.926 at T = 12, about 0.91 on average. The interval was defined in every dataset.

With 12 tasks and a pass rate of 0.05, coverage is 0.219 to 0.814, because many intervals are undefined:

<!-- table 6
| Trials per task | Datasets with an undefined interval |
|---|---|
| 3 | 77.0 to 77.7 per cent |
| 5 | 48.0 to 49.7 per cent |
| 10 | 13.7 to 15.3 per cent |
-->
<!-- figure table-method-6 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-method-6-phone-dark.svg">
  <img alt="3, Datasets with an undefined interval: 77.0 to 77.7 per cent. 5, Datasets with an undefined interval: 48.0 to 49.7 per cent. 10, Datasets with an undefined interval: 13.7 to 15.3 per cent." src="img/table-method-6-dark.svg">
</picture>
<!-- /figure -->

Pass-rate gaps larger than 0.1, unequal arms at low pass rates, and a failure cost factor above 2 are untested.

### The two grids

Both use R = 1,000 datasets per cell, B = 1,999 resamples, T of 12 or 87, n of 3, 5 or 10, and r of 1.0 or 0.8.

<!-- table 7
| Grid | Also varies | Cells |
|---|---|---|
| Main, `data/coverage.csv` | p of 0.05, 0.5 or 0.95 | 36 |
| U, `data/coverage-U.csv` | (p_a, p_b) of (0.6, 0.5) or (0.5, 0.6), f of 1.0 or 2.0 | 48 |
-->
<!-- figure table-method-7 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-method-7-phone-dark.svg">
  <img alt="Main, data/coverage.csv, Also varies: p of 0.05, 0.5 or 0.95, Cells: 36. U, data/coverage-U.csv, Also varies: (p_a, p_b) of (0.6, 0.5) or (0.5, 0.6), f of 1.0 or 2.0, Cells: 48." src="img/table-method-7-dark.svg">
</picture>
<!-- /figure -->

### Columns, seeds and how to rerun a cell

- Main grid columns: T, n, p, r, R, coverage, mc_se, undefined_fraction, chunk_seed, cell_index, seconds.
- Grid U columns: T, n, pa, pb, f, r, truth, R, coverage, mc_se, undefined_fraction, chunk_seed, cell_index, seconds. Its cells are indexed 0 to 47 in the order T, n, (p_a, p_b), f, r, with r fastest.
- Cell i draws from `numpy.random.default_rng(numpy.random.SeedSequence([chunk_seed, i]))`, with i the cell's index in the full grid.
- The `seconds` column is machine timing and is not expected to repeat.

```
skill_eval_stats.py coverage --cells <i> --R 1000 --seed <chunk_seed> --out <file>
```

Add `--grid U` for the second grid.

## 9. The 17 setups

Which agents do the study's numbers come from? A setup is an agent tool plus a model. It is kept when at least 40 tasks have 3 or more usable trials both with and without skills, and only those tasks count.

<!-- table 8
| Agent tool | Model | Tasks |
|---|---|---|
| Claude Code | Claude Haiku 4.5 | 87 |
| Claude Code | Claude Opus 4.5 | 83 |
| Claude Code | Claude Opus 4.6 | 84 |
| Claude Code | Claude Opus 4.7 | 61 |
| Claude Code | Claude Sonnet 4.5 | 86 |
| Codex | GPT-5.2 Codex | 60 |
| Codex | GPT-5.5 | 52 |
| Gemini CLI | Gemini 3 Flash Preview | 87 |
| Gemini CLI | Gemini 3 Pro Preview | 66 |
| Gemini CLI | Gemini 3.1 Pro | 87 |
| OpenHands | Claude Opus 4.7 | 55 |
| OpenHands | Gemini 3.5 Flash | 88 |
| OpenHands | GLM-5.1 | 60 |
| OpenHands | Gemini 3.1 Pro | 87 |
| OpenHands | MiniMax-M3 | 89 |
| OpenHands | GPT-5.5 | 61 |
| OpenHands | Grok 4.3 | 88 |
-->
<!-- figure table-method-8 -->
<picture>
  <source media="(max-width: 768px)" srcset="img/table-method-8-phone-dark.svg">
  <img alt="Claude Code, Model: Claude Haiku 4.5, Tasks: 87. Claude Code, Model: Claude Opus 4.5, Tasks: 83. Claude Code, Model: Claude Opus 4.6, Tasks: 84. Claude Code, Model: Claude Opus 4.7, Tasks: 61. Claude Code, Model: Claude Sonnet 4.5, Tasks: 86. Codex, Model: GPT-5.2 Codex, Tasks: 60. Codex, Model: GPT-5.5, Tasks: 52. Gemini CLI, Model: Gemini 3 Flash Preview, Tasks: 87. Gemini CLI, Model: Gemini 3 Pro Preview, Tasks: 66. Gemini CLI, Model: Gemini 3.1 Pro, Tasks: 87. OpenHands, Model: Claude Opus 4.7, Tasks: 55. OpenHands, Model: Gemini 3.5 Flash, Tasks: 88. OpenHands, Model: GLM-5.1, Tasks: 60. OpenHands, Model: Gemini 3.1 Pro, Tasks: 87. OpenHands, Model: MiniMax-M3, Tasks: 89. OpenHands, Model: GPT-5.5, Tasks: 61. OpenHands, Model: Grok 4.3, Tasks: 88." src="img/table-method-8-dark.svg">
</picture>
<!-- /figure -->
