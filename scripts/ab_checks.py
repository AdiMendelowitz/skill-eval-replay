"""The checks of docs/AB-CHECKS.md: the study's results put through the checks used on an A/B test.

  uv run python -m scripts.ab_checks            prints the results under the headings of the page
  uv run python -m scripts.ab_checks --write    saves them, unrounded, as expected/ab-checks.json
  uv run python -m scripts.ab_checks --check    compares a fresh run with that file and with every number of the page

Reads only the recorded runs and calls no model. Exploratory: chosen after the results were seen.
"""
import sys
sys.dont_write_bytecode = True

import gzip
import json
import math
import random
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

from replay import draws, planning, rules

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"data"/"s2-rows-primary.jsonl.gz"
SAVED = ROOT/"expected"/"ab-checks.json"
PAGE = ROOT/"docs"/"AB-CHECKS.md"
SEED, BUDGET_SEED, EVALS, LIFT = 20261229, 20261228, 10000, 0.20
LOOKS = (3, 6, 10, 20)                      # repeats of 3 runs on each of the tasks, one side: 6*t runs in all
LAYOUTS = [(6, 3), (18, 1), (10, 3), (15, 2), (30, 1), (20, 3), (60, 1)]   # numbered from 1 for the seeds
AUDITED = ("earthquake-plate", "protein-expression", "flood-risk")          # arXiv 2611.33943
EDGES = ((0, .1), (.1, .4), (.4, .75), (.75, 1.01))
QUOTED = ["16.8", "4.5", "5.1", "10.7"]     # from the two simulated A/B tests the page links to, not from this study


def mean(values):
    return sum(values)/len(values)


def rate(marks):
    return mean(marks)


def task_means(differences):
    """One gain for each task, so that a task with many setups weighs no more than a task with one."""
    return {task: mean(found) for task, found in differences.items()}


def task_weighted(by_task):
    """The average over tasks of each task's average over setups."""
    return mean(list(task_means(by_task).values()))


def split(by_setup, first):
    """One task's values from the setups that pick and from the setups that measure."""
    return ([v for s, v in by_setup.items() if s in first], [v for s, v in by_setup.items() if s not in first])


def first_verdict(spoke):
    """spoke[look, eval]: for each look, the look each eval has stopped at by then: its first verdict, or this one."""
    looks = len(spoke)
    stop = np.where(spoke.any(axis=0), spoke.argmax(axis=0), looks - 1)
    return [np.minimum(stop, i) for i in range(looks)]


lost = lambda r: r["verifier_error"] is not None or r["reward"] is None
won = lambda r: r["error"] is None and not lost(r) and r["reward"] >= 1.0


