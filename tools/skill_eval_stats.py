"""Statistics for skill evaluations, repeatable when a seed is given; no network access.

Part A (record analysis) carries the archived arithmetic unchanged; arm names, fixture names,
comparison pairs and report text are supplied by the caller through a config mapping.
Part B (ratio of aggregate cost per success, pass-rate difference, exposure, power, coverage)
implements the method fixed in the project's method note.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse
import csv
import io
import json
import math
import numbers
import time
from collections import defaultdict
from collections.abc import Mapping

import numpy as np
from scipy import stats

CONSTANTS = dict(alpha=0.025, minimum_effect=math.log(0.85), quality_margin=0.10,
                 zero_pass_divisor=0.5, sentinel_divisor=1.0, as_target=0.85,
                 comparator=0.9, detection_difference=0.05, power=0.80,
                 chi_square_coverage=0.80, bootstrap_resamples=10000,
                 within_resamples=2000, repeats=[3, 5, 8, 10])

# Caller-supplied names. Nothing here names an arm or a fixture.
DEFAULT_CONFIG = dict(
    comparisons=[],            # list of [candidate_arm, comparator_arm], reported in this order
    pilot_pair=None,           # [candidate_arm, comparator_arm] used by the pilot power report
    context_arms={},           # roles: candidate, reference, trigger -> arm names
    insample_fixture=None,     # fixture label that never gates
    power_fixture=None,        # fixture used by the pilot power report
    title="Evaluation analysis",
    open_point=None,           # free-text note stored under result["open_point"] when given
    pool_message="Choose a larger pool or a larger minimum effect if the pool is insufficient",
    structure=None,            # structural numbers of the archived design; None means DEFAULT_STRUCTURE
)

# Structural numbers of the archived design (docs/METHOD.md, section 2). They live in the caller's
# config, never in CONSTANTS, because CONSTANTS is written into the result.
DEFAULT_STRUCTURE = dict(triples_per_run=5, probe_scores=5, pilot_tasks=6, pilot_runs=5, reference_runs=5,
                         arms_in_budget=3, base_invocations=16, first_pass_per_probe=3, max_pass_per_probe=6,
                         budget_runs=(4, 50), min_pool=16, pool_multiplier=2)


def make_config(config=None):
    cfg = dict(DEFAULT_CONFIG)
    cfg["context_arms"] = {}
    if config:
        cfg.update(config)
    given = (config or {}).get("structure") or {}
    if not isinstance(given, Mapping):
        raise ValueError("structure must be a mapping")
    structure = dict(DEFAULT_STRUCTURE)
    structure.update(given)
    unknown = set(structure) - set(DEFAULT_STRUCTURE)
    if unknown:
        raise ValueError(f"unknown structure keys: {sorted(unknown)}")
    try:
        structure["budget_runs"] = tuple(structure["budget_runs"])
    except TypeError:
        raise ValueError("structure budget_runs must be [low, high] with low <= high") from None
    positive = lambda v: isinstance(v, int) and not isinstance(v, bool) and v > 0
    for key, value in structure.items():
        values = value if key == "budget_runs" else (value,)
        if not all(positive(v) for v in values):
            raise ValueError(f"structure {key} must hold positive integers")
    lo_hi = structure["budget_runs"]
    if len(lo_hi) != 2 or lo_hi[0] > lo_hi[1]:
        raise ValueError("structure budget_runs must be [low, high] with low <= high")
    if structure["reference_runs"] < 2 or structure["pilot_tasks"] < 2:
        raise ValueError("structure reference_runs and pilot_tasks must be at least 2")
    if structure["max_pass_per_probe"] < structure["first_pass_per_probe"]:
        raise ValueError("structure max_pass_per_probe must be at least first_pass_per_probe")
    cfg["structure"] = structure
    return cfg


# ---------------------------------------------------------------- Part A: record analysis

def sd_upper_factor(df, coverage=0.80):
    if df <= 0 or not 0 < coverage < 1:
        raise ValueError("positive degrees of freedom and coverage in (0,1) required")
    return math.sqrt(df / stats.chi2.ppf(1 - coverage, df))


def sd_upper(values, coverage=0.80):
    return float(np.std(values, ddof=1)) * sd_upper_factor(len(values)-1, coverage)


def paired(values, alpha=0.025):
    x = np.asarray(values, dtype=float)
    if len(x) < 2 or not np.all(np.isfinite(x)):
        return dict(pass_test=False, reason="at least two finite task values required")
    mean, sd = float(x.mean()), float(x.std(ddof=1))
    se = sd / math.sqrt(len(x))
    crit = stats.t.ppf(1-alpha, len(x)-1)
    if se:
        t = mean / se
        p = float(stats.t.cdf(t, len(x)-1))
    else:
        t, p = None, (0.0 if mean < 0 else 1.0)
    return dict(mean=mean, sd=sd, se=se, df=len(x)-1, t=t, p=p,
                interval=[mean-float(crit)*se, mean+float(crit)*se],
                pass_test=bool(mean+crit*se < 0))


def bootstrap(values, seed, resamples=10000):
    x = np.asarray(values, dtype=float)
    if len(x) == 0:
        raise ValueError("empty bootstrap")
    rng = np.random.default_rng(seed)
    means = x[rng.integers(0, len(x), size=(resamples, len(x)))].mean(axis=1)
    return dict(seed=seed, resamples=resamples,
                interval=np.quantile(means, [0.025, 0.975]).tolist(),
                label="limited: few distinct resamples")


def clopper_pearson(k, r):
    if not 0 <= k <= r or r < 1:
        raise ValueError("invalid binomial counts")
    return [0.0 if k == 0 else float(stats.beta.ppf(.025, k, r-k+1)),
            1.0 if k == r else float(stats.beta.ppf(.975, k+1, r-k))]


def paired_power(n, sd, effect=.1625, alpha=.025):
    if sd == 0:
        return 1.0
    return float(stats.nct.sf(stats.t.ppf(1-alpha, n-1), n-1,
                              effect*math.sqrt(n)/sd))


def smallest_n(sd, effect, power=.80, alpha=.025):
    if sd < 0 or effect <= 0 or not 0 < power < 1 or not 0 < alpha < 1:
        raise ValueError("invalid power parameters")
    for n in range(2, 100001):
        if paired_power(n, sd, effect, alpha) >= power:
            return n
    raise ValueError("required task count exceeds 100000")


def rule4_power(r, bounded_cv, alpha=.025, target=.85, comparator=.9):
    """Power for a CV already set to its upper 80 percent bound."""
    cv = bounded_cv
    v1, v2 = (cv*target)**2/r, (cv*comparator)**2/r
    if v1+v2 == 0:
        return 1.0
    df = (v1+v2)**2 / ((v1*v1+v2*v2)/(r-1))
    ncp = (comparator-target) / math.sqrt(v1+v2)
    return float(stats.nct.sf(stats.t.ppf(1-alpha, df), df, ncp))


def rule4_r(bounded_cv, power=.80, **kwargs):
    for r in range(2, 100001):
        if rule4_power(r, bounded_cv, **kwargs) >= power:
            return r
    raise ValueError("required repeats exceed 100000")


def welch_rule4(candidate, comparator, required_r, alpha=.025, scale=.9):
    x, y = np.asarray(candidate), np.asarray(comparator)*scale
    if min(len(x), len(y)) < required_r:
        return dict(pass_test=False, reason="underpowered")
    if min(len(x), len(y)) < 2:
        return dict(pass_test=False, reason="at least two runs per arm required")
    vx, vy = float(x.var(ddof=1))/len(x), float(y.var(ddof=1))/len(y)
    if vx+vy == 0:
        return dict(pass_test=False, reason="both arms have zero variance")
    df = (vx+vy)**2 / (vx*vx/(len(x)-1)+vy*vy/(len(y)-1))
    t = float(x.mean()-y.mean()) / math.sqrt(vx+vy)
    p = float(stats.t.cdf(t, df))
    return dict(t=t, df=df, p=p, pass_test=p < alpha)


def write_rate(record, rates):
    """Blended cache-write rate from the record's 5-minute and 1-hour split."""
    five, hour = record["cache_write_5m"], record["cache_write_1h"]
    if five + hour == 0:
        return rates["write_5m"]
    return (five*rates["write_5m"]+hour*rates["write_1h"])/(five+hour)


