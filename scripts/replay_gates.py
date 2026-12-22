"""The four gates of docs/PREREG.md section 9. One PASS or FAIL line each; exit 0 only when all pass.

  uv run python -m scripts.replay_gates
"""
import itertools
import math
import sys

import numpy as np
from scipy import stats

from replay import checks, rules

PUBLISHED = {(3, 3): (7.56, 9.80, 12.76, 18.72), (10, 1): (6.48, 6.84, 6.84, 6.28)}
SPREADS = (0.0, 0.15, 0.30, 0.50)


# ---------------------------------------------------------------- gate 1
def simulation_generator(seed):
    state = [seed & 0xFFFFFFFF]

    def draw():
        state[0] = (state[0]*1664525+1013904223) & 0xFFFFFFFF
        return state[0]/2**32
    return draw


def gaussian(draw, sd):
    u1, u2 = draw(), draw()
    while u1 == 0:
        u1 = draw()
    return math.sqrt(-2.0*math.log(u1))*math.cos(2.0*math.pi*u2)*sd


def simulated_data(tasks, trials, sd, reps, seed=42):
    """The script's own generator and order of draws: per task the effect, then per trial with and without."""
    draw = simulation_generator(seed)
    w, wo = np.zeros((reps, tasks, trials), np.int8), np.zeros((reps, tasks, trials), np.int8)
    for r in range(reps):
        for t in range(tasks):
            delta = 0 if sd == 0 else gaussian(draw, sd)
            p_with, p_without = max(0, min(1, 0.5+delta/2)), max(0, min(1, 0.5-delta/2))
            for k in range(trials):
                w[r, t, k] = draw() < p_with
                wo[r, t, k] = draw() < p_without
    return w, wo


def gate1(reps=2500):
    notes, ok = [], True
    for (tasks, trials), published in PUBLISHED.items():
        n = tasks*trials
        index = [rules.lcg_indices(n, 1000, (r*10007+1337) & 0xFFFFFFFF) for r in range(reps)]
        matrices = [rules.index_counts(i, n) for i in index]
        got = []
        for sd, want in zip(SPREADS, published):
            w, wo = simulated_data(tasks, trials, sd, reps)
            verdicts = 0
            for r in range(reps):
                lo, hi = rules.skillcheck_bounds(w[r:r+1], wo[r:r+1], matrix=matrices[r])
                verdicts += int(lo[0] >= rules.HALF_CENT or hi[0] <= -rules.HALF_CENT)
            rate = round(100*verdicts/reps, 2)
            got.append(rate)
            ok &= abs(rate-want) <= (1e-9 if sd == 0 else 0.08+1e-9)
        notes.append(f"{tasks}x{trials} " + "/".join(f"{x:.2f}" for x in got))
    return ok, "; ".join(notes)


# ---------------------------------------------------------------- gate 2
def gate2():
    f = checks.load("issue952.json")
    matched, ambiguous, missed = 0, [], []
    for row in f["rows"]:
        for run in ("A", "B"):
            r = row[run]
            marks = set()
            for a in range(r["wins"]+1):            # wins scored 1.0, the rest 0.4
                for b in range(r["losses"]+1):      # losses scored -1.0, the rest -0.4
                    scores = [1.0]*a+[0.4]*(r["wins"]-a)+[0.0]*r["ties"]+[-0.4]*(r["losses"]-b)+[-1.0]*b
                    mean, low, _ = rules.mean_with_ci(scores)
                    if abs(100*mean-r["mean_pct"]) <= 0.05+1e-9:
                        marks.add(mean > 0 and low > 0)
            name = f"{row['skill']} {run}"
            if r["passed"] in marks:
                matched += 1
            else:
                missed.append(name)
            if len(marks) == 2:
                ambiguous.append(name)
    total = 2*len(f["rows"])
    return matched == total == 22, f"{matched}/{total} marks reproduced, {len(ambiguous)} of them ambiguous" \
        + (f", missed: {', '.join(missed)}" if missed else "")


# ---------------------------------------------------------------- gate 3
def difference_distribution(p1, p0, k):
    """P(successes with - successes without = v) for v in -k..k."""
    out = np.zeros(2*k+1)
    for a in range(k+1):
        for b in range(k+1):
            out[a-b+k] += stats.binom.pmf(a, k, p1)*stats.binom.pmf(b, k, p0)
    return out


def compositions(total, parts):
    if parts == 1:
        yield (total,)
        return
    for first in range(total+1):
        for rest in compositions(total-first, parts-1):
            yield (first,)+rest


