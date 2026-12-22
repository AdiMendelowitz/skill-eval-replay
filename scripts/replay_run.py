"""Parts A to E, J, the section 6 figures and checks, and the section 11 checks of docs/PREREG.md.

  uv run python -m scripts.replay_run                 writes expected/replay-core.json and .csv
  uv run python -m scripts.replay_run --time-a        times one setup on all cells of part A and prints the projection
"""
import os
for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")          # one thread per worker process

import argparse
import hashlib
import json
import math
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import scipy
from scipy import stats

from replay import draws, planning, rules

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"data"/"s2-rows-primary.jsonl.gz"
CODE_PATHS = ["replay", "scripts/replay_run.py", "tools/s2_reanalysis.py", "data/s2-rows-primary.jsonl.gz",
              "docs/PREREG.md", "pyproject.toml", "uv.lock"]
SPREADS = ("low", "central", "high")
# (part, spread, lift)
SCENARIOS = [("A", None, 0.0), ("AA", None, 0.0)] + [("B", s, 0.0) for s in SPREADS] \
    + [("D", "none", 0.10), ("D", "central", 0.10), ("D", "none", 0.20)] + [("D", s, 0.20) for s in SPREADS]
HEADLINE = ((3, 3), (9, 1))
J_CHOICE = ((9, 1), (18, 1), (6, 3))
J_TEST = ((9, 1), (6, 3))
J_LEFT_OUT = {"j1_paired_t": "paired_t", "j2_sign_flip": "harness", "j3_sign_test": None}
VERDICTS = (("helps", rules.HELPS), ("harms", rules.HARMS), ("nothing", rules.NOTHING), ("no_gain", rules.NO_GAIN))
C_MAX_TASKS = 10
REFERENCE_BOOTSTRAPS = 2000
PERMUTATIONS = 99999
BH_LEVEL = 0.10
CHECK_EVALS = 10000
EVALSTATS_MIN_TASKS = 15


def name_of(part, spread, lift):
    return part if part in ("A", "AA") else f"{part}|{spread}|{lift:.2f}"


def speaking(names, T, k):
    return {n: rule for n, rule in names.items() if rules.can_speak(n, T, k)}


def score(w, wo, names, lift=0.0):
    """rule -> counts of each verdict; with a planted lift also the sum of |estimate| over evals with a verdict."""
    k = w.shape[2]
    estimate = (w.sum(axis=(1, 2), dtype=np.int64)-wo.sum(axis=(1, 2), dtype=np.int64))/(w.shape[1]*k)
    out = {}
    for name, rule in speaking(names, w.shape[1], k).items():
        code = rule(w, wo)
        counts = {label: int((code == value).sum()) for label, value in VERDICTS}
        if lift:
            counts["abs_estimate"] = float(np.abs(estimate[(code == rules.HELPS) | (code == rules.HARMS)]).sum())
        out[name] = counts
    return out