def cost_success(runs, divisor=.5, shared_cache=None):
    costs = []
    for r in runs:
        value = r["computed_cost_total"]
        if shared_cache is not None:
            value = 0.0
            for model, u in r["modelUsage"].items():
                rates = r["unit_rates"][model]
                total = u["inputTokens"]+u["cacheReadInputTokens"]+u["cacheCreationInputTokens"]
                nonread = u["inputTokens"]+u["cacheCreationInputTokens"]
                write_fraction = u["cacheCreationInputTokens"]/nonread if nonread else 0.0
                value += total*shared_cache*rates["read"]
                value += total*(1-shared_cache)*((1-write_fraction)*rates["input"]+write_fraction*write_rate(r, rates))
                value += u["outputTokens"]*rates["output"]
        costs.append(value)
    n = sum(r["check_exit_code"] == 0 for r in runs)
    amount = sum(costs)/(n or divisor)
    if amount <= 0:
        raise ValueError("nonpositive cost per success")
    return math.log(amount)


def validate(records, prereg):
    if not records:
        raise ValueError("no input records")
    flagged, voided = defaultdict(int), defaultdict(int)
    cells, valid_cells, valid = set(), set(), []
    for r in records:
        for key in ("claude_version", "model_id", "harness_md5", "runlib_md5", "pricing_md5"):
            if key not in prereg:
                raise ValueError(f"missing prereg pin: {key}")
            if r[key] != prereg[key]:
                raise ValueError(f"{key} mismatch in {r['run_id']}")
        cell = (r["track"], r["task_or_fixture_id"], r["arm"])
        cells.add(cell)
        flagged[r["batch_id"]] += 0
        voided[r["batch_id"]] += 0
        if "cost_assertion" in r["flags"]:
            flagged[r["batch_id"]] += 1
        elif "permission_denied" in r["flags"]:
            voided[r["batch_id"]] += 1  # a denied run is void and enters no endpoint
        else:
            valid.append(r)
            valid_cells.add(cell)
    if cells - valid_cells:
        raise ValueError(f"no valid run in cells: {sorted(cells-valid_cells)}; flagged={dict(flagged)}")
    expected = {tuple(cell) for cell in prereg.get("expected_cells", [])}
    if expected - valid_cells:
        raise ValueError(f"missing preregistered cells: {sorted(expected-valid_cells)}")
    if any(n > prereg["exclusion_cap"] for n in flagged.values()):
        raise ValueError(f"cost exclusion cap exceeded: {dict(flagged)}")
    if "void_cap" in prereg and any(n > prereg["void_cap"] for n in voided.values()):
        raise ValueError(f"void cap exceeded: {dict(voided)}")
    return valid, dict(sorted(flagged.items())), dict(sorted(voided.items()))


def describe(runs):
    fields = ["input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"]
    tokens = {k: sum(r["usage"][k] for r in runs) for k in fields}
    total = sum(tokens[k] for k in fields if k != "output_tokens")
    uncached = 0.0
    for r in runs:
        for model, u in r["modelUsage"].items():
            rates = r["unit_rates"][model]
            uncached += (u["inputTokens"]+u["cacheReadInputTokens"]+u["cacheCreationInputTokens"])*rates["input"]+u["outputTokens"]*rates["output"]
    return dict(cost_all=sum(r["computed_cost_total"] for r in runs),
                cost_passing=sum(r["computed_cost_total"] for r in runs if r["check_exit_code"] == 0),
                tokens=tokens, uncached_equivalent_cost=uncached,
                trigger_rate=sum(r["triggered"] for r in runs)/len(runs),
                success_rate=sum(r["check_exit_code"] == 0 for r in runs)/len(runs),
                cache_read_share=tokens["cache_read_input_tokens"]/total if total else 0.0)


