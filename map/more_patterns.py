"""The numbers behind "Agents, prices and upgrades" and the note on skill length in map/README.md.

  uv run python map/more_patterns.py

Run in the root of the repository. Reads only, calls no model. Exploratory: chosen after the results were seen.
Parts 1 to 4 use the recorded runs, parts 5 to 7 the runs by Vals AI (vals-breakdown.json, CC BY 4.0).
"""
import json
import sys
from pathlib import Path
from statistics import median

sys.dont_write_bytecode = True
HERE, ROOT = Path(__file__).resolve().parent, Path.cwd()
sys.path[:0] = [str(ROOT), str(HERE)]

import numpy as np

from cost_breakdown import SETUPS, per_pass
from replay import draws

MAKERS = {"Claude": "Anthropic", "GPT": "OpenAI", "Gemini": "Google", "Grok": "xAI", "GLM": "Z.ai", "Qwen": "Alibaba", "Muse": "Meta",
          "Inkling": "Thinking Machines", "Kimi": "Moonshot AI", "Ling": "Ant Group", "Mercury": "Inception"}
# An upgrade is the next version of the same model line and size, with both run in OpenHands. This rule was written
# before the gains of single upgrades were looked at.
LINES = (("Claude Opus 4.8", "Claude Opus 5", "Claude Opus 5.6"), ("Claude Sonnet 4.6", "Claude Sonnet 5", "Claude Sonnet 5.6"),
         ("DeepSeek V4 Flash 0731", "DeepSeek V4.1 Flash"), ("GPT 5.4 (xhigh)", "GPT 5.5"), ("GLM 5.2", "GLM 5.3"),
         ("Gemini 3.5 Flash", "Gemini 3.7 Flash", "Gemini 3.8 Flash"), ("Grok 4.3", "Grok 4.5", "Grok 4.6"),
         ("MiniMax-M3", "MiniMax-M4"), ("Muse Spark 1.1", "Muse Spark 1.2"))

pools = draws.roster(draws.task_table(ROOT/"data"/"s2-rows-primary.jsonl.gz"))
tasks = sorted({t for p in pools for t in p.tasks})
row = {t: i for i, t in enumerate(tasks)}
before, after = (np.full((len(tasks), len(pools)), np.nan) for _ in range(2))
for j, p in enumerate(pools):
    at = [row[t] for t in p.tasks]
    before[at, j], after[at, j] = p.k0/p.n0, p.k1/p.n1
gain = after - before
wide = [j for j, p in enumerate(pools) if len(p.tasks) >= 80]
full = np.isfinite(gain[:, wide]).all(axis=1)
A, B = before[np.ix_(full, wide)], after[np.ix_(full, wide)]

print(f"1. EVERY RESULT FROM BEST TO WORST ({len(wide)} setups on the same {full.sum()} tasks)")
rows = [(x, side, "|".join(pools[j].name.split("|")[:2])) for side, m in (("without", A), ("with", B)) for x, j in zip(m.mean(axis=0), wide)]
for i, (x, side, name) in enumerate(sorted(rows, reverse=True), 1):
    print(f"  {i:2}. {100*x:5.1f}%  {side:8}{name}")
for side, m in (("without", A), ("with", B)):
    print(f"  {side} skills the best and the weakest are {100*np.ptp(m.mean(axis=0)):.1f} points apart")

print("\n2. SHARE OF FAILURES REMOVED (tasks split by the gain with the models of other companies)")
maker = np.array([next(m for m in ("claude", "gpt", "gemini", "glm", "minimax", "grok") if m in p.name.split("|")[1].lower()) for p in pools])
large = np.array([np.nanmean(gain[np.ix_(full, maker != maker[j])], axis=1) >= 0.3 for j in wide]).T
order = np.argsort(A.mean(axis=0))
for kind, mask in (("large gains", large), ("other tasks", ~large)):
    for name, group in (("weaker five", order[:5]), ("stronger five", order[5:])):
        x, y = (np.concatenate([M[mask[:, j], j] for j in group]).mean() for M in (A, B))
        print(f"  {kind}, {name:14}{100*(y - x)/(1 - x):3.0f}%")

