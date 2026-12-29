"""What predicts where a skill helps? Tests the kind of work, the difficulty label, the starting pass rate and other agents.

  uv run python map/where_skills_help.py

Run in the root of skill-eval-stats, with task-domains.json beside this file. Reads only, calls no model.
Exploratory: the questions were chosen after the results were seen. The domains and labels are SkillsBench's own.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE, ROOT = Path(__file__).resolve().parent, Path.cwd()
sys.path.insert(0, str(ROOT))

import numpy as np

from replay import draws

labels = json.loads((HERE/"task-domains.json").read_text(encoding="utf-8"))["tasks"]
pools = draws.roster(draws.task_table(ROOT/"data"/"s2-rows-primary.jsonl.gz"))
tasks = sorted({t for p in pools for t in p.tasks})
row = {t: i for i, t in enumerate(tasks)}
before, after = (np.full((len(tasks), len(pools)), np.nan) for _ in range(2))
noise = np.full_like(before, np.nan)
for j, p in enumerate(pools):
    at = [row[t] for t in p.tasks]
    a, b = p.k0/p.n0, p.k1/p.n1
    before[at, j], after[at, j] = a, b
    noise[at, j] = a*(1 - a)/(p.n0 - 1) + b*(1 - b)/(p.n1 - 1)
cells = after - before
start, end, gain = (np.nanmean(x, axis=1) for x in (before, after, cells))
rng = np.random.default_rng(20261229)
known = np.array([t in labels for t in tasks])
band = np.digitize(start, (0.1, 0.4, 0.75))
field = {k: np.array([labels[t][k] if t in labels else "" for t in tasks]) for k in ("domain", "difficulty")}
print(f"{len(pools)} setups, {len(tasks)} tasks, {known.sum()} with SkillsBench's own domain and difficulty")


def explained(group, y):
    return sum((group == c).sum()*(y[group == c].mean() - y.mean())**2 for c in np.unique(group))/((y - y.mean())**2).sum()


def shuffled(group, blocks):
    out = group.copy()
    for c in np.unique(blocks):
        m = np.flatnonzero(blocks == c)
        out[m] = out[rng.permutation(m)]
    return out


print("\n1. DOES THE KIND OF WORK MATTER? (labels shuffled 10,000 times)")
y, everything = gain[known], np.zeros(known.sum())
for name, group in field.items():
    g = group[known]
    seen = explained(g, y)
    chance = [np.mean([explained(shuffled(g, b), y) >= seen - 1e-12 for _ in range(10000)]) for b in (everything, band[known])]
    print(f"  {name}: explains {100*seen:.0f}% of the differences between tasks, p = {chance[0]:.2f}, "
          f"or {chance[1]:.2f} among tasks that start alike")
    for c in sorted(np.unique(g), key=lambda c: -y[g == c].mean()):
        m = y[g == c]
        few = np.percentile([rng.choice(m, len(m)).mean() for _ in range(4000)], (2.5, 97.5))
        print(f"    {c:32}{len(m):3} tasks, gain {100*m.mean():5.1f} points [{100*few[0]:5.1f}, {100*few[1]:5.1f}], "
              f"{(m >= 0.3 - 1e-9).sum()} large gains, {(m <= -0.1 + 1e-9).sum()} losses of 10 points or more")
soft = field["domain"][known] == "software-engineering"
boot = [rng.choice(y[~soft], (~soft).sum()).mean() - rng.choice(y[soft], soft.sum()).mean() for _ in range(10000)]
diff = lambda s: y[~s].mean() - y[s].mean()
print(f"  all other work gains {100*diff(soft):.1f} points more than software, 95% interval "
      f"{100*np.percentile(boot, 2.5):.1f} to {100*np.percentile(boot, 97.5):.1f}, "
      f"p = {np.mean([abs(diff(rng.permutation(soft))) >= abs(diff(soft)) for _ in range(10000)]):.2f}")

print("\n2. A SWITCH OR A DIMMER? (tasks passed under 10% without skills)")
low = start < 0.1
print(f"  {low.sum()} tasks. With skills {(end[low] < 0.1).sum()} stay under 10%, "
      f"{((end[low] >= 0.1) & (end[low] < 0.5)).sum()} reach 10% to 50% and {(end[low] >= 0.5).sum()} reach 50% or more")
fair = low & ~np.array([t.startswith(("earthquake-plate", "protein-expression", "flood-risk")) for t in tasks])
print(f"  without the three audited tasks: {(end[fair] < 0.1).sum()}, {((end[fair] >= 0.1) & (end[fair] < 0.5)).sum()} and "
      f"{(end[fair] >= 0.5).sum()} of {fair.sum()}")

print("\n3. WHAT PREDICTS A TASK'S GAIN? (one half of the setups predicts the other half, each task left out in turn)")


def line(x, y):
    """Prediction of every y from the straight line through all the other tasks."""
    out = np.empty(len(y))
    for i in range(len(y)):
        m = np.arange(len(y)) != i
        slope, base = np.polyfit(x[m], y[m], 1)
        out[i] = base + slope*x[i]
    return out


def groups(g, y):
    total, count = ({c: f(y[g == c]) for c in np.unique(g)} for f in (np.sum, len))
    rest = (y.sum() - y)/(len(y) - 1)
    return np.array([(total[c] - v)/(count[c] - 1) if count[c] > 1 else r for c, v, r in zip(g, y, rest)])


score = {k: [] for k in ("domain", "difficulty label", "pass rate without skills", "gain with other agents")}
for _ in range(300):
    order = rng.permutation(len(pools))
    one, two = order[:len(pools)//2], order[len(pools)//2:]
    use = known & np.isfinite(cells[:, one]).any(axis=1) & np.isfinite(cells[:, two]).any(axis=1)
    base, first, second = (np.nanmean(x[use][:, s], axis=1) for x, s in ((before, one), (cells, one), (cells, two)))
    average = ((second - (second.sum() - second)/(len(second) - 1))**2).sum()
    guess = dict(zip(score, (groups(field["domain"][use], second), groups(field["difficulty"][use], second),
                             line(base, second), line(first, second))))
    for k, v in guess.items():
        score[k].append(1 - ((second - v)**2).sum()/average)
for k, v in score.items():
    print(f"  {k:26} removes {100*np.mean(v):4.0f}% of the error of guessing the average")

print("\n4. ONE AGENT AS A TEST FOR THE OTHERS")
for j, p in enumerate(pools):
    if len(p.tasks) >= 80:
        rest = np.delete(cells, j, axis=1)
        m = np.isfinite(cells[:, j]) & np.isfinite(rest).any(axis=1)
        others = np.zeros(len(tasks))
        others[m] = np.nanmean(rest[m], axis=1)
        big = m & (cells[:, j] >= 0.6)
        print(f"  {p.name[:52]:53} correlation {np.corrcoef(cells[m, j], others[m])[0, 1]:.2f}, "
              f"{big.sum():2} tasks gained 60 or more, the others gained {100*others[big].mean():3.0f} there and "
              f"{100*others[m & ~big].mean():3.0f} elsewhere")

print("\n5. WHERE THE DIFFERENCES COME FROM (setups with 80 tasks or more, the tasks that all of them ran)")
wide = [j for j, p in enumerate(pools) if len(p.tasks) >= 80]
full = np.isfinite(cells[:, wide]).all(axis=1)
a = cells[np.ix_(full, wide)]
n, k = a.shape
rest = a - a.mean(axis=1, keepdims=True) - a.mean(axis=0, keepdims=True) + a.mean()
left = (rest**2).sum()/((n - 1)*(k - 1))
of_task, of_agent = a.mean(axis=1).var(ddof=1) - left/k, max(0, a.mean(axis=0).var(ddof=1) - left/n)
luck = noise[np.ix_(full, wide)].mean()
total = of_task + of_agent + left
print(f"  {n} tasks, {k} setups: the task {100*of_task/total:.0f}%, the agent {100*of_agent/total:.0f}%, "
      f"task and agent together {100*(left - luck)/total:.0f}%, luck {100*luck/total:.0f}%")
print("\nCHECK FINISHED")