def task_comparison(cells, candidate, comparator, c):
    tasks = sorted({t for t, a in cells if a in (candidate, comparator)})
    if any((t, a) not in cells for t in tasks for a in (candidate, comparator)):
        raise ValueError("missing compared task-and-arm cell")
    d, sentinel, quality, excluded, kept, sens = [], [], [], [], [], []
    no_pass = 0
    arms = {a: [r for t in tasks for r in cells[t, a]] for a in (candidate, comparator)}
    shared = sum(describe(arms[a])["cache_read_share"] for a in arms)/2
    for t in tasks:
        x, y = cells[t, candidate], cells[t, comparator]
        nx, ny = sum(r["check_exit_code"] == 0 for r in x), sum(r["check_exit_code"] == 0 for r in y)
        delta = cost_success(x, c["zero_pass_divisor"])-cost_success(y, c["zero_pass_divisor"])
        d.append(delta)
        sentinel.append(cost_success(x, c["sentinel_divisor"])-cost_success(y, c["sentinel_divisor"]))
        sens.append(cost_success(x, c["zero_pass_divisor"], shared)-cost_success(y, c["zero_pass_divisor"], shared))
        quality.append(nx/len(x)-ny/len(y))
        no_pass += (nx == 0)+(ny == 0)
        if nx == 0 or ny == 0:
            excluded.append(t)
        else:
            kept.append(delta)
    primary, exclusion = paired(d, c["alpha"]), paired(kept, c["alpha"])
    practical = float(np.mean(d)) <= c["minimum_effect"]
    guard = paired(quality, c["alpha"])
    guard["pass_test"] = bool("interval" in guard and guard["interval"][0] > -c["quality_margin"])
    return dict(tasks=tasks, differences=d, success_differences=quality, primary=primary,
                exclusion=exclusion, excluded_task_ids=excluded, sentinel=paired(sentinel, c["alpha"]),
                practical_bar=f"{c['minimum_effect']:.4f}", practical_pass=practical,
                rule1_pass=primary["pass_test"] and exclusion["pass_test"] and practical,
                bootstrap=bootstrap(d, c["bootstrap_seed"], c["bootstrap_resamples"]),
                quality_guard=guard, no_pass_cells=no_pass,
                zero_pass_note="one extra passing run on a no-pass task moves the log difference by about 0.69",
                cache_adjusted_sensitivity=paired(sens, c["alpha"]))


def context_runs(records, c, config=None):
    cfg = make_config(config)
    roles = cfg["context_arms"]
    st = cfg["structure"]
    groups = defaultdict(lambda: defaultdict(list))
    details = []
    skipped = defaultdict(int)
    for r in records:
        if r["track"] != "A" or "triples" not in r:
            continue
        if r["task_or_fixture_id"] not in c["probe_thresholds"]:
            skipped[r["task_or_fixture_id"]] += 1  # a fixture without a threshold never gates
            continue
        values = [t["FILE"]-t["BASE"]-t["WRAP"] for t in r["triples"]]
        if len(values) != st["triples_per_run"]:
            raise ValueError(f"context run must have {st['triples_per_run']} triples")
        fixture = r["task_or_fixture_id"]
        if r.get("dry_run"):
            raise ValueError("dry-run records are plumbing checks, not evaluation input")
        if len(c["probe_thresholds"][fixture]) != st["probe_scores"]:
            raise ValueError(f"probe threshold requires {st['probe_scores']} unedited scores")
        threshold = min(c["probe_thresholds"][fixture])
        first = r["first_pass_score"]
        second = r.get("second_pass_score")
        if first < threshold and second is None:
            raise ValueError("missing required second probe pass")
        fallback = first < threshold and second < threshold
        size = c["unedited_content_tokens"][fixture] if fallback else float(np.mean(values))
        groups[fixture][r["arm"]].append((size, bool(r["triggered"])))
        details.append(dict(run_id=r["run_id"], fixture=fixture, mean=float(np.mean(values)),
                            range=[min(values), max(values)], scored_at_unedited_size=fallback))
    verdicts = {}
    cand, ref, trig = roles.get("candidate"), roles.get("reference"), roles.get("trigger")
    for fixture, arms in sorted(groups.items()):
        item = dict(label="in-sample; never gates" if fixture == cfg["insample_fixture"] else "gating")
        if cand in arms and ref in arms:
            item["rule4"] = welch_rule4([v[0] for v in arms[cand]], [v[0] for v in arms[ref]], c["preregistered_r"], c["alpha"], c["comparator"])
        if trig in arms:
            k, n = sum(v[1] for v in arms[trig]), len(arms[trig])
            item["trigger"] = dict(k=k, r=n, interval=clopper_pearson(k, n))
        verdicts[fixture] = item
    return dict(runs=details, verdicts=verdicts, skipped_without_threshold=dict(sorted(skipped.items())),
                share_scored_at_unedited_size=sum(r["scored_at_unedited_size"] for r in details)/len(details) if details else None)


def rule4_from_sizes(sizes, c):
    """Rule 4 runs per arm from a reference sample of any size n >= 2 (the CV bounded at its upper
    chi-square bound with n - 1 degrees of freedom), so r can be re-estimated before the final batch."""
    x = np.asarray(sizes, dtype=float)
    if len(x) < 2 or not np.all(np.isfinite(x)) or x.mean() <= 0:
        raise ValueError("at least two finite positive reference sizes required")
    cv = float(np.std(x, ddof=1)/np.mean(x))
    bounded = cv*sd_upper_factor(len(x)-1, c["chi_square_coverage"])
    return dict(n=len(x), cv=cv, upper_cv=bounded,
                rule4_r=rule4_r(bounded, c["power"], alpha=c["alpha"], target=c["as_target"], comparator=c["comparator"]))


def per_model_descriptive(runs):
    groups = defaultdict(list)
    for r in runs:
        for model,u in r["modelUsage"].items():
            rec = dict(r)
            rec["modelUsage"] = {model:u}
            rec["computed_cost_total"] = r["computed_cost_per_model"][model]
            rec["usage"] = dict(input_tokens=u["inputTokens"],output_tokens=u["outputTokens"],
                                cache_creation_input_tokens=u["cacheCreationInputTokens"],
                                cache_read_input_tokens=u["cacheReadInputTokens"])
            groups[r["arm"],model].append(rec)
    return {f"{arm}/{model}":describe(values) for (arm,model),values in sorted(groups.items())}