def enumerate_records(T, prob):
    """All multisets of T independent task outcomes with the given category probabilities: counts and weights."""
    counts = np.array(list(compositions(T, len(prob))))
    return counts, stats.multinomial.pmf(counts, T, prob)


def direct_task_rules(p1, p0, T, k):
    """Exact rates (helps, harms, no gain) of the rules that look only at the multiset of task differences."""
    values = np.arange(-k, k+1)/k
    counts, weight = enumerate_records(T, difference_distribution(p1, p0, k))
    patterns = np.array(list(itertools.product((-1.0, 1.0), repeat=T)))
    out = {name: np.zeros(3) for name in ("harness", "paired_t", "j1_paired_t", "j2_sign_flip", "j3_sign_test")}
    for c, w in zip(counts, weight):
        if w < 1e-9:
            continue
        d = np.repeat(values, c)
        mean, sd = d.mean(), d.std(ddof=1)
        flat = np.ptp(d) == 0
        t = 0 if flat or stats.ttest_1samp(d, 0.0).pvalue >= 0.05 else np.sign(mean)
        upper90 = None if flat else mean+stats.t.ppf(0.95, T-1)*sd/math.sqrt(T)
        flips = np.abs(patterns @ np.abs(d)) >= abs(d.sum())-1e-9
        flip = 0 if flips.mean() > 0.05 else np.sign(d.sum())
        up, down = int((d > 0).sum()), int((d < 0).sum())
        sign = 0 if up == down or stats.binomtest(up, up+down).pvalue > 0.05 else np.sign(up-down)
        for name, verdict in (("harness", flip), ("paired_t", t), ("j1_paired_t", t), ("j2_sign_flip", flip),
                              ("j3_sign_test", sign)):
            if verdict > 0:
                out[name][0] += w
            elif verdict < 0:
                out[name][1] += w
            elif name.startswith("j") and upper90 is not None and upper90 < 0.10:
                out[name][2] += w
    return out


def direct_counting_rules(p1, p0, T, k):
    n = T*k
    out = {}
    a, b = stats.binom.pmf(np.arange(n+1), n, p1), stats.binom.pmf(np.arange(n+1), n, p0)
    total = np.convolve(a, b[::-1])
    difference = np.arange(-n, n+1)
    out["any_difference"] = [total[difference > 0].sum(), total[difference < 0].sum()]
    out["nvidia"] = [total[difference/n >= 0.05-1e-12].sum(), total[difference/n <= -0.10+1e-12].sum()]
    # vally: pooled pairs, (with only, without only, concordant)
    up, down = p1*(1-p0), (1-p1)*p0
    counts, weight = enumerate_records(n, [up, down, 1-up-down])
    rate = [0.0, 0.0]
    for (t, c, _), w in zip(counts, weight):
        d = t+c
        if d == 0 or t == c:
            continue
        p = stats.binomtest(int(t), int(d)).pvalue if d <= 25 else stats.chi2.sf((abs(t-c)-1)**2/d, 1)
        if p < 0.05:
            rate[0 if t > c else 1] += w
    out["vally"] = rate
    # dotnet: a task votes by the sign of its trial-by-trial sum
    counts, weight = enumerate_records(k, [up, down, 1-up-down])
    vote_up, vote_down = weight[counts[:, 0] > counts[:, 1]].sum(), weight[counts[:, 0] < counts[:, 1]].sum()
    counts, weight = enumerate_records(T, [vote_up, vote_down, 1-vote_up-vote_down])
    helps = sum(w for (u, l, _), w in zip(counts, weight)
                if u > l and stats.binomtest(int(u), int(u+l), alternative="greater").pvalue <= 0.05)
    out["dotnet"] = [helps, 0.0]
    return out


def independent_bootstraps(w, wo, gen, batch=500):
    """SkillCheck and agent-skill-eval redone with numpy's generator instead of their own."""
    E, T, k = w.shape
    pairs = (w-wo.astype(np.int16)).reshape(E, -1).astype(np.float64)
    tasks = (w.sum(axis=2, dtype=np.int64)-wo.sum(axis=2, dtype=np.int64))/k
    n = T*k
    out = {"skillcheck": [0, 0], "agent_skill_eval": [0, 0]}
    for start in range(0, E, batch):
        part = slice(start, start+batch)
        for name, data, size, resamples in (("skillcheck", pairs, n, 1000), ("agent_skill_eval", tasks, T, 2000)):
            if name == "agent_skill_eval" and T < 20:
                continue
            times = gen.multinomial(size, np.full(size, 1/size), resamples).astype(np.float64)
            means = np.sort(data[part] @ times.T/size, axis=1)
            if name == "skillcheck":
                low, high = np.quantile(means, [0.025, 0.975], axis=1)
            else:
                low, high = means[:, int(0.025*1999)], means[:, int(0.975*1999)]
            out[name][0] += int((low > 1e-9).sum())
            out[name][1] += int((high < -1e-9).sum())
    return {name: np.array(v)/E for name, v in out.items()}