print("\n3. DO GAINS REPEAT WITH ANOTHER SETUP?")
seen = gain[np.isfinite(gain)]
later = {"gain": [], "loss": []}
for i, j in zip(*np.nonzero(np.isfinite(gain))):
    other = np.delete(gain[i], j)
    other = other[np.isfinite(other)]
    if gain[i, j] > 0.66:
        later["gain"] += list(other > 1e-9)
    if gain[i, j] < -0.33:
        later["loss"] += list(other < -1e-9)
print(f"  gained {100*np.mean(later['gain']):.0f}% after a gain of 67 points or more, {100*(seen > 1e-9).mean():.0f}% on any task")
print(f"  lost   {100*np.mean(later['loss']):.0f}% after a loss of 33 points or more, {100*(seen < -1e-9).mean():.0f}% on any task")

print("\n4. DO LONGER SKILLS GAIN MORE? (rank correlation of SKILL.md bytes with the gain, order shuffled 10,000 times)")
size = json.loads((HERE/"skill-sizes.json").read_text(encoding="utf-8"))["tasks"]
rank = lambda v: np.argsort(np.argsort(v, kind="stable"), kind="stable").astype(float)
x, y = rank([size[t] for t in size]), rank([np.nanmean(gain[row[t]]) for t in size])
rng, r = np.random.default_rng(20261229), np.corrcoef(x, y)[0, 1]
p = np.mean([abs(np.corrcoef(x, rng.permutation(y))[0, 1]) >= abs(r) for _ in range(10000)])
print(f"  {len(size)} tasks, correlation {r:+.2f}, p = {p:.3f}, so length goes with {100*r*r:.0f}% of the differences in rank")

print("\n5. CHEAPER AGENT WITH SKILLS AGAINST A MORE EXPENSIVE ONE WITHOUT (by cost per run without skills)")
paid = lambda m: m["without"]["cost"]
pairs = [(a, b) for a in SETUPS for b in SETUPS if paid(b) > paid(a)]
won = lambda a, b: a["with"]["passed"] > b["without"]["passed"]
for name, low, high in (("all pairs", 1, 1e9), ("up to 2 times", 1, 2), ("2 to 5", 2, 5), ("5 to 10", 5, 10), ("10 to 30", 10, 30), ("over 30", 30, 1e9)):
    found = [won(a, b) for a, b in pairs if low <= paid(b)/paid(a) < high]
    print(f"  {name:14}{sum(found):3} of {len(found):3}, {100*sum(found)/len(found):.0f}%")
for name, x, y in (("neither has skills", "without", "without"), ("both have skills", "with", "with")):
    print(f"  {name}: {100*np.mean([a[x]['passed'] > b[y]['passed'] for a, b in pairs]):.0f}%")
print(f"  of the pairs it won, the cheaper one still cost less per run in {100*np.mean([a['with']['cost'] < paid(b) for a, b in pairs if won(a, b)]):.0f}%")

print("\n6. DO NEWER MODELS GAIN LESS FROM THE SAME SKILLS?")
hands = {m["name"]: m for m in SETUPS if m["program"] == "OpenHands"}
start = lambda n: hands[n]["without"]["passed"]
rise = lambda n: hands[n]["with"]["passed"] - start(n)
steps = [s for line in LINES for s in zip(line, line[1:])]
for old, new in steps:
    print(f"  {old:23} to {new:21} gain {rise(old):3.0f} to {rise(new):3.0f} points")
print(f"  smaller gain in {sum(rise(n) < rise(o) for o, n in steps)} of {len(steps)}, more passed without skills in {sum(start(n) > start(o) for o, n in steps)}")

print("\n7. TASKS PASSED FOR $10 WITH SKILLS (median setup of each company)")
groups = {}
for m in SETUPS:
    first = m["name"].replace("-", " ").split()[0]
    groups.setdefault(MAKERS.get(first, first), []).append(m)
worth = lambda ms, side: median(10/per_pass(m[side]) for m in ms)
for name, ms in sorted(groups.items(), key=lambda g: -worth(g[1], "with")):
    print(f"  {name:18}{len(ms)} setups  {worth(ms, 'with'):5.1f}   passed {median(m['with']['passed'] for m in ms):.0f}%")
print(f"  higher with skills than without in {sum(worth(ms, 'with') > worth(ms, 'without') for ms in groups.values())} of {len(groups)} companies")
print("\nCHECK FINISHED")