def power_report(cells, comparison, records, c, config=None):
    cfg = make_config(config)
    if not cfg["pilot_pair"] or not cfg["power_fixture"] or "reference" not in cfg["context_arms"]:
        raise ValueError("config needs pilot_pair, power_fixture and context_arms.reference for the pilot power report")
    pair = tuple(cfg["pilot_pair"])
    fixture = cfg["power_fixture"]
    reference = cfg["context_arms"]["reference"]
    st = cfg["structure"]
    runs, tasks, refs = st["pilot_runs"], st["pilot_tasks"], st["reference_runs"]
    narms, lo, hi = st["arms_in_budget"], st["budget_runs"][0], st["budget_runs"][1]
    d, q = comparison["differences"], comparison["success_differences"]
    rng = np.random.default_rng(c["within_seed"])
    within = []
    for t in comparison["tasks"]:
        arms = [cells[t, a] for a in pair]
        if any(len(a) != runs for a in arms):
            raise ValueError(f"pilot power needs {runs} runs per task and arm")
        simulated = []
        for _ in range(c["within_resamples"]):
            samples = [[a[i] for i in rng.integers(0, runs, runs)] for a in arms]
            simulated.append(cost_success(samples[0], c["zero_pass_divisor"])-cost_success(samples[1], c["zero_pass_divisor"]))
        within.append(float(np.var(simulated, ddof=1)))
    w = float(np.mean(within))
    between = max(0.0, float(np.var(d, ddof=1))-w)
    factor = sd_upper_factor(len(d)-1, c["chi_square_coverage"])
    quality_n = smallest_n(sd_upper(q, c["chi_square_coverage"]), c["quality_margin"], c["power"], c["alpha"])
    rows = []
    for r in c["repeats"]:
        sd = math.sqrt(between+w*runs/r)
        n = smallest_n(sd*factor, abs(c["minimum_effect"]), c["power"], c["alpha"])
        held = max(n, quality_n)
        rows.append(dict(repeats=r, sd=sd, upper_sd=sd*factor, rule1_tasks=n,
                         rule2_tasks=quality_n, held_out_tasks=held,
                         required_pool=max(st["min_pool"], st["pool_multiplier"]*held),
                         pool_sufficient=c["pool_size"] >= max(st["min_pool"], st["pool_multiplier"]*held)))
    an = []
    for r in records:
        if r["track"] == "A" and r["arm"] == reference and r["task_or_fixture_id"] == fixture and "triples" in r:
            vals = [v["content"] for v in r["triples"]]
            threshold = min(c["probe_thresholds"][fixture])
            fallback = r["first_pass_score"] < threshold and r["second_pass_score"] < threshold
            an.append(c["unedited_content_tokens"][fixture] if fallback else float(np.mean(vals)))
    if len(an) != refs or len(d) != tasks:
        raise ValueError(f"pilot requires {tasks} tasks and {refs} reference-arm runs of the power fixture")
    cv = float(np.std(an, ddof=1)/np.mean(an))
    bounded_cv = cv*sd_upper_factor(refs-1, c["chi_square_coverage"])
    return dict(within_seed=c["within_seed"], within_variance=w, between_variance=between,
                task_counts=rows, pool_message=cfg["pool_message"],
                pilot_cv=cv, upper_cv=bounded_cv,
                rule4_r=rule4_r(bounded_cv, c["power"], alpha=c["alpha"], target=c["as_target"], comparator=c["comparator"]),
                budget=[dict(r=r, task_runs=narms*c["task_count"]*r,
                             task_invocations=narms*c["task_count"]*r,
                             context_runs=narms*c["fixture_count"]*r,
                             context_invocations_first=narms*c["fixture_count"]*r*(st["base_invocations"]+st["first_pass_per_probe"]*c["probe_count"]),
                             context_invocations_max=narms*c["fixture_count"]*r*(st["base_invocations"]+st["max_pass_per_probe"]*c["probe_count"])) for r in range(lo, hi+1)])


def analyse(records, prereg, stage="final", config=None):
    if stage not in ("pilot", "s3", "final"):
        raise ValueError("stage must be pilot, s3 or final")
    cfg = make_config(config)
    c = dict(CONSTANTS)
    c.update(prereg)
    for key in ("bootstrap_seed", "within_seed", "exclusion_cap", "preregistered_r", "probe_thresholds", "unedited_content_tokens", "pool_size", "task_count", "fixture_count", "probe_count"):
        if key not in c:
            raise ValueError(f"missing prereg constant: {key}")
    records, flagged, voided = validate(records, prereg)
    cells, groups = defaultdict(list), defaultdict(list)
    for r in records:
        if r["track"] == "B":
            cells[r["task_or_fixture_id"], r["arm"]].append(r)
            groups[r["arm"], r["model_id"]].append(r)
    comparisons = {}
    for a, b in cfg["comparisons"]:
        if any(arm == a for t, arm in cells) and any(arm == b for t, arm in cells):
            comparisons[f"{a} against {b}"] = task_comparison(cells, a, b, c)
    result = dict(constants=c, flagged_per_batch=flagged, voided_per_batch=voided,
                  descriptive=per_model_descriptive([r for r in records if r["track"] == "B"]),
                  task_comparisons=comparisons, context=context_runs(records, c, cfg))
    pilot_label = f"{cfg['pilot_pair'][0]} against {cfg['pilot_pair'][1]}" if cfg["pilot_pair"] else None
    if stage == "pilot" and pilot_label in comparisons:
        result["power"] = power_report(cells, comparisons[pilot_label], records, c, cfg)  # pilot shape only
    if stage == "s3":
        for comparison in comparisons.values():
            for key in ("rule1_pass", "practical_pass"):  # no overall rule is judged at this stage; the parts keep their own pass_test
                comparison.pop(key)
    if cfg["open_point"] is not None:
        result["open_point"] = cfg["open_point"]
    return result


def render(result):
    return json.dumps(result, sort_keys=True, indent=2, allow_nan=False)+"\n"


def load_records(logs):
    records = []
    for path in sorted(Path(logs).glob("*.record.json")):
        records.append(json.loads(path.read_text(encoding="utf-8")))
    return records


def cmd_analyse(a):
    config = json.loads(a.config.read_text(encoding="utf-8")) if a.config else None
    cfg = make_config(config)
    records = load_records(a.logs)
    result = analyse(records, json.loads(a.prereg.read_text(encoding="utf-8")), a.stage, cfg)
    rendered = render(result)
    a.json.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"# {cfg['title']}\n\n```json\n"+rendered+"```")


# ---------------------------------------------------------------- Part B: new-evaluation statistics

