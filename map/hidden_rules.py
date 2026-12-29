"""How much do skills gain on tasks with and without a rule that only the skill states? Uses two blind readings.

  uv run python map/hidden_rules.py

Run in the root of skill-eval-stats, with hidden-rules.json beside this file. Reads only, calls no model.
map/READING-RULE.md holds the rule that the readers followed.
"""
import json
import sys
from math import comb
from pathlib import Path

sys.dont_write_bytecode = True
HERE, ROOT = Path(__file__).resolve().parent, Path.cwd()
sys.path.insert(0, str(ROOT))

import numpy as np

from replay import draws

read = json.loads((HERE/"hidden-rules.json").read_text(encoding="utf-8"))
rates = {}
for p in draws.roster(draws.task_table(ROOT/"data"/"s2-rows-primary.jsonl.gz")):
    for i, t in enumerate(p.tasks):
        rates.setdefault(t, []).append((p.k0[i]/p.n0[i], p.k1[i]/p.n1[i]))
tasks = sorted(read)
start, end = np.array([np.mean(rates[t], axis=0) for t in tasks]).T
gain = end - start
rng = np.random.default_rng(20261229)


def show(name, m):
    x = gain[m]
    low, high = np.percentile(x[rng.integers(0, len(x), (20000, len(x)))].mean(axis=1), (2.5, 97.5))
    hard = m & (start < 0.1)
    print(f"  {name:22}{m.sum():3} tasks, gain {100*x.mean():5.1f} points [{100*low:.1f}, {100*high:.1f}], "
          f"{100*x.sum()/gain.sum():3.0f}% of the gain, {(hard & (end >= 0.5)).sum()} of {hard.sum()} hardest tasks reach 50%")
    return int((hard & (end >= 0.5)).sum()), int((hard & (end < 0.5)).sum())


def fisher(a, b, c, d):
    p = lambda x: comb(a + b, x)*comb(c + d, a + c - x)/comb(a + b + c + d, a + c)
    return sum(p(x) for x in range(max(0, a - d), min(a + b, a + c) + 1) if p(x) <= p(a)*(1 + 1e-9))


print(f"{len(tasks)} of {len(rates)} tasks have public files")
yes = {}
for question in ("hidden", "solution", "unfair"):
    a, b = (np.array([read[t][k][question] == "yes" for t in tasks]) for k in "AB")
    luck = a.mean()*b.mean() + (1 - a.mean())*(1 - b.mean())
    same = (a == b).mean()
    print(f"\n{question}: same answer on {(a == b).sum()} of {len(tasks)}, kappa {(same - luck)/(1 - luck):.2f}")
    for name, m in (("both readers", a & b), ("at least one", a | b)):
        x, y = show(name, m), show("  all the others", ~m)
        print(f"    chance of such a gap in the hardest tasks: p = {fisher(*x, *y):.4f}")
    yes[question] = a | b
print()
show("neither hidden nor solution", ~(yes["hidden"] | yes["solution"]))

rule = {t for t, r in read.items() if r["A"]["hidden"] == r["B"]["hidden"] == "yes"}
pools = draws.roster(draws.task_table(ROOT/"data"/"s2-rows-primary.jsonl.gz"))
every = sorted({t for p in pools for t in p.tasks})
row = {t: i for i, t in enumerate(every)}
before, after = (np.full((len(every), len(pools)), np.nan) for _ in range(2))
for j, p in enumerate(pools):
    at = [row[t] for t in p.tasks]
    before[at, j], after[at, j] = p.k0/p.n0, p.k1/p.n1


def line(x, y):
    out = np.empty(len(y))
    for i in range(len(y)):
        m = np.arange(len(y)) != i
        slope, base = np.polyfit(x[m], y[m], 1)
        out[i] = base + slope*x[i]
    return out


print()
for name, keep in (("all tasks", np.ones(len(every), bool)), ("without the hidden rules", ~np.isin(every, sorted(rule)))):
    b, a = before[keep], after[keep]
    c = a - b
    wide = [j for j, p in enumerate(pools) if len(p.tasks) >= 80]
    full = np.isfinite(c[:, wide]).all(axis=1)
    wo, w = b[np.ix_(full, wide)].mean(axis=0), a[np.ix_(full, wide)].mean(axis=0)
    pairs = [(i, j) for i in range(len(wide)) for j in range(len(wide)) if wo[i] < wo[j]]
    rng, score = np.random.default_rng(20261229), []
    for _ in range(300):
        order = rng.permutation(len(pools))
        one, two = order[:len(pools)//2], order[len(pools)//2:]
        use = np.isfinite(c[:, one]).any(axis=1) & np.isfinite(c[:, two]).any(axis=1)
        first, second = (np.nanmean(c[use][:, s], axis=1) for s in (one, two))
        average = ((second - (second.sum() - second)/(len(second) - 1))**2).sum()
        score.append(1 - ((second - line(first, second))**2).sum()/average)
    print(f"{name}: {keep.sum()} tasks, {full.sum()} shared; weaker with skills beats stronger without in "
          f"{sum(w[i] > wo[j] for i, j in pairs)} of {len(pairs)} pairs; other agents remove {100*np.mean(score):.0f}% of the error")
print("\nCHECK FINISHED")