def engine_rates(rule, w, wo, batch=20000):
    code = np.concatenate([rule(w[i:i+batch], wo[i:i+batch]) for i in range(0, len(w), batch)])
    return np.array([(code == rules.HELPS).mean(), (code == rules.HARMS).mean(), (code == rules.NO_GAIN).mean()])


def evalstats_table():
    f = checks.load("evalstats.json")
    T = f["table_tasks"]
    table = np.zeros((T+1, T+1, T+1), np.int8)
    for a, b, c, s in f["table"]:
        table[a, b, c] = rules.read_interval(s["ci_low"], s["ci_high"])
    return T, table


def direct_evalstats(p1, p0, T):
    up, down = p1*(1-p0), (1-p1)*p0
    counts, weight = enumerate_records(T, [up, down, 1-up-down])
    rate = [0.0, 0.0]
    for (u, d, _), w in zip(counts, weight):
        pairs = [(1, 0)]*u+[(0, 1)]*d+[(0, 0)]*(T-u-d)
        lo, hi = checks.bonett_price([[x] for x, _ in pairs], [[y] for _, y in pairs])
        if lo > 0:
            rate[0] += w
        elif hi < 0:
            rate[1] += w
    return rate


def gate3(evals=100000, bootstrap_evals=50000):
    worst, where = 0.0, ""
    gen = np.random.default_rng(3)

    def compare(name, got, want, label):
        nonlocal worst, where
        gap = 100*float(np.max(np.abs(np.asarray(got[:len(want)])-np.asarray(want))))
        if gap >= worst:
            worst, where = gap, f"{name} {label}"

    table_tasks, table = evalstats_table()
    for (T, k), lift in itertools.product(((20, 1), (9, 3)), (0.0, 0.20, -0.20)):
        p0, p1, label = 0.5, 0.5+lift, f"{T}x{k} lift {lift:+.1f}"
        w = (gen.random((evals, T, k)) < p1).astype(np.int8)
        wo = (gen.random((evals, T, k)) < p0).astype(np.int8)
        exact = {**direct_task_rules(p1, p0, T, k), **direct_counting_rules(p1, p0, T, k)}
        for name, want in exact.items():
            rule = {**rules.RULES, **rules.J_CANDIDATES}[name]
            compare(name, engine_rates(rule, w, wo), want, label)
        other = independent_bootstraps(w[:bootstrap_evals], wo[:bootstrap_evals], gen)
        for name, want in other.items():
            if name == "agent_skill_eval" and T < 20:
                continue
            compare(name, engine_rates(rules.RULES[name], w, wo), want, label)
        if T == table_tasks and k == 1:
            a = ((w == 1) & (wo == 1)).sum(axis=(1, 2))
            b = ((w == 1) & (wo == 0)).sum(axis=(1, 2))
            c = ((w == 0) & (wo == 1)).sum(axis=(1, 2))
            code = table[a, b, c]
            compare("evalstats", [(code == 1).mean(), (code == -1).mean()], direct_evalstats(p1, p0, T), label)
    return worst <= 1.0, f"largest gap {worst:.2f} points ({where})"


# ---------------------------------------------------------------- gate 4
def gate4():
    golden = checks.load("golden.json")
    failed = [n for n in checks.CHECKS if not checks.survives(n, rules, golden)]
    alive = [f"{n} ({what})" for n, what, old, new in checks.MUTANTS
             if checks.survives(n, checks.mutant(old, new), golden)]
    covered = {m[0] for m in checks.MUTANTS} == set(checks.CHECKS)
    return not failed and not alive and covered, \
        f"{len(checks.CHECKS)-len(failed)}/{len(checks.CHECKS)} golden fixtures, " \
        f"{len(checks.MUTANTS)-len(alive)}/{len(checks.MUTANTS)} mutants killed" \
        + (f", failed: {failed}" if failed else "") + (f", survived: {alive}" if alive else "")


def main():
    ok = True
    for i, (name, gate) in enumerate((("port", gate1), ("real verdicts", gate2), ("planted truth", gate3),
                                      ("fixtures and mutants", gate4)), 1):
        passed, note = gate()
        ok &= passed
        print(f"{'PASS' if passed else 'FAIL'} gate {i} {name}: {note}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