def tasks_from_runs(runs, a, b):
    """Per-task sums for arm a and arm b over tasks that have runs of both arms.

    Every run is checked first (docs/METHOD.md, section 1), including runs of other arms."""
    runs = list(runs)
    for i, r in enumerate(runs):
        check_run(i, r)
    agg = defaultdict(lambda: {a: [0.0, 0, 0], b: [0.0, 0, 0]})
    for r in runs:
        if r["arm"] in (a, b):
            cell = agg[r["task"]][r["arm"]]
            cell[0] += float(r["cost"])
            cell[1] += 1 if r["success"] else 0
            cell[2] += 1
    tasks = sorted(t for t, v in agg.items() if v[a][2] > 0 and v[b][2] > 0)
    if not tasks:
        raise ValueError("no task has runs of both arms")
    col = lambda arm, k: np.array([agg[t][arm][k] for t in tasks], dtype=float)
    return dict(tasks=tasks, Ca=col(a, 0), Sa=col(a, 1), na=col(a, 2),
                Cb=col(b, 0), Sb=col(b, 1), nb=col(b, 2))


def check_run(i, r):
    if not isinstance(r, Mapping):
        raise ValueError(f"run {i}: not a mapping")
    for key in ("task", "arm", "success", "cost"):
        if key not in r:
            raise ValueError(f"run {i}: missing field {key}")
    for key in ("task", "arm"):
        if not isinstance(r[key], str) or not r[key]:
            raise ValueError(f"run {i}: field {key} must be a non-empty string")
    if not isinstance(r["success"], (bool, np.bool_)):
        raise ValueError(f"run {i}: field success must be a bool")
    cost = r["cost"]
    message = f"run {i}: field cost must be a finite number above 0"
    if isinstance(cost, (bool, np.bool_)) or not isinstance(cost, numbers.Real):
        raise ValueError(message)
    try:
        finite = math.isfinite(cost)
    except OverflowError:
        finite = False
    if not finite or cost <= 0:
        raise ValueError(message)


def _log_ratio(ca, sa, cb, sb):
    return np.log((ca/sa)/(cb/sb))


def jackknife_values(Ca, Cb, Sa, Sb):
    """Leave-one-task-out log ratios, or None when any of them is undefined (method section 3)."""
    Ca, Cb, Sa, Sb = (np.asarray(v, dtype=float) for v in (Ca, Cb, Sa, Sb))
    with np.errstate(divide="ignore", invalid="ignore"):
        jc_a, jc_b, js_a, js_b = Ca.sum()-Ca, Cb.sum()-Cb, Sa.sum()-Sa, Sb.sum()-Sb
        if not ((js_a > 0) & (js_b > 0)).all():
            return None
        return _log_ratio(jc_a, js_a, jc_b, js_b)


def bca_acceleration(jack):
    """BCa acceleration from jackknife values; 0 when the denominator is 0 (method section 3)."""
    dev = jack.mean()-jack
    den = 6.0*float(np.sum(dev**2))**1.5
    return float(np.sum(dev**3)/den) if den != 0 else 0.0


def quantiles_with_infinities(ordered, levels):
    """numpy's linear quantile of sorted values that may hold +-inf. numpy returns nan when it interpolates
    across an infinity (inf - inf); such a quantile is +inf when its upper neighbour is +inf, -inf when its
    lower neighbour is -inf, and otherwise the lower neighbour."""
    ordered = np.asarray(ordered, dtype=float)
    levels = np.atleast_1d(np.asarray(levels, dtype=float))
    with np.errstate(invalid="ignore"):
        q = np.quantile(ordered, levels)
    h = levels*(len(ordered)-1)
    below, above = ordered[np.floor(h).astype(int)], ordered[np.ceil(h).astype(int)]
    repair = np.where(above == np.inf, np.inf, np.where(below == -np.inf, -np.inf, below))
    return np.where(np.isnan(q), repair, q)


def ratio_cps(Ca, Cb, Sa, Sb, B=1999, seed=None, rng=None, level=0.95):
    """Ratio of aggregate cost per success with a task-resampling BCa interval (method section 3).

    Ca, Cb, Sa, Sb: per-task cost sums and success counts for arms a and b.
    """
    Ca, Cb, Sa, Sb = (np.asarray(v, dtype=float) for v in (Ca, Cb, Sa, Sb))
    T = len(Ca)
    out = dict(defined=False, interval_defined=False, B=B, B_defined=None, seed=seed, tasks=T)
    if Sa.sum() == 0 or Sb.sum() == 0:
        out["reason"] = "an arm has zero successes in total"
        return out
    theta = float(_log_ratio(Ca.sum(), Sa.sum(), Cb.sum(), Sb.sum()))
    out.update(defined=True, theta=theta, ratio=math.exp(theta))
    if rng is None:
        rng = np.random.default_rng(seed)
    counts = rng.multinomial(T, np.full(T, 1.0/T), size=B)          # B by T
    cA, cB, sA, sB = counts @ Ca, counts @ Cb, counts @ Sa, counts @ Sb
    # A replicate with zero successes in one arm only has an infinite cost per success there: theta* is +inf
    # (arm a) or -inf (arm b) and stays in the ordering. Zero successes in both arms leaves theta* undefined.
    ok = (sA > 0) | (sB > 0)
    B_def = int(ok.sum())
    out["B_defined"] = B_def
    if B - B_def > 0.05*B:
        out["reason"] = "more than 5 per cent of replicates undefined"
        return out
    with np.errstate(divide="ignore", invalid="ignore"):
        boot = np.where(sA[ok] == 0, np.inf, np.where(sB[ok] == 0, -np.inf, _log_ratio(cA[ok], sA[ok], cB[ok], sB[ok])))
        jack = jackknife_values(Ca, Cb, Sa, Sb)
        if jack is None:
            out["reason"] = "a leave-one-task-out value is undefined"
            return out
    frac = (np.sum(boot < theta)+0.5*np.sum(boot == theta))/B_def
    if frac <= 0.0 or frac >= 1.0:
        out["reason"] = "bias correction is infinite"
        return out
    z0 = float(stats.norm.ppf(frac))
    acc = bca_acceleration(jack)
    zs = stats.norm.ppf([(1-level)/2, 1-(1-level)/2])
    num = z0+zs
    d = 1.0-acc*num
    if np.any(d <= 0):
        out["reason"] = "acceleration adjustment is degenerate"
        return out
    levels = stats.norm.cdf(z0+num/d)
    lo, hi = (float(v) for v in quantiles_with_infinities(np.sort(boot), levels))
    out.update(interval_defined=True, z0=z0, a=acc, interval=[lo, hi],
               ratio_interval=[math.exp(lo), math.exp(hi)], level=level)
    if T < 87:
        out["coverage_note"] = ("measured coverage of the nominal 95 per cent interval was about 0.90 at T = 12 "
                                "and 0.93 to 0.96 at 87 tasks (docs/METHOD.md, section 8); with fewer than 87 tasks "
                                "read this interval as roughly 90 per cent")
    return out