def recorded():
    """The checks that count recorded runs: the average gain and the luck of the large gains."""
    with gzip.open(DATA, "rt", encoding="utf-8") as lines:
        rows = [json.loads(x) for x in lines]
    arms_of = tuple(sorted({r["condition"] for r in rows}, key=lambda n: not n.startswith("no")))
    cells = defaultdict(lambda: {a: [] for a in arms_of})
    for r in rows:
        cells[r["setup"], r["task"]][r["condition"]].append(r)
    table = defaultdict(dict)
    for (setup, task), arms in cells.items():
        good = {a: [won(r) for r in arms[a] if not lost(r)] for a in arms_of}
        if all(len(g) >= 3 for g in good.values()):
            table[setup][task] = good
    roster = {s: t for s, t in table.items() if len(t) >= 50}
    lost_runs = [sum(lost(r) for (s, _), arms in cells.items() if s in roster for r in arms[a]) for a in arms_of]

    differences, passed = defaultdict(list), [defaultdict(list), defaultdict(list)]
    for tasks_of in roster.values():
        for task, c in tasks_of.items():
            differences[task].append(rate(c[arms_of[1]]) - rate(c[arms_of[0]]))
            for side, arm in enumerate(arms_of):
                passed[side][task].append(rate(c[arm]))
    by_task = task_means(differences)
    tasks = sorted(by_task)
    rng = random.Random(SEED)                # one stream, so the order of the calls below decides the draws

    def interval(found):
        names = sorted(found)
        gain = lambda picked: 100*sum(found[t] for t in picked)/len(picked)
        draws_ = sorted(gain(rng.choices(names, k=len(names))) for _ in range(10000))
        return dict(gain=gain(names), low=draws_[250], high=draws_[9749], tasks=len(names))

    audited = [t for t in tasks if t.startswith(AUDITED)]
    intervals = dict(tasks=interval(by_task), audited_out=interval({t: by_task[t] for t in tasks if t not in audited}))
    pooled = [[x for t in roster.values() for c in t.values() for x in c[a]] for a in arms_of]
    p = [rate(x) for x in pooled]
    half = 196*sum(q*(1 - q)/len(x) for q, x in zip(p, pooled))**0.5

    clean, every = defaultdict(list), defaultdict(list)
    for (setup, task), arms in cells.items():
        if setup not in roster:
            continue
        if task in table[setup]:
            g = [[won(r) for r in arms[a] if not lost(r) and r["error"] is None] for a in arms_of]
            if all(g):
                clean[task].append(rate(g[1]) - rate(g[0]))
        if all(arms[a] for a in arms_of):
            g = [[won(r) for r in arms[a]] for a in arms_of]
            every[task].append(rate(g[1]) - rate(g[0]))
    intervals["errors_out"] = interval(task_means(clean))
    intervals["lost_as_fails"] = interval(task_means(every))

    large = [t for t in tasks if by_task[t] >= 0.3 - 1e-9]
    by_setup = defaultdict(dict)
    for setup, tasks_of in roster.items():
        for task, c in tasks_of.items():
            by_setup[task][setup] = rate(c[arms_of[1]]) - rate(c[arms_of[0]])
    setups = sorted(roster)
    kept, shares, shares_picked = [], [], []
    for _ in range(2000):
        first = set(rng.sample(setups, len(setups)//2))
        sides = {t: split(d, first) for t, d in by_setup.items()}
        both = [t for t in tasks if all(sides[t])]
        a, b = ({t: mean(sides[t][i]) for t in both} for i in (0, 1))
        picked = [t for t in both if a[t] >= 0.3 - 1e-9]
        kept.append(mean([b[t] >= 0.3 - 1e-9 for t in picked]))
        shares_picked.append(sum(a[t] for t in picked)/sum(a.values()))
        shares.append(sum(b[t] for t in picked)/sum(b.values()))
    n, k = len(tasks), len(large)
    gains = [100*mean([rate(c[arms_of[1]]) - rate(c[arms_of[0]]) for c in t.values()]) for t in roster.values()]
    return dict(
        average=dict(without=100*task_weighted(passed[0]), with_skills=100*task_weighted(passed[1]), lost_without=lost_runs[0], lost_with=lost_runs[1], **intervals,
                     setups=len(gains), positive_setups=sum(g > 0 for g in gains), lowest_setup=min(gains),
                     highest_setup=max(gains), every_run_gain=100*(p[1] - p[0]), every_run_half=half),
        luck=dict(large=k, tasks=n, large_share=100*sum(by_task[t] for t in large)/sum(by_task.values()),
                  share_where_picked=100*mean(shares_picked), share_elsewhere=100*mean(shares), still_large=100*mean(kept),
                  three_miss_all=100*(n - k)/n*(n - k - 1)/(n - 1)*(n - k - 2)/(n - 2),
                  did_worse=sum(by_task[t] < -1e-9 for t in tasks)))


def where_from(pools):
    by = {}
    for pool in pools:
        for i, task in enumerate(pool.tasks):
            by.setdefault(task, {})[pool.number] = (pool.k0[i]/pool.n0[i], pool.k1[i]/pool.n1[i])
    numbers = [p.number for p in pools]
    rng = np.random.default_rng(SEED)
    sums, counts = np.zeros(4), np.zeros(4)
    for _ in range(2000):
        first = set(rng.permutation(numbers)[:len(numbers)//2].tolist())
        for d in by.values():
            a, b = split(d, first)
            if a and b:
                base = np.mean([x[0] for x in a])
                j = next(n for n, (lo, hi) in enumerate(EDGES) if lo <= base < hi)
                sums[j] += np.mean([x[1] - x[0] for x in b])
                counts[j] += 1
    out_of_reach = sum(all(np.mean([x[side] for x in d.values()]) < 0.1 for side in (0, 1)) for d in by.values())
    totals = {t: [sum(int(getattr(p, f)[p.tasks.index(t)]) for p in pools if t in p.tasks) for f in ("k0", "n0", "k1", "n1")]
              for t in by}
    return dict(bands=[dict(gain=float(100*s/c), tasks=float(c/2000)) for s, c in zip(sums, counts)],
                out_of_reach=int(out_of_reach), tasks=len(by),
                lower_when_pooled=sum(k1/n1 < k0/n0 for k0, n0, k1, n1 in totals.values()))


def agents(pools):
    big = [p for p in pools if len(p.tasks) >= 80]
    rates = {p.number: {t: (p.k0[i]/p.n0[i], p.k1[i]/p.n1[i]) for i, t in enumerate(p.tasks)} for p in pools}
    shared = sorted(set.intersection(*(set(p.tasks) for p in big)))
    a = np.array([[rates[p.number][t] for t in shared] for p in big]).mean(axis=1)
    wo, w = a[:, 0], a[:, 1]
    pairs = [(i, j) for i in range(len(big)) for j in range(len(big)) if wo[i] < wo[j]]

    rng = np.random.default_rng(SEED)
    found = []
    for _ in range(2000):
        order = rng.permutation(len(big))
        test, pick = order[:5], set(order[5:].tolist())
        judges = [big[i].number for i in pick] + [p.number for p in pools if len(p.tasks) < 80]
        gains = {t: np.mean([rates[n][t][1] - rates[n][t][0] for n in judges if t in rates[n]]) for t in shared}
        row = [sum(gains[t] >= 0.3 for t in shared)]
        for tasks in ([t for t in shared if gains[t] >= 0.3], [t for t in shared if gains[t] < 0.3]):
            x = np.array([[rates[big[i].number][t] for t in tasks] for i in test]).mean(axis=1)
            row += [x[:, 1].min(), x[:, 0].max()]
        found.append(row)
    f = np.array(found)
    m = lambda k: float(100*f[:, k].mean())
    return dict(setups=len(big), shared_tasks=len(shared), picked_tasks=float(f[:, 0].mean()),
                large=dict(with_skills=m(1), without=m(2)), others=dict(with_skills=m(3), without=m(4)),
                every=dict(with_skills=float(100*w.min()), without=float(100*wo.max())),
                pairs_ahead=int(sum(w[i] > wo[j] for i, j in pairs)), pairs=len(pairs))


def looking(pools):
    published = json.loads((ROOT/"expected"/"replay-core.json").read_text(encoding="utf-8"))["summary"]["main"]
    fixed, first, size = ({lift: [] for lift in (0.0, LIFT)} for _ in range(3))
    for pool in pools:
        for lift in fixed:
            gen = np.random.Generator(np.random.PCG64(np.random.SeedSequence([SEED, pool.number, int(lift > 0)])))
            w, wo, _, _ = draws.placebo(gen, pool, EVALS, 20, 3, spread=planning.figures(pool)["spread"]["central"], lift=lift)
            codes = np.stack([rules.skillcheck(w[:, :t], wo[:, :t]) for t in LOOKS])
            spoke = (codes == rules.HELPS) | (codes == rules.HARMS)
            hit = spoke if lift == 0 else codes == rules.HELPS
            fixed[lift].append(hit.mean(axis=1))
            every = np.arange(EVALS)
            first[lift].append([hit[s, every].mean() for s in first_verdict(spoke)])
            gains = np.stack([(w[:, :t].mean(axis=(1, 2)) - wo[:, :t].mean(axis=(1, 2))) for t in LOOKS])
            size[lift].append([gains[i][codes[i] == rules.HELPS].mean() if (codes[i] == rules.HELPS).any() else np.nan
                               for i in range(len(LOOKS))])
    fixed, first, size = ({k: 100*np.nanmean(np.array(v), axis=0) for k, v in x.items()} for x in (fixed, first, size))
    for i, t in enumerate(LOOKS):           # control: one look must give back the published rates
        null, planted = (published[key]["rules"]["skillcheck"]
                         for key in (f"B|central|0.00|{t}x3", f"D|central|0.20|{t}x3"))
        if not (abs(100*(float(null["helps"]) + float(null["harms"])) - fixed[0.0][i]) < 0.6
                and abs(100*float(planted["helps"]) - fixed[LIFT][i]) < 0.8):
            raise SystemExit(f"the control fails at {6*t} runs: one look does not give the published rates")
    return [dict(runs=6*t, false_once=float(fixed[0.0][i]), false_every=float(first[0.0][i]),
                 noticed_once=float(fixed[LIFT][i]), noticed_every=float(first[LIFT][i]), shown=float(size[LIFT][i]))
            for i, t in enumerate(LOOKS)]


def layout_shares(pool, layout, lift):
    """Shares of false verdicts (lift 0) or of correct "helps" (lift 20 points) in EVALS evals of one setup."""
    tasks, repeats = layout
    seeds = [BUDGET_SEED, pool.number, LAYOUTS.index(layout) + 1, 2, int(lift > 0) + 1]       # 2: the central spread
    gen = np.random.Generator(np.random.PCG64(np.random.SeedSequence(seeds)))
    w, wo, _, _ = draws.placebo(gen, pool, EVALS, tasks, repeats,
                                spread=planning.figures(pool)["spread"]["central"], lift=lift)
    code = rules.skillcheck(w, wo)
    return float((code == rules.HELPS).mean() if lift else ((code == rules.HELPS) | (code == rules.HARMS)).mean())


def splitting(pools):
    """Two ways to split the same runs, each pair on the setups that have enough tasks for both."""
    out = []
    for fewer, more in (((6, 3), (18, 1)), ((10, 3), (30, 1))):
        shared = [p for p in pools if len(p) >= more[0]]
        for layout in (fewer, more):
            out.append(dict(runs=2*layout[0]*layout[1], tasks=layout[0], repeats=layout[1],
                            false=100*mean([layout_shares(p, layout, 0.0) for p in shared]),
                            noticed=100*mean([layout_shares(p, layout, LIFT) for p in shared])))
    return out


def results():
    pools = [p for p in draws.roster(draws.task_table(DATA)) if draws.reachable(p.p, LIFT)]
    return dict(**recorded(), where=where_from(pools), agents=agents(pools), looking=looking(pools), splitting=splitting(pools))


def page_numbers(r):
    """The numbers the page must hold, in order, under each of its headings."""
    one = lambda x: f"{x:.1f}"
    no = lambda x: f"{x:.0f}"
    a, l, w, g = r["average"], r["luck"], r["where"], r["agents"]
    interval = lambda k: [one(a[k]["gain"]), one(a[k]["low"]), one(a[k]["high"])]
    worst = interval("lost_as_fails")
    hold = [no(a["with_skills"]), no(a["without"]), no(a["every_run_gain"]),
            str(a["lost_without"]), str(a["lost_with"]), worst[0], "95", *worst[1:], *interval("errors_out"),
            *interval("tasks"), *interval("audited_out"), one(a["lowest_setup"]), one(a["highest_setup"]),
            str(a["positive_setups"]), str(a["setups"]), one(a["every_run_gain"]), one(a["every_run_half"]), *QUOTED]
    luck = [str(l["large"]), str(l["tasks"]), "30", no(l["large_share"]), no(l["share_where_picked"]),
            no(l["share_elsewhere"]), no(l["still_large"]), "30", str(l["large"])]
    where = []
    for (lo, hi), band in zip(EDGES, w["bands"]):
        where += [no(100*lo), no(min(100, 100*hi)), one(band["gain"]), no(band["tasks"])]
    where += [str(w["out_of_reach"]), str(w["tasks"]), "10"]
    beat = [str(g["setups"]), "80", no(g["picked_tasks"]), no(g["large"]["with_skills"]), no(g["large"]["without"]),
            no(g["others"]["with_skills"]), no(g["others"]["without"]), str(g["shared_tasks"]),
            no(g["every"]["with_skills"]), no(g["every"]["without"]), str(g["shared_tasks"]),
            str(g["pairs_ahead"]), str(g["pairs"])]
    looks = [str(x["runs"]) for x in r["looking"]] + ["20"]
    for x in r["looking"]:
        looks += [str(x["runs"]), *(one(x[k]) for k in ("false_once", "false_every", "noticed_once", "noticed_every"))]
    size = ["20"] + [n for x in r["looking"] for n in (str(x["runs"]), no(x["shown"]))]
    layouts = ["20"]
    for x in r["splitting"]:
        layouts += [str(x["runs"]), str(x["tasks"])] + ([str(x["repeats"])] if x["repeats"] > 1 else [])
        layouts += [one(x["false"]), one(x["noticed"])]
    return {"Does the average gain hold?": hold, "Are the large gains luck?": luck, "Where does the gain come from?": where,
            "Can a skill beat a stronger agent?": beat, "What happens if you keep looking?": looks,
            "How far off is the size of a gain?": size, "More tasks or more repeats?": layouts,
            "Limits": [str(l["did_worse"]), str(w["lower_when_pooled"]), f"{EVALS:,}"]}


def wording(r):
    """What the page says in words rather than figures."""
    a, last = r["average"], r["looking"][-1]
    half_width = (a["tasks"]["high"] - a["tasks"]["low"])/2
    return {"the every-run interval is less than half as wide": a["every_run_half"] < half_width/2,
            "three random tasks miss all the large gains half of the time": 45 <= r["luck"]["three_miss_all"] <= 55,
            "about three times the false verdicts": 2.5 <= last["false_every"]/last["false_once"] <= 3.5}


def numbers_in(text):
    """heading -> the numbers below it, without link targets and code blocks."""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"\]\([^)]*\)", "]", text)
    found, heading = defaultdict(list), ""
    for line in text.split("\n"):
        if line.startswith("## "):
            heading = line[3:].strip()
        else:
            found[heading] += re.findall(r"\d+(?:[.,]\d+)*", line)
    return {h: n for h, n in found.items() if n}


def differences(fresh, saved, path="results"):
    """Where two results differ; floats may differ only in their last digits, as between machines."""
    if isinstance(fresh, dict) and isinstance(saved, dict) and fresh.keys() == saved.keys():
        for key in fresh:
            yield from differences(fresh[key], saved[key], f"{path}.{key}")
    elif isinstance(fresh, list) and isinstance(saved, list) and len(fresh) == len(saved):
        for i, (x, y) in enumerate(zip(fresh, saved)):
            yield from differences(x, y, f"{path}[{i}]")
    elif not (math.isclose(fresh, saved, rel_tol=1e-9, abs_tol=1e-9) if isinstance(fresh, float) else fresh == saved):
        yield f"{path}: fresh {fresh}, saved {saved}"


def page_differences(r, text):
    want, have = page_numbers(r), numbers_in(text)
    for heading in list(want) + [h for h in have if h not in want]:
        x, y = want.get(heading, []), have.get(heading, [])
        for i in range(max(len(x), len(y))):
            a, b = (v[i] if i < len(v) else "nothing" for v in (x, y))
            if a != b:
                yield f"page, '{heading}', number {i + 1}: fresh {a}, page {b}"
                return
    yield from (f"page: no longer true that {words}" for words, ok in wording(r).items() if not ok)


def report(r):
    for heading, numbers in page_numbers(r).items():
        print(f"\n## {heading}\n  " + "  ".join(numbers))
    for words, ok in wording(r).items():
        print(f"{'PASS' if ok else 'FAIL'} {words}")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv not in ([], ["--write"], ["--check"]):
        raise SystemExit("use: ab_checks [--write | --check]")
    r = results()
    if argv == ["--write"]:
        SAVED.write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8", newline="\n")
        print("written", SAVED.relative_to(ROOT).as_posix())
    elif argv == ["--check"]:
        saved = json.loads(SAVED.read_text(encoding="utf-8"))
        first = next(differences(r, saved), None) or next(page_differences(r, PAGE.read_text(encoding="utf-8")), None)
        if first:
            print("FAIL", first)
            return 1
        print(f"PASS a fresh run equals {SAVED.name} and the {sum(map(len, page_numbers(r).values()))} numbers of the page")
    else:
        report(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