def effect_figures(e, p):
    """One setup's realised effects: mean, spread and correlation with p_t (None where either does not vary)."""
    e = np.asarray(e, float).ravel()
    p = np.broadcast_to(p, (e.size//len(p), len(p))).ravel()
    sd_e, sd_p = float(e.std()), float(p.std())
    corr = float(np.mean((e-e.mean())*(p-p.mean()))/(sd_e*sd_p)) if min(sd_e, sd_p) > 1e-6 else None
    return [float(e.mean()), sd_e, corr]


def evals_for(pool, part, spread, lift, spreads, T, k, evals, seed_part=None):
    """The evals of one scenario and cell as (w, wo, effects). Part F calls this too, so it scores the same evals."""
    cell = draws.cell_number(T, k)
    if part == "A":
        w, wo, _, _ = draws.placebo(draws.rng("A", pool.number, cell), pool, evals, T, k)
        return w, wo, None
    if part == "AA":
        w, wo = draws.aa(draws.rng("A", pool.number, cell, draws.SPREAD["none"]), pool, evals, T)
        return w, wo, None
    s = 0.0 if spread == "none" else spreads[spread]
    gen = draws.rng(seed_part or part, pool.number, cell, draws.SPREAD[spread], draws.LIFT[lift])
    w, wo, _, e = draws.placebo(gen, pool, evals, T, k, spread=s, lift=lift)
    return w, wo, e


def scenario_cell(pool, part, spread, lift, spreads, T, k, names, evals, seed_part=None):
    w, wo, e = evals_for(pool, part, spread, lift, spreads, T, k, evals, seed_part)
    out = dict(rules=score(w, wo, names, lift))
    if e is not None:
        out["effects"] = effect_figures(e, pool.p)
    return out


def core(pool, spreads, evals, cells, scenarios):
    out = {}
    for part, spread, lift in scenarios:
        if lift and not draws.reachable(pool.p, lift):
            continue
        for T, k in cells:
            if T > len(pool) or (part == "AA" and k != 1):
                continue
            out[f"{name_of(part, spread, lift)}|{T}x{k}"] = scenario_cell(
                pool, part, spread, lift, spreads, T, k, rules.RULES, evals)
    return out


def real_labels(pool, evals, cells):
    """Part C on one fixed half, the other half as reference, and the k = 1 flip rate of section 7."""
    gen = draws.rng("C", pool.number)
    half, reference = draws.halves(pool, gen)
    d = reference.k1/reference.n1-reference.k0/reference.n0
    low, high = np.quantile(d[gen.integers(0, len(d), (REFERENCE_BOOTSTRAPS, len(d)))].mean(axis=1), [0.025, 0.975])
    sign = 1 if low > 0 else -1 if high < 0 else 0
    out = dict(reference=dict(mean=float(d.mean()), interval=[float(low), float(high)], sign=sign, tasks=len(d)), cells={})
    for T, k in cells:
        if T > C_MAX_TASKS or T > len(half):
            continue
        cell = draws.cell_number(T, k)
        w, wo, _ = draws.real(draws.rng("C", pool.number, cell), half, evals, T, k)
        entry = dict(rules=score(w, wo, rules.RULES))
        if k == 1:
            fgen = draws.rng("C", pool.number, cell, draws.SPREAD["none"])
            tasks = draws.draw_tasks(fgen, evals, len(half), T)
            a = draws.draw_trials(fgen, half.k1[tasks], half.n1[tasks], 2)
            b = draws.draw_trials(fgen, half.k0[tasks], half.n0[tasks], 2)
            entry["flips"] = {n: int((rule(a[..., :1], b[..., :1]) != rule(a[..., 1:], b[..., 1:])).sum())
                              for n, rule in speaking(rules.RULES, T, 1).items()}
        out["cells"][f"{T}x{k}"] = entry
    return out


def j_halves(pool, spreads, evals):
    """Part J: candidates on the first half, candidates and existing rules on the second."""
    half = draws.halves(pool, draws.rng("J", pool.number))
    out = {}
    for label, part_pool, cells, names in (("choice", half[0], J_CHOICE, rules.J_CANDIDATES),
                                           ("test", half[1], J_TEST, {**rules.J_CANDIDATES, **rules.RULES})):
        for part, lift in (("B", 0.0), ("D", 0.20)):
            if not draws.reachable(part_pool.p, 0.20):
                continue
            for T, k in cells:
                if T <= len(part_pool):
                    out[f"{label}|{part}|{T}x{k}"] = scenario_cell(part_pool, part, "central", lift, spreads, T, k,
                                                                    names, evals, seed_part="J")
    return out


def one_setup(job):
    pool, evals, cells = job
    figures = planning.figures(pool)
    spreads = figures["spread"]
    exact = pool.subset((pool.n0 == 3) & (pool.n1 == 3))
    headline = [c for c in HEADLINE if c in cells]
    return dict(name=pool.name, tasks=len(pool), planning=figures,
                unreachable=[lift for lift in (0.10, 0.20) if not draws.reachable(pool.p, lift)],
                pool_check=planning.pool_check(pool, CHECK_EVALS if evals >= CHECK_EVALS else evals),
                core=core(pool, spreads, evals, cells, SCENARIOS),
                exact3=core(exact, spreads, evals, headline,
                            [s for s in SCENARIOS if s[0] == "B" or (s[0] == "D" and s[2] == 0.20 and s[1] != "none")]),
                c=real_labels(pool, evals, cells), j=j_halves(pool, spreads, evals))


def saved_setup(args):
    """one_setup, kept on disk so that a stopped run resumes at the setups it had not finished. The file is reused
    only under the same stamp (header, cells, roster rule), and each output path has its own folder."""
    job, path, stamp = args
    path = Path(path)
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved["stamp"] == stamp:
            return saved["setup"]
    setup = json.loads(json.dumps(one_setup(job)))          # the same types as after a reload
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(dict(stamp=stamp, setup=setup)), encoding="utf-8")
    temporary.replace(path)
    return setup


# ---------------------------------------------------------------- part E
def harm_per_task(pools, gen):
    strata = {}
    for pool in pools:
        for i, task in enumerate(pool.tasks):
            strata.setdefault(task, []).append((int(pool.k1[i]), int(pool.n1[i]), int(pool.k0[i]), int(pool.n0[i])))
    rows = []
    for task in sorted(strata):
        total, smallest, observed = np.zeros(PERMUTATIONS, np.int64), 1.0, 0
        for k1, n1, k0, n0 in strata[task]:
            K, N = k1+k0, n1+n0
            total += gen.hypergeometric(K, N-K, n1, PERMUTATIONS)
            smallest *= float(stats.hypergeom.pmf(max(0, K-n0), N, K, n1))
            observed += k1
        difference = sum(s[0] for s in strata[task])/sum(s[1] for s in strata[task]) \
            - sum(s[2] for s in strata[task])/sum(s[3] for s in strata[task])
        rows.append(dict(task=task, setups=len(strata[task]), difference=difference,
                         p=(1+int((total <= observed).sum()))/(PERMUTATIONS+1),
                         smallest_p=max(smallest, 1/(PERMUTATIONS+1))))
    ordered = sorted(r["p"] for r in rows)
    cut = max([p for i, p in enumerate(ordered, 1) if p <= BH_LEVEL*i/len(ordered)], default=0.0)
    for r in rows:
        r["harm"] = r["p"] <= cut
    return rows


# ---------------------------------------------------------------- roster means
def roster_mean(counts, evals):
    """counts: per-setup event counts. Mean rate with its 95% Monte Carlo interval."""
    p = np.asarray(counts, float)/evals
    mean, se = float(p.mean()), math.sqrt(float((p*(1-p)).sum())/evals)/len(p)
    return mean, mean-1.959963984540054*se, mean+1.959963984540054*se


def decide(false_x, false_y, correct_x, correct_y, name_x="3x3", name_y="9x1"):
    """Section 8. Each argument is (mean rate, Monte Carlo variance of that mean)."""
    def better(a, b):                 # a exceeds b by more than 1 point over the whole interval of the difference
        return a[0]-b[0]-1.959963984540054*math.sqrt(a[1]+b[1]) > 0.01

    fewer_false = {name_x: better(false_y, false_x), name_y: better(false_x, false_y)}
    more_correct = {name_x: better(correct_x, correct_y), name_y: better(correct_y, correct_x)}
    values = {name_x: (false_x[0], correct_x[0]), name_y: (false_y[0], correct_y[0])}
    for this, other in ((name_x, name_y), (name_y, name_x)):
        false_not_worse = values[this][0] <= values[other][0]+0.01
        correct_not_worse = values[this][1] >= values[other][1]-0.01
        if (fewer_false[this] and correct_not_worse) or (more_correct[this] and false_not_worse):
            return dict(rule=1, recommend=this)
    for this, other in ((name_x, name_y), (name_y, name_x)):
        if fewer_false[this] and more_correct[other]:
            gain, loss = values[other][0]-values[this][0], values[other][1]-values[this][1]
            return dict(rule=2, recommend=this if gain >= loss else None)
    return dict(rule=3, recommend=None)


def headline(setups, key, evals):
    """The section 8 decision at each spread, from per-setup counts of the SkillCheck rule."""
    out = {}
    for spread in SPREADS:
        b, d = f"B|{spread}|0.00", f"D|{spread}|0.20"
        usable = [s for s in setups if all(f"{x}|{T}x{k}" in s[key] for x in (b, d) for T, k in HEADLINE)]
        if not usable:
            out[spread] = dict(setups=0)
            continue
        rates = {}
        for label, scenario, fields in (("false", b, ("helps", "harms")), ("correct", d, ("helps",))):
            for T, k in HEADLINE:
                counts = [sum(s[key][f"{scenario}|{T}x{k}"]["rules"]["skillcheck"][f] for f in fields) for s in usable]
                mean, low, high = roster_mean(counts, evals)
                rates[label, f"{T}x{k}"] = (mean, ((high-low)/2/1.959963984540054)**2, low, high)
        decision = decide(rates["false", "3x3"], rates["false", "9x1"], rates["correct", "3x3"], rates["correct", "9x1"])
        out[spread] = dict(decision, setups=len(usable), rates={f"{a} {b}": [v[0], v[2], v[3]]
                                                               for (a, b), v in rates.items()})
    decisions = [(v.get("rule"), v.get("recommend")) for v in out.values()]
    out["spread_dependent"] = len({r for _, r in decisions}) > 1
    return out


def evalstats_status(T):
    """The core run does not score evalstats; part F does, in its own environment."""
    return "cannot speak" if T < EVALSTATS_MIN_TASKS else "see part F"


def summarise(setups, key, evals):
    """scenario|cell -> rule -> roster mean rates, or "cannot speak"."""
    out = {}
    for name in sorted({n for s in setups for n in s[key]}):
        have = [s for s in setups if name in s[key]]
        T, k = (int(x) for x in name.rsplit("|", 1)[1].split("x"))
        lift = float(name.split("|")[2]) if name.startswith("D") else 0.0
        entry = dict(setups=len(have), rules={})
        for rule in rules.RULES:
            if not rules.can_speak(rule, T, k):
                entry["rules"][rule] = "cannot speak"
                continue
            counts = [s[key][name]["rules"][rule] for s in have]
            row = {}
            for label in ("helps", "harms", "nothing"):
                row[label], row[label+"_low"], row[label+"_high"] = roster_mean([c[label] for c in counts], evals)
            if lift:
                verdicts = [(c["helps"]+c["harms"], c) for c in counts if c["helps"]+c["harms"]]
                row["verdict_setups"] = len(verdicts)       # behind wrong_sign and exaggeration
                if verdicts:
                    row["wrong_sign"] = float(np.mean([c["harms"]/n for n, c in verdicts]))
                    row["exaggeration"] = float(np.mean([c["abs_estimate"]/n/lift for n, c in verdicts]))
            entry["rules"][rule] = row
        entry["rules"]["evalstats"] = evalstats_status(T)
        if "effects" in have[0][key][name]:
            means, spreads, correlations = zip(*(s[key][name]["effects"] for s in have))
            defined = [c for c in correlations if c is not None]
            entry["effects"] = dict(mean=float(np.mean(means)), spread=float(np.mean(spreads)),
                                    correlation_with_p=float(np.mean(defined)) if defined else None,
                                    correlation_setups=len(defined))
        out[name] = entry
    return out


def summarise_c(setups, evals):
    out = {}
    for cell in sorted({c for s in setups for c in s["c"]["cells"]}):
        T, k = (int(x) for x in cell.split("x"))
        have = [s for s in setups if cell in s["c"]["cells"]]
        resolved = [s for s in have if s["c"]["reference"]["sign"]]
        entry = dict(setups=len(have), resolved=len(resolved), rules={})
        for rule in rules.RULES:
            if not rules.can_speak(rule, T, k):
                entry["rules"][rule] = "cannot speak"
                continue
            row = {}
            for label in ("helps", "harms", "nothing"):
                row[label] = roster_mean([s["c"]["cells"][cell]["rules"][rule][label] for s in have], evals)[0]
            if resolved:
                row["sign_disagreement"] = roster_mean(
                    [s["c"]["cells"][cell]["rules"][rule]["harms" if s["c"]["reference"]["sign"] > 0 else "helps"]
                     for s in resolved], evals)[0]
            if k == 1:
                row["flip_rate"] = roster_mean([s["c"]["cells"][cell]["flips"][rule] for s in have], evals)[0]
            entry["rules"][rule] = row
        entry["rules"]["evalstats"] = evalstats_status(T)
        out[cell] = entry
    return out


def summarise_j(setups, evals):
    have = [s for s in setups if s["j"]]
    if not have:
        return dict(setups=0)

    def rate(half, part, cell, rule, fields):
        T, k = cell
        if not rules.can_speak(rule, T, k):
            return None
        key = f"{half}|{part}|{T}x{k}"
        usable = [s for s in have if key in s["j"]]
        return roster_mean([sum(s["j"][key]["rules"][rule][f] for f in fields) for s in usable], evals)[0]

    def table(half, cells, names):
        return {n: {f"{T}x{k}": dict(false=rate(half, "B", (T, k), n, ("helps", "harms")),
                                     correct=rate(half, "D", (T, k), n, ("helps",)),
                                     no_gain_false=rate(half, "D", (T, k), n, ("no_gain",)))
                    for T, k in cells} for n in names}

    choice = table("choice", J_CHOICE, rules.J_CANDIDATES)
    qualified = {}
    for name, cells in choice.items():
        if all((c["false"] or 0.0) <= 0.05 for c in cells.values()):
            qualified[name] = float(np.mean([c["correct"] or 0.0 for c in cells.values()]))
    chosen = max(sorted(qualified), key=lambda n: qualified[n]) if qualified else None
    test = table("test", J_TEST, [*rules.J_CANDIDATES, *rules.RULES])
    beats = {}
    if chosen:
        for name in rules.RULES:
            if name == J_LEFT_OUT[chosen]:
                continue
            pairs = [(test[chosen][f"{T}x{k}"], test[name][f"{T}x{k}"]) for T, k in J_TEST]
            if any(b["correct"] is None for _, b in pairs):
                beats[name] = "cannot speak"
                continue
            beats[name] = all((a["correct"] or 0.0)-b["correct"] >= 0.01 and (a["false"] or 0.0)-b["false"] <= 0.01
                              for a, b in pairs)
        beats["evalstats"] = "cannot speak"                  # both test sizes are below its 15 tasks
    return dict(setups=len(have), choice=choice, qualified=qualified, chosen=chosen, test=test, beats=beats)


# ---------------------------------------------------------------- output
def fixed(x):
    """Floats as fixed six-decimal strings, so two machines write the same bytes."""
    if isinstance(x, dict):
        return {k: fixed(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [fixed(v) for v in x]
    if isinstance(x, (bool, np.bool_)) or x is None:
        return None if x is None else bool(x)
    if isinstance(x, (float, np.floating)):
        return f"{round(float(x), 6)+0.0:.6f}"          # never "-0.000000" on one machine only
    return int(x) if isinstance(x, np.integer) else x


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()


def header(data, evals):
    md5 = lambda path: hashlib.md5(Path(path).read_bytes()).hexdigest()
    return dict(input_md5=md5(data), prereg_md5=md5(ROOT/"docs"/"PREREG.md"),
                commit=git("log", "-1", "--format=%H", "--", *CODE_PATHS), evals=evals,
                numpy=np.__version__, scipy=scipy.__version__)


def csv_text(head, summary):
    columns = ["helps", "helps_low", "helps_high", "harms", "harms_low", "harms_high", "nothing", "nothing_low",
               "nothing_high", "wrong_sign", "exaggeration", "verdict_setups", "sign_disagreement", "flip_rate"]
    lines = [f"# {k}: {head[k]}" for k in sorted(head)]
    lines.append(",".join(["analysis", "scenario", "cell", "setups", "rule", "status", *columns]))
    for analysis in ("main", "one_setup_per_model", "exact_three_trials", "real_labels"):
        for name, entry in sorted(summary[analysis].items()):
            scenario, cell = name.rsplit("|", 1) if "|" in name else ("C", name)
            for rule, row in sorted(entry["rules"].items()):
                status = row if isinstance(row, str) else "ok"
                values = [str(fixed(row[c])) if status == "ok" and c in row else "" for c in columns]
                lines.append(",".join([analysis, scenario.replace("|", " "), cell, str(entry["setups"]), rule, status,
                                       *values]))
    return "\n".join(lines)+"\n"


def run(data, out, evals, workers, min_tasks=draws.MIN_TASKS, cells=draws.CELLS):
    head = header(data, evals)
    table = draws.task_table(data)
    pools = draws.roster(table, min_tasks=min_tasks)
    every_setup = draws.roster(table, min_tasks=1, min_trials=1)    # part E: all trials, in every setup
    folder = ROOT/"out"/"parts"/hashlib.sha256(str(Path(out).resolve()).encode()).hexdigest()[:12]
    stamp = dict(head, cells=[list(c) for c in cells], min_tasks=min_tasks)
    jobs = [((pool, evals, list(cells)), str(folder/f"{pool.number:02d}.json"), stamp) for pool in pools]
    if workers > 1:
        with ProcessPoolExecutor(workers) as executor:
            setups = list(executor.map(saved_setup, jobs))
    else:
        setups = [saved_setup(j) for j in jobs]
    seen, per_model = set(), []
    for s in setups:                                   # already in name order
        model = s["name"].split("|")[1]
        if model not in seen:
            seen.add(model)
            per_model.append(s)
    checks_ok = all(abs(r["ratio"]-1) <= 0.10 for s in setups for r in s["pool_check"]["rows"])
    summary = dict(
        main=summarise(setups, "core", evals), one_setup_per_model=summarise(per_model, "core", evals),
        exact_three_trials=summarise(setups, "exact3", evals), real_labels=summarise_c(setups, evals),
        headline={"main": headline(setups, "core", evals),
                  "one_setup_per_model": headline(per_model, "core", evals),
                  "exact_three_trials": headline(setups, "exact3", evals)},
        part_j=summarise_j(setups, evals), part_e=dict(
            all_setups=dict(setups=len(every_setup), tasks=harm_per_task(every_setup, draws.rng("E"))),
            study_setups=dict(setups=len(pools), tasks=harm_per_task(pools, draws.rng("E", 0, 1)))),
        planning_check=dict(passed=checks_ok,
                            worst_ratio_gap=max((abs(r["ratio"]-1) for s in setups for r in s["pool_check"]["rows"]),
                                                default=0.0)))
    prefix = Path(out)
    prefix.parent.mkdir(parents=True, exist_ok=True)
    document = dict(header=head, roster=[s["name"] for s in setups], summary=fixed(summary), setups=fixed(setups))
    Path(f"{prefix}.json").write_text(json.dumps(document, sort_keys=True, separators=(",", ":"))+"\n",
                                      encoding="utf-8", newline="\n")
    Path(f"{prefix}.csv").write_text(csv_text(head, summary), encoding="utf-8", newline="\n")
    return summary


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--data", default=str(DATA))
    p.add_argument("--out", default=str(ROOT/"expected"/"replay-core"))
    p.add_argument("--evals", type=int, default=10000)
    p.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2)//2))
    p.add_argument("--time-a", action="store_true")
    a = p.parse_args(argv)
    if git("status", "--porcelain", "--", *CODE_PATHS):
        print("uncommitted changes in the code or input paths: commit before a run")
        return 2
    if a.time_a:
        pools = draws.roster(draws.task_table(a.data))
        start = time.time()
        for T, k in draws.CELLS:
            scenario_cell(pools[0], "A", None, 0.0, None, T, k, rules.RULES, a.evals)
        seconds = time.time()-start
        total = seconds*len(pools)*len(SCENARIOS)
        print(f"setups {len(pools)}; one setup, all cells of part A: {seconds:.0f} s; "
              f"projected, all scenarios in one process: {total/60:.0f} min; with {a.workers} workers: "
              f"{total/60/a.workers:.0f} min")
        return 0
    start = time.time()
    run(a.data, a.out, a.evals, a.workers)
    for suffix in (".json", ".csv"):
        print(hashlib.sha256(Path(a.out+suffix).read_bytes()).hexdigest(), a.out+suffix)
    print(f"{time.time()-start:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