def passrate_diff(Sa, na, Sb, nb, margin=0.05, level=0.95):
    """Paired-by-task pass-rate difference with a t interval (method section 4)."""
    delta = np.asarray(Sa, dtype=float)/np.asarray(na, dtype=float) - np.asarray(Sb, dtype=float)/np.asarray(nb, dtype=float)
    T = len(delta)
    if T < 2:
        return dict(defined=False, reason="at least two tasks required", non_inferior=False)
    mean, sd = float(delta.mean()), float(delta.std(ddof=1))
    if sd <= 1e-12*max(1.0, abs(mean)):      # zero spread (up to float noise) is not zero uncertainty about the task population
        return dict(defined=False, reason="the per-task differences have zero spread, so the t interval is undefined",
                    mean=mean, sd=sd, df=T-1, margin=margin, non_inferior=False)
    crit = float(stats.t.ppf(1-(1-level)/2, T-1))
    se = sd/math.sqrt(T)
    lo, hi = mean-crit*se, mean+crit*se
    return dict(defined=True, mean=mean, sd=sd, df=T-1, interval=[lo, hi],
                margin=margin, non_inferior=bool(lo > -margin))


def trigger_rate(runs, arm, B=1999, seed=None):
    """Exposure rate of one arm: Clopper-Pearson on run counts (runs treated as independent) and a
    task-cluster percentile bootstrap that resamples tasks, so task-dependent triggering widens it."""
    flagged = [r for r in runs if r["arm"] == arm and "exposed" in r]
    if not flagged:
        raise ValueError("exposure (exposed) is not recorded for the assigned arm")
    k, n = int(sum(bool(r["exposed"]) for r in flagged)), len(flagged)
    per_task = defaultdict(lambda: [0, 0])
    for r in flagged:
        per_task[r["task"]][0] += bool(r["exposed"])
        per_task[r["task"]][1] += 1
    kt, nt = (np.array([v[i] for _, v in sorted(per_task.items())], dtype=float) for i in (0, 1))
    T = len(kt)
    draws = np.random.default_rng(seed).multinomial(T, np.full(T, 1.0/T), size=B)
    rates = (draws @ kt)/(draws @ nt)
    lo, hi = (float(v) for v in np.quantile(rates, [0.025, 0.975]))
    return dict(k=k, n=n, rate=k/n, interval=clopper_pearson(k, n),
                cluster_interval=[lo, hi], cluster_tasks=T, cluster_B=B, cluster_seed=seed)


def intention_to_treat(runs, assigned, comparator, forced=None, B=1999, seed=None, margin=0.05):
    """Intention-to-treat and forced-exposure effects side by side (method section 5).

    The two effects are never combined, and the intention-to-treat effect is never rescaled
    by the trigger rate.
    """
    t = tasks_from_runs(runs, assigned, comparator)
    out = dict(itt=dict(arm=assigned, versus=comparator,
                        ratio=ratio_cps(t["Ca"], t["Cb"], t["Sa"], t["Sb"], B=B, seed=seed),
                        pass_rate=passrate_diff(t["Sa"], t["na"], t["Sb"], t["nb"], margin)))
    if any("exposed" in r for r in runs if r["arm"] == assigned):
        out["trigger"] = trigger_rate(runs, assigned, B=B, seed=seed)
    if forced is not None:
        f = tasks_from_runs(runs, forced, comparator)
        out["forced"] = dict(arm=forced, versus=comparator,
                             ratio=ratio_cps(f["Ca"], f["Cb"], f["Sa"], f["Sb"], B=B, seed=seed),
                             pass_rate=passrate_diff(f["Sa"], f["na"], f["Sb"], f["nb"], margin))
    return out


# ---- data-generating process (method section 7)

KAPPA, RHO, TAU, SIGMA = 10.0, 0.5, 0.5, 0.5


def task_pass_rates(rng, T, p, kappa=KAPPA, rho=RHO, p_b=None):
    """Task pass rates around p (arm a) and p_b (arm b, default p) from one pair of normals."""
    q = p if p_b is None else p_b
    g = rng.standard_normal((T, 2))
    za = g[:, 0]
    zb = rho*g[:, 0]+math.sqrt(1.0-rho*rho)*g[:, 1]
    pa = stats.beta.ppf(stats.norm.cdf(za), p*kappa, (1-p)*kappa)
    pb = stats.beta.ppf(stats.norm.cdf(zb), q*kappa, (1-q)*kappa)
    return np.clip(pa, 0.0, 1.0), np.clip(pb, 0.0, 1.0)


def run_costs(rng, T, n, mean, tau=TAU, sigma=SIGMA, task_effect=None):
    """Costs of shape T by n with E[cost] = mean."""
    u = task_effect if task_effect is not None else rng.normal(0.0, tau, T)
    e = rng.normal(0.0, sigma, (T, n))
    return np.exp(math.log(mean)-(tau*tau+sigma*sigma)/2.0+u[:, None]+e)


def fail_weights(S, n, fail_factor):
    """T by n weights: 1 for the first S[t] runs of task t (its successes), fail_factor for the rest."""
    failed = np.arange(n)[None, :] >= np.asarray(S)[:, None]
    return np.where(failed, float(fail_factor), 1.0)


def simulate_dataset(rng, T, n, p, r, kappa=KAPPA, rho=RHO, tau=TAU, sigma=SIGMA, p_b=None, fail_factor=1.0):
    """One synthetic dataset. Draw order: pass-rate normals, successes a then b, task cost
    effects, run noise a then b. Returns the per-task sums the estimators need.

    p_b (default p) and fail_factor (default 1) follow docs/METHOD.md, section 7; the defaults
    leave every draw and every sum unchanged."""
    pa, pb = task_pass_rates(rng, T, p, kappa, rho, p_b)
    Sa = rng.binomial(n, pa).astype(float)
    Sb = rng.binomial(n, pb).astype(float)
    u = rng.normal(0.0, tau, T)
    ca = run_costs(rng, T, n, r, tau, sigma, u)
    cb = run_costs(rng, T, n, 1.0, tau, sigma, u)
    if fail_factor != 1.0:
        ca = ca*fail_weights(Sa, n, fail_factor)
        cb = cb*fail_weights(Sb, n, fail_factor)
    nn = np.full(T, float(n))
    return dict(Ca=ca.sum(axis=1), Cb=cb.sum(axis=1), Sa=Sa, Sb=Sb, na=nn, nb=nn.copy())


def decision(ds, B, rng, bar=0.90, margin=0.05):
    res = ratio_cps(ds["Ca"], ds["Cb"], ds["Sa"], ds["Sb"], B=B, rng=rng)
    if not res["interval_defined"]:
        return False
    pr = passrate_diff(ds["Sa"], ds["na"], ds["Sb"], ds["nb"], margin)
    return bool(res["ratio_interval"][1] < 1.00 and res["ratio"] <= bar and pr["defined"] and pr["non_inferior"])


def power(T, n, p, r, S=1000, B=1999, bar=0.90, margin=0.05, seed=0, stream=0):
    """Fraction of simulated datasets meeting the decision rule, with its Monte Carlo standard error."""
    rng = np.random.default_rng(np.random.SeedSequence([seed, stream]))
    wins = sum(decision(simulate_dataset(rng, T, n, p, r), B, rng, bar, margin) for _ in range(S))
    pw = wins/S
    return dict(power=pw, mc_se=math.sqrt(pw*(1-pw)/S), S=S, B=B, T=T, n=n, p=p, r=r, bar=bar, margin=margin, seed=seed)


MDE_RATIOS = [0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.65, 0.60, 0.55, 0.50]
TRIALS = [3, 5, 8, 10, 15, 20, 30]


def mde(T, n, p, S=1000, B=1999, bar=0.90, margin=0.05, seed=0, target=0.80, power_fn=None):
    """Largest true ratio (smallest effect) with power at least target, or None."""
    fn = power_fn or power
    table = []
    for i, r in enumerate(MDE_RATIOS):
        res = fn(T, n, p, r, S=S, B=B, bar=bar, margin=margin, seed=seed, stream=i)
        table.append(dict(r=r, power=res["power"], mc_se=res.get("mc_se")))
        if res["power"] >= target:
            return dict(mde_ratio=r, table=table)
    return dict(mde_ratio=None, table=table)


def runs_for_power(T, p, r, S=1000, B=1999, bar=0.90, margin=0.05, seed=0, target=0.80, power_fn=None):
    """Smallest trials per task with power at least target, or None."""
    fn = power_fn or power
    table = []
    for i, n in enumerate(TRIALS):
        res = fn(T, n, p, r, S=S, B=B, bar=bar, margin=margin, seed=seed, stream=i)
        table.append(dict(n=n, power=res["power"], mc_se=res.get("mc_se")))
        if res["power"] >= target:
            return dict(trials_per_task=n, table=table)
    return dict(trials_per_task=None, table=table)


# ---- coverage study (method section 8)

GRID_T, GRID_N, GRID_P, GRID_R = [12, 87], [3, 5, 10], [0.05, 0.5, 0.95], [1.0, 0.8]
COVERAGE_COLUMNS = ["T", "n", "p", "r", "R", "coverage", "mc_se", "undefined_fraction", "chunk_seed", "cell_index", "seconds"]


def grid():
    return [(T, n, p, r) for T in GRID_T for n in GRID_N for p in GRID_P for r in GRID_R]


def cell_rng(chunk_seed, index):
    return np.random.default_rng(np.random.SeedSequence([chunk_seed, index]))


def coverage_cell(index, R=1000, B=1999, chunk_seed=0, ratio_fn=None):
    T, n, p, r = grid()[index]
    fn = ratio_fn or ratio_cps
    rng = cell_rng(chunk_seed, index)
    truth = math.log(r)
    covered = undefined = 0
    start = time.perf_counter()
    for _ in range(R):
        ds = simulate_dataset(rng, T, n, p, r)
        res = fn(ds["Ca"], ds["Cb"], ds["Sa"], ds["Sb"], B=B, rng=rng)
        if not res["interval_defined"]:
            undefined += 1
        elif res["interval"][0] <= truth <= res["interval"][1]:
            covered += 1
    seconds = time.perf_counter()-start
    c = covered/R
    return dict(T=T, n=n, p=p, r=r, R=R, coverage=c, mc_se=math.sqrt(c*(1-c)/R),
                undefined_fraction=undefined/R, chunk_seed=chunk_seed, cell_index=index, seconds=round(seconds, 3))


# ---- coverage grid U (method section 8)

GRID_U_T, GRID_U_N, GRID_U_P, GRID_U_F, GRID_U_R = [12, 87], [3, 5, 10], [(0.6, 0.5), (0.5, 0.6)], [1.0, 2.0], [1.0, 0.8]
COVERAGE_U_COLUMNS = ["T", "n", "pa", "pb", "f", "r", "truth", "R", "coverage", "mc_se", "undefined_fraction",
                      "chunk_seed", "cell_index", "seconds"]


def grid_u():
    return [(T, n, pa, pb, f, r) for T in GRID_U_T for n in GRID_U_N for (pa, pb) in GRID_U_P
            for f in GRID_U_F for r in GRID_U_R]


def true_theta(pa, pb, f, r):
    """Population log ratio of cost per success under the extended process of method section 7."""
    return math.log(r)+math.log((pa+f*(1-pa))/pa)-math.log((pb+f*(1-pb))/pb)


def coverage_cell_u(index, R=1000, B=1999, chunk_seed=0, ratio_fn=None):
    T, n, pa, pb, f, r = grid_u()[index]
    fn = ratio_fn or ratio_cps
    rng = cell_rng(chunk_seed, index)
    truth = true_theta(pa, pb, f, r)
    covered = undefined = 0
    start = time.perf_counter()
    for _ in range(R):
        ds = cell_dataset("U", index, rng)
        res = fn(ds["Ca"], ds["Cb"], ds["Sa"], ds["Sb"], B=B, rng=rng)
        if not res["interval_defined"]:
            undefined += 1
        elif res["interval"][0] <= truth <= res["interval"][1]:
            covered += 1
    seconds = time.perf_counter()-start
    c = covered/R
    return dict(T=T, n=n, pa=pa, pb=pb, f=f, r=r, truth=round(truth, 12), R=R, coverage=c, mc_se=math.sqrt(c*(1-c)/R),
                undefined_fraction=undefined/R, chunk_seed=chunk_seed, cell_index=index, seconds=round(seconds, 3))


GRIDS = {"main": (grid, COVERAGE_COLUMNS, coverage_cell), "U": (grid_u, COVERAGE_U_COLUMNS, coverage_cell_u)}


def rows_to_csv(rows, columns=None):
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=columns or COVERAGE_COLUMNS, lineterminator="\n")
    w.writeheader()
    for row in rows:
        w.writerow(row)
    return buf.getvalue()


def merge_csv_texts(texts, columns=None):
    columns = columns or COVERAGE_COLUMNS
    rows = []
    for text in texts:
        reader = csv.DictReader(io.StringIO(text, newline=""))
        if reader.fieldnames != columns:
            raise ValueError("unexpected coverage columns")
        rows.extend(reader)
    seen = set()
    for row in rows:
        key = int(row["cell_index"])
        if key in seen:
            raise ValueError(f"cell {key} appears in more than one chunk")
        seen.add(key)
    rows.sort(key=lambda row: int(row["cell_index"]))
    return rows_to_csv(rows, columns)


def parse_cells(text, size=None):
    if "-" in text:
        lo, hi = (int(v) for v in text.split("-"))
        cells = list(range(lo, hi+1))
    else:
        cells = [int(v) for v in text.split(",") if v != ""]
    size = len(grid()) if size is None else size
    if not cells or any(not 0 <= i < size for i in cells):
        raise ValueError(f"cell indices must lie in 0..{size-1}")
    return cells


def _clean(obj):
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if isinstance(obj, (np.floating, float)):
        return None if not math.isfinite(obj) else float(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    return obj


def _dump(obj):
    print(json.dumps(_clean(obj), indent=2, sort_keys=True, allow_nan=False))


def cmd_ratio(a):
    runs = json.loads(Path(a.runs).read_text(encoding="utf-8"))
    _dump(intention_to_treat(runs, a.a, a.b, forced=a.forced, B=a.B, seed=a.seed, margin=a.margin))


def cmd_power(a):
    common = dict(S=a.S, B=a.B, bar=a.bar, margin=a.margin, seed=a.seed)
    if a.what == "power":
        _dump(power(a.T, a.n, a.p, a.r, **common))
    elif a.what == "mde":
        _dump(mde(a.T, a.n, a.p, **common))
    else:
        _dump(runs_for_power(a.T, a.p, a.r, **common))


def cell_dataset(grid_name, index, rng):
    """One synthetic dataset of a cell of the named grid, drawn exactly as its coverage cell draws it."""
    if grid_name == "U":
        T, n, pa, pb, f, r = grid_u()[index]
        return simulate_dataset(rng, T, n, pa, r, p_b=pb, fail_factor=f)
    T, n, p, r = grid()[index]
    return simulate_dataset(rng, T, n, p, r)


def cmd_timing(a):
    cells_of = GRIDS[a.grid][0]
    for i in parse_cells(a.cells, len(cells_of())):
        rng = cell_rng(a.seed, i)
        start = time.perf_counter()
        for _ in range(a.R):
            ds = cell_dataset(a.grid, i, rng)
            ratio_cps(ds["Ca"], ds["Cb"], ds["Sa"], ds["Sb"], B=a.B, rng=rng)
        per = (time.perf_counter()-start)/a.R
        print(f"cell {i} {a.grid} {cells_of()[i]}: {per:.4f} seconds per dataset")


def cmd_coverage(a):
    cells_of, columns, cell_fn = GRIDS[a.grid]
    rows = []
    for i in parse_cells(a.cells, len(cells_of())):
        row = cell_fn(i, a.R, a.B, a.seed)
        rows.append(row)
        print(f"cell {i}: coverage {row['coverage']:.4f}, undefined {row['undefined_fraction']:.4f}, {row['seconds']} s")
    Path(a.out).write_text(rows_to_csv(rows, columns), encoding="utf-8", newline="\n")


def cmd_merge(a):
    texts = [Path(p).read_text(encoding="utf-8") for p in a.chunks]
    Path(a.out).write_text(merge_csv_texts(texts, GRIDS[a.grid][1]), encoding="utf-8", newline="\n")


def build_parser():
    p = argparse.ArgumentParser(prog="skill-eval-stats")
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("analyse")
    s.add_argument("logs", type=Path)
    s.add_argument("prereg", type=Path)
    s.add_argument("--json", type=Path, required=True)
    s.add_argument("--stage", choices=["pilot", "s3", "final"], default="final")
    s.add_argument("--config", type=Path)
    s.set_defaults(func=cmd_analyse)
    s = sub.add_parser("ratio")
    s.add_argument("runs", type=Path)
    s.add_argument("--a", required=True)
    s.add_argument("--b", required=True)
    s.add_argument("--forced")
    s.add_argument("--B", type=int, default=1999)
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--margin", type=float, default=0.05)
    s.set_defaults(func=cmd_ratio)
    s = sub.add_parser("power")
    s.add_argument("--what", choices=["power", "mde", "runs"], default="power")
    s.add_argument("--T", type=int, required=True)
    s.add_argument("--n", type=int, default=5)
    s.add_argument("--p", type=float, required=True)
    s.add_argument("--r", type=float, default=0.8)
    s.add_argument("--S", type=int, default=1000)
    s.add_argument("--B", type=int, default=1999)
    s.add_argument("--bar", type=float, default=0.90)
    s.add_argument("--margin", type=float, default=0.05)
    s.add_argument("--seed", type=int, default=0)
    s.set_defaults(func=cmd_power)
    s = sub.add_parser("timing")
    s.add_argument("--cells", required=True)
    s.add_argument("--R", type=int, required=True)
    s.add_argument("--B", type=int, default=1999)
    s.add_argument("--seed", type=int, required=True)
    s.add_argument("--grid", choices=sorted(GRIDS), default="main")
    s.set_defaults(func=cmd_timing)
    s = sub.add_parser("coverage")
    s.add_argument("--cells", required=True)
    s.add_argument("--R", type=int, default=1000)
    s.add_argument("--B", type=int, default=1999)
    s.add_argument("--seed", type=int, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--grid", choices=sorted(GRIDS), default="main")
    s.set_defaults(func=cmd_coverage)
    s = sub.add_parser("merge")
    s.add_argument("chunks", nargs="+", type=Path)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--grid", choices=sorted(GRIDS), default="main")
    s.set_defaults(func=cmd_merge)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
