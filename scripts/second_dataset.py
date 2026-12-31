"""The study of docs/PREREG-2.md on the second dataset: parts S, P and R, the four tests and the five checks.

  uv run python -m scripts.second_dataset --build     reads out/second/raw into data/second-dataset.json.gz
  uv run python -m scripts.second_dataset             writes expected/second-dataset.json
"""
import os
for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")          # one thread per worker process

import argparse
import gzip
import hashlib
import itertools
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal, ROUND_HALF_UP
from math import comb
from pathlib import Path

import numpy as np
import scipy

from replay import draws, planning, rules
from scripts import replay_run, second_fetch

ROOT = second_fetch.ROOT
DATA = ROOT/"data"/"second-dataset.json.gz"
RULES_FILE = ROOT/"docs"/"PREREG-2.md"
OUT = ROOT/"expected"/"second-dataset.json"
PARTS = ROOT/"out"/"second"/"parts"
CODE_PATHS = ["replay", "scripts/second_dataset.py", "scripts/second_fetch.py", "scripts/replay_run.py",
              "tools/s2_reanalysis.py", "docs/PREREG-2.md", "pyproject.toml", "uv.lock"]
SEED = 20261223
EVALS, RUNS, TASKS = 10000, 10, 500
RESAMPLES = 2000
CHUNK = 2500                                    # evals per rule call, to bound memory; verdicts are per eval
S, P, R = 1, 2, 3
CUTOFF_R, CUTOFF_P, REPEATED, INTERVALS = 61, 62, 63, 71
LAYOUTS = [(3, 3), (9, 1), (3, 5), (5, 3), (15, 1), (6, 5), (10, 3), (30, 1), (12, 5), (20, 3), (60, 1)]  # from 1
EIGHTEEN = [(3, 3), (9, 1)]
THIRTY = (5, 3)
TEST_LAYOUTS = [*EIGHTEEN, THIRTY]
SPREAD_VALUE = dict(low=0.2249, central=0.3286, high=0.4063, none=0.0)
SPREAD_CODE = dict(low=1, central=2, high=3, none=4)
LIFT_CODE = {0.0: 1, 0.20: 3}
MAIN, TEMP0 = range(1, 7), range(7, 13)
PAIRS = dict(enumerate(
    [(1, 7), (9, 3), (12, 6), (6, 5), (4, 10), (5, 2), (4, 1), (5, 4), (6, 4), (2, 8), (2, 1), (5, 11), (3, 6),
     (3, 2), (3, 1), (12, 11), (8, 11), (10, 7), (10, 11), (12, 10), (8, 7), (9, 12), (9, 8), (9, 7)], 1))  # (higher, lower)
GROUPS = dict(close=range(1, 5), medium=range(8, 13), large=range(13, 16))
# section 6, on the reference: close under 1 point, medium 10 to 16, large over 25
IN_RANGE = dict(close=lambda x: x < 0.01, medium=lambda x: 0.10 <= x <= 0.16, large=lambda x: x > 0.25)
NAMES = list(rules.RULES)
SPREAD_BAR = 0.179
NAMED = ("skillcheck", "vally", "any_difference", "paired_t")        # test 2
FINDINGS = {
    1: "most evals of 18 runs miss a real gain",
    2: "the rule used to judge an eval matters more than how its runs are split between tasks and repeats",
    3: "adding runs helps more than splitting them better",
    4: "with 18 runs, nine tasks tried once are narrowly better than three tasks tried three times"}
ABOVE = ("This second check doesn't test whether any skill works. We expected the first three findings to hold, "
         "so seeing them hold adds only a little confidence.")
FROM = "a second set of recorded runs, from coding agents that were given no skills"
SENTENCE = {
    "holds": "This finding also holds on " + FROM + ": {}.",
    "fails": "This finding did not hold on " + FROM + ": {}. Treat it as shown only for SkillsBench.",
    "unsettled": "The second set of recorded runs can't settle this finding: {}."}
REVERSES = "On the second set of runs the advice reverses: three tasks tried three times are the better choice."
TRADE_OFF = "On the second set of runs we can't recommend either layout, because each is better at one thing."
ADD_SPREAD = "This answer depends on how much a gain varies from task to task, which these runs can't tell us."
ADD_SMALL = "The advantage is small."
ADD_PLANTED = "The planted gains varied less from task to task here than in the first study."


def rng(part, number=0, layout=0, spread=0, lift=0):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([SEED, part, number, layout, spread, lift])))


def cell(layout):
    return f"{layout[0]}x{layout[1]}"


def number_of(layout):
    return LAYOUTS.index(layout)+1


def scenario(spread, lift, layout):
    return f"{'D' if lift else 'B'}|{spread}|{lift:.2f}|{cell(layout)}"


# ---------------------------------------------------------------- data
def one_decimal(numerator, denominator):
    return float((Decimal(numerator)/Decimal(denominator)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def data_row(number, solved):
    """Section 3's check. solved: tasks solved in each of the 10 runs."""
    found = [one_decimal(100*sum(solved), TASKS*RUNS), one_decimal(100*min(solved), TASKS),
             one_decimal(100*max(solved), TASKS)]
    published = list(second_fetch.SETTINGS[number][1])
    others = [n for n, (_, row) in second_fetch.SETTINGS.items() if n != number and list(row) == found]
    status = "matches" if found == published else "another row" if others else "mismatch"
    return dict(found=found, published=published, status=status, other_rows=others if status == "another row" else [])


def build(raw, data, manifest=None):
    """The reports under raw, by the file rule, as one 0/1 string of 10 runs per task for each setting."""
    raw = Path(raw)
    local = [p.relative_to(raw).as_posix() for p in raw.rglob("*.json")]
    found = second_fetch.reports(local)
    chosen = [paths[0] for runs in found.values() for paths in runs.values() if len(paths) == 1]
    if manifest:
        listed = {r["path"]: r["sha256"] for r in json.loads(Path(manifest).read_text(encoding="utf-8"))["files"]}
        if set(chosen) != set(listed) or any(
                hashlib.sha256((raw/p).read_bytes()).hexdigest() != listed[p] for p in chosen):
            raise SystemExit("the reports under raw are not the ones in the file list")
    read = {p: json.loads((raw/p).read_bytes()) for p in chosen}
    tasks = sorted({i for report in read.values() for key, ids in report.items() if key.endswith("_ids") for i in ids})
    if len(tasks) != TASKS:
        raise SystemExit(f"the reports name {len(tasks)} task ids, not {TASKS}")
    settings, check = {}, {}
    for number, (folder, _) in second_fetch.SETTINGS.items():
        runs = found[folder]
        missing = [run for run, paths in runs.items() if len(paths) != 1]
        if missing:
            check[str(number)] = dict(status="missing report", runs=missing)
            continue
        arrays = {}
        for label in ("resolved", "error"):
            sets = [set(read[runs[run][0]][f"{label}_ids"]) for run in range(RUNS)]
            arrays[label] = ["".join("1" if t in s else "0" for s in sets) for t in tasks]
        row = data_row(number, [sum(s[run] == "1" for s in arrays["resolved"]) for run in range(RUNS)])
        check[str(number)] = row
        if row["status"] != "another row":
            settings[str(number)] = arrays
    text = json.dumps(dict(tasks=tasks, settings=settings, check=check), sort_keys=True, separators=(",", ":"))
    Path(data).parent.mkdir(parents=True, exist_ok=True)
    Path(data).write_bytes(gzip.compress(text.encode("utf-8"), mtime=0))
    return check


def load(data):
    document = json.loads(gzip.decompress(Path(data).read_bytes()))
    matrix = lambda rows: np.array([[c == "1" for c in row] for row in rows], np.int8)
    settings = {int(n): {k: matrix(v) for k, v in s.items()} for n, s in document["settings"].items()}
    return document["tasks"], settings, document["check"]


def one_setting_pool(number, passes, runs=RUNS):
    return draws.Pool(number, str(number), {i: (k, runs, 0, 0) for i, k in enumerate(passes.tolist())})


def pair_pool(number, lower, higher, runs=RUNS):
    return draws.Pool(number, str(number), {i: (a, runs, b, runs) for i, (a, b)
                                            in enumerate(zip(lower.tolist(), higher.tolist()))})


# ---------------------------------------------------------------- draws of check 2
def pick_runs(gen, evals, k, apart):
    """Run numbers of the two arms, one set per eval. apart: both arms come from one setting and never share a run."""
    if apart:
        order = np.argsort(gen.random((evals, RUNS)), axis=1)
        return order[:, :k], order[:, k:2*k]
    return tuple(np.argsort(gen.random((evals, RUNS)), axis=1)[:, :k] for _ in range(2))


def whole_runs(gen, with_matrix, without_matrix, evals, layout, apart, p=None, spread=None, lift=0.0):
    """Each arm uses the same k run numbers for all its tasks. Returns w, wo, tasks, effects."""
    T, k = layout
    tasks = draws.draw_tasks(gen, evals, len(with_matrix), T)
    e = None if spread is None else draws.effects(gen, evals, p, spread, lift)
    with_runs, without_runs = pick_runs(gen, evals, k, apart)
    w = with_matrix[tasks[:, :, None], with_runs[:, None, :]]
    wo = without_matrix[tasks[:, :, None], without_runs[:, None, :]]
    if e is not None:
        w = draws.flip(gen, w, np.take_along_axis(e, tasks, axis=1), p[tasks])
    return w, wo, tasks, e


# ---------------------------------------------------------------- scoring
def totals(w, wo):
    return w.sum(axis=(1, 2), dtype=np.int64)-wo.sum(axis=(1, 2), dtype=np.int64)


def score(w, wo):
    """Verdict counts per rule, and the distinct patterns of the eight verdicts on one eval with their counts."""
    T, k = w.shape[1], w.shape[2]
    names = [n for n in NAMES if not (n == "harness" and T > 20)]          # section 5
    speaking = replay_run.speaking({n: rules.RULES[n] for n in names}, T, k)
    codes = np.zeros((len(w), len(NAMES)), np.int8)
    table = {}
    for i, name in enumerate(NAMES):
        if name not in speaking:
            table[name] = "cannot speak" if name in names else "not run"
            continue
        codes[:, i] = np.concatenate([speaking[name](w[a:a+CHUNK], wo[a:a+CHUNK]) for a in range(0, len(w), CHUNK)])
        table[name] = {label: int((codes[:, i] == value).sum())
                       for label, value in (("helps", rules.HELPS), ("harms", rules.HARMS), ("nothing", rules.NOTHING))}
    patterns, counts = np.unique(codes, axis=0, return_counts=True)
    return dict(rules=table, patterns=np.column_stack([patterns.astype(np.int64), counts]).tolist())


def cutoff(diffs, n):
    """Smallest total t for which "total above t" occurs in at most 2.5% of the evals; the cutoff is t/n."""
    ordered = np.sort(diffs)
    allowed = len(ordered)*25//1000
    t = int(ordered[len(ordered)-1-allowed])
    return dict(total=t, runs_per_arm=n, cutoff=t/n)


def part_p_entry(w, wo, e, p, lift, cut=None):
    entry = score(w, wo)
    entry["effects"] = replay_run.effect_figures(e, p)
    seen = totals(w, wo)/(w.shape[1]*w.shape[2])
    se = seen.std(ddof=1)/math.sqrt(len(seen))
    entry["gate2"] = [float(np.abs(e.mean(axis=1)-lift).max()), float(abs(seen.mean()-lift)/se) if se else 0.0]
    if cut:
        entry["above_cutoff"] = int((totals(w, wo) > cut["total"]).sum())
    return entry


# ---------------------------------------------------------------- one setting
def p_plan(layouts_b_central, full=False):
    """(spread, lift, layout) of part P. full: the main run; else what the tests use."""
    out = [("central", 0.0, l) for l in layouts_b_central]
    if full:
        out += [(s, 0.20, l) for s in ("central", "none") for l in LAYOUTS]
    else:
        out += [("central", 0.20, l) for l in TEST_LAYOUTS]
    out += [(s, lift, l) for s in ("low", "high") for lift in (0.0, 0.20) for l in EIGHTEEN]
    return out


def part_p(part, number, pool, matrix, evals, plan, cuts=None, whole=False):
    out = {}
    for spread, lift, layout in plan:
        if lift and not draws.reachable(pool.p, lift):
            continue
        gen = rng(part, number, number_of(layout), SPREAD_CODE[spread], LIFT_CODE[lift])
        if whole:
            w, wo, _, e = whole_runs(gen, matrix, matrix, evals, layout, True, pool.p, SPREAD_VALUE[spread], lift)
        else:
            w, wo, _, e = draws.placebo(gen, pool, evals, *layout, spread=SPREAD_VALUE[spread], lift=lift)
        cut = cuts[cell(layout)] if cuts and spread == "central" and not lift else None
        out[scenario(spread, lift, layout)] = part_p_entry(w, wo, e, pool.p, lift, cut)
    return out


def gate1_exact(passes, T=9):
    """Chance that the arms' totals differ upwards in part S at T x 1, from the pass counts alone."""
    table = np.zeros((T+1, 2*T+1))
    table[0, T] = 1.0
    for k in passes.tolist():
        q = k*(RUNS-k)/(RUNS*(RUNS-1))                      # one run passes and the other does not
        moved = table[:-1]*(1-2*q)
        moved[:, 1:] += table[:-1, :-1]*q
        moved[:, :-1] += table[:-1, 1:]*q
        table[1:] += moved
    return float(table[T, T+1:].sum()/comb(len(passes), T))


def setting_job(number, resolved, errors, django, evals):
    passes = resolved.sum(axis=1, dtype=np.int64)
    pool = one_setting_pool(number, passes)
    out = dict(number=number, passed_0=int((passes == 0).sum()), passed_10=int((passes == RUNS).sum()),
               reachable=draws.reachable(pool.p, 0.20))
    cuts, out["S"] = {}, {}
    for layout in LAYOUTS:
        w, wo, _, _ = draws.placebo(rng(S, number, number_of(layout)), pool, evals, *layout)
        out["S"][cell(layout)] = score(w, wo)
        w, wo, _, _ = draws.placebo(rng(CUTOFF_P, number, number_of(layout)), pool, evals, *layout)
        cuts[cell(layout)] = cutoff(totals(w, wo), layout[0]*layout[1])
    out["cutoffs"] = cuts
    exact = gate1_exact(passes)
    counts = out["S"]["9x1"]["rules"]["any_difference"]
    out["gate1"] = dict(exact=exact, helps=counts["helps"]/evals, harms=counts["harms"]/evals)
    if number in TEMP0:
        out["check1"] = part_p(10+P, number, pool, resolved, evals, p_plan(LAYOUTS), cuts)
        return out
    out["P"] = part_p(P, number, pool, resolved, evals, p_plan(LAYOUTS, full=True), cuts)
    plan = p_plan(EIGHTEEN)
    out["check2"] = part_p(20+P, number, pool, resolved, evals, plan, whole=True)
    out["left_out"] = {}
    for check, keep in ((3, ~django), (4, ~errors.any(axis=1))):
        sub = one_setting_pool(number, passes[keep])
        out[f"check{check}"] = part_p(10*check+P, number, sub, resolved[keep], evals, plan) if keep.any() else {}
        out["left_out"][str(check)] = int((~keep).sum())
    return out


# ---------------------------------------------------------------- one pair
def pair_job(number, lower, higher, errors, django, evals):
    """lower, higher: (tasks, runs) 0/1 pass matrices. errors: tasks in error_ids in any run of either setting."""
    lo, hi = lower.sum(axis=1, dtype=np.int64), higher.sum(axis=1, dtype=np.int64)
    pool = pair_pool(number, lo, hi)
    _, variance, _ = planning.per_task(pool)                # p(1 - p)/9 of both arms, summed
    out = dict(number=number, higher=PAIRS[number][0], lower=PAIRS[number][1],
               reference=float((hi-lo).sum()/(len(lo)*RUNS)), error=float(math.sqrt(variance.sum())/len(lo)),
               spread=planning.figures(pool)["spread"]["central"], R={}, cutoffs={})
    lower_pool = one_setting_pool(PAIRS[number][1], lo)
    for layout in LAYOUTS:
        w, wo, _, _ = draws.placebo(rng(CUTOFF_R, number, number_of(layout)), lower_pool, evals, *layout)
        cut = out["cutoffs"][cell(layout)] = cutoff(totals(w, wo), layout[0]*layout[1])
        w, wo, _ = draws.real(rng(R, number, number_of(layout)), pool, evals, *layout)
        entry = out["R"][cell(layout)] = score(w, wo)
        entry["above_cutoff"] = int((totals(w, wo) > cut["total"]).sum())
    T, k = 9, 1
    gen = rng(REPEATED, number, number_of((T, k)))
    tasks = draws.draw_tasks(gen, evals, len(lo), T)
    a = draws.draw_trials(gen, hi[tasks], pool.n1[tasks], 2)
    b = draws.draw_trials(gen, lo[tasks], pool.n0[tasks], 2)
    out["different_verdicts"] = {n: int((rule(a[..., :1], b[..., :1]) != rule(a[..., 1:], b[..., 1:])).sum())
                                 for n, rule in replay_run.speaking(rules.RULES, T, k).items()}
    if number <= 15:
        half = pair_pool(number, lower[:, :5].sum(axis=1), higher[:, :5].sum(axis=1), runs=5)
        reference = float((higher[:, 5:].sum()-lower[:, 5:].sum())/(5*len(lo)))
        out["check5"] = dict(reference=reference, layouts={})
        for layout in LAYOUTS:
            w, wo, _ = draws.real(rng(50+R, number, number_of(layout)), half, evals, *layout)
            table = score(w, wo)["rules"]
            wrong = "harms" if reference > 0 else "helps"
            out["check5"]["layouts"][cell(layout)] = {
                n: c if isinstance(c, str) else (c[wrong]/evals if reference else None) for n, c in table.items()}
    if number in GROUPS["medium"]:
        out["check2"], out["left_out"] = {}, {}
        for layout in TEST_LAYOUTS:
            w, wo, _, _ = whole_runs(rng(20+R, number, number_of(layout)), higher, lower, evals, layout, False)
            out["check2"][cell(layout)] = score(w, wo)
        for check, keep in ((3, ~django), (4, ~errors)):
            sub = pair_pool(number, lo[keep], hi[keep])
            out[f"check{check}"] = {}
            for layout in TEST_LAYOUTS:
                w, wo, _ = draws.real(rng(10*check+R, number, number_of(layout)), sub, evals, *layout)
                out[f"check{check}"][cell(layout)] = score(w, wo)
            out["left_out"][str(check)] = int((~keep).sum())
    return out


# ---------------------------------------------------------------- the four tests
def resampled(entry, gen, evals):
    """(1 + RESAMPLES, rules) counts of "helps" and of "harms": the observed evals first, then the resamples."""
    patterns = np.array(entry["patterns"], np.int64)
    codes, counts = patterns[:, :-1], patterns[:, -1]
    many = np.vstack([counts, gen.multinomial(evals, counts/evals, size=RESAMPLES)])
    return many @ (codes == rules.HELPS), many @ (codes == rules.HARMS)


def quantity(values, mark, below=False):
    """values: the point figure first, then the resamples. below: the finding needs the quantity under the mark."""
    low, high = np.quantile(values[1:], [0.025, 0.975])
    right = high < mark if below else low > mark
    wrong = low >= mark if below else high <= mark
    return dict(point=float(values[0]), low=float(low), high=float(high),
                result="holds" if right else "fails" if wrong else "unsettled")


def combined(quantities, complete):
    results = [q["result"] for q in quantities.values()]
    if "fails" in results:
        return "fails"
    return "holds" if complete and results and set(results) == {"holds"} else "unsettled"


def tests_1_to_3(test, sources, gen, evals):
    """sources: part name -> list over settings or pairs, ascending, of {cell: entry}."""
    layouts = EIGHTEEN if test in (1, 2) else TEST_LAYOUTS
    quantities, complete = {}, True
    for part, units in sources.items():
        units = [u for u in units if all(cell(l) in u for l in layouts)]
        if not units:
            complete = False
            continue
        drawn = [{l: resampled(u[cell(l)], gen, evals) for l in layouts} for u in units]
        n = len(units)*evals
        helps = {l: sum(d[l][0] for d in drawn) for l in layouts}
        if test == 1:
            for l in EIGHTEEN:
                share = helps[l][:, NAMES.index("skillcheck")]/n
                quantities[f"{part} {cell(l)}"] = quantity(share, 0.5, below=True)
        elif test == 2:
            false = {l: helps[l]+sum(d[l][1] for d in drawn) for l in layouts}
            for label, named in (("all four rules", NAMED),
                                 ("without any positive difference", [r for r in NAMED if r != "any_difference"])):
                at = [NAMES.index(r) for r in named]
                pairs = list(itertools.combinations(at, 2))
                by_rule = sum(np.abs(false[l][:, a]-false[l][:, b]) for a, b in pairs for l in EIGHTEEN)
                by_layout = sum(np.abs(false[EIGHTEEN[0]][:, r]-false[EIGHTEEN[1]][:, r]) for r in at)
                gaps = len(pairs)*len(EIGHTEEN)
                quantities[label] = quantity((by_rule*len(at)-by_layout*gaps)/(gaps*len(at)*n), 0.0)
        else:
            i = NAMES.index("skillcheck")
            a, b, more = (helps[l][:, i] for l in TEST_LAYOUTS)
            quantities[part] = quantity((more-np.maximum(a, b)-np.abs(a-b))/n, 0.0)
    return dict(result=combined(quantities, complete), quantities=quantities)


def test_4(units, evals):
    """units: per setting {scenario|cell: entry} of part P. The decision is replay_run.headline."""
    decisions = replay_run.headline([dict(P=u) for u in units], "P", evals)
    spreads = {}
    for spread in replay_run.SPREADS:
        d = decisions[spread]
        if not d.get("setups"):
            spreads[spread] = dict(setups=0, verdict="unsettled")
            continue
        rate = {k: v[0] for k, v in d["rates"].items()}
        verdict = "9x1" if d["recommend"] == "9x1" else "3x3" if d["recommend"] == "3x3" \
            else "trade-off" if d["rule"] == 2 else "unsettled"
        net = 100*((rate["false 3x3"]-rate["false 9x1"])-(rate["correct 3x3"]-rate["correct 9x1"]))
        spreads[spread] = dict(d, verdict=verdict, net_advantage_of_9x1=net)
    verdict = spreads["central"]["verdict"]
    result = {"9x1": "holds", "unsettled": "unsettled"}.get(verdict, "fails")
    return dict(result=result, spreads=spreads)


def four_tests(settings_p, pairs_r, evals, check=0):
    """pairs_r is None when only part P is judged (check 1)."""
    out = {}
    for test in (1, 2, 3):
        lift, layouts = (0.0, EIGHTEEN) if test == 2 else (0.20, TEST_LAYOUTS)
        sources = dict(P=[{cell(l): u[scenario("central", lift, l)] for l in layouts
                           if scenario("central", lift, l) in u} for u in settings_p])
        if pairs_r is not None and test != 2:
            sources["R"] = pairs_r
        out[str(test)] = tests_1_to_3(test, sources, rng(INTERVALS+10*check, test), evals)
    out["4"] = test_4(settings_p, evals)
    return out


def sentences(tests, planted_spread):
    """Section 8. planted_spread: the realised central spread with no average effect at 3 x 3, over the main roster."""
    out = {}
    for n in (1, 2, 3):
        out[str(n)] = [SENTENCE[tests[str(n)]["result"]].format(FINDINGS[n])]
    spreads = tests["4"]["spreads"]
    central = spreads["central"]
    text = {"9x1": SENTENCE["holds"].format(FINDINGS[4]), "3x3": REVERSES, "trade-off": TRADE_OFF,
            "unsettled": SENTENCE["unsettled"].format(FINDINGS[4])}
    out["4"] = [text[central["verdict"]]]
    if len({text[s["verdict"]] for s in spreads.values()}) > 1:
        out["4"].append(ADD_SPREAD)
    if central["verdict"] in ("9x1", "3x3"):
        net = central["net_advantage_of_9x1"]*(1 if central["verdict"] == "9x1" else -1)
        if net < 5:
            out["4"].append(ADD_SMALL)
    if planted_spread is not None and planted_spread < SPREAD_BAR:
        out["2"].append(ADD_PLANTED)
        out["4"].append(ADD_PLANTED)
    return dict(above=ABOVE, findings={k: " ".join(v) for k, v in out.items()})


# ---------------------------------------------------------------- the run
def saved_job(args):
    """One setting or pair, kept on disk under its stamp so that a stopped run resumes."""
    function, arguments, path, stamp = args
    path = Path(path)
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved["stamp"] == stamp:
            return saved["unit"]
    unit = json.loads(json.dumps(function(*arguments)))     # the same types as after a reload
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(dict(stamp=stamp, unit=unit)), encoding="utf-8")
    temporary.replace(path)
    return unit


def md5(path):
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


def code_hash():
    files = [ROOT/"scripts"/"second_dataset.py", ROOT/"scripts"/"replay_run.py", ROOT/"tools"/"s2_reanalysis.py",
             *sorted((ROOT/"replay").glob("*.py"))]
    return hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()


def means(units, evals):
    """Equal-weight mean over units of each rule's shares, per scenario or layout."""
    out = {}
    for key in sorted({k for u in units for k in u}):
        have = [u[key] for u in units if key in u]
        row = dict(units=len(have), rules={})
        for name in NAMES:
            counts = [e["rules"][name] for e in have]
            if isinstance(counts[0], str):
                row["rules"][name] = counts[0]
                continue
            row["rules"][name] = {label: sum(c[label] for c in counts)/(len(counts)*evals)
                                  for label in ("helps", "harms", "nothing")}
        if "effects" in have[0]:
            row["spread"] = float(np.mean([e["effects"][1] for e in have]))
        if "above_cutoff" in have[0]:
            row["above_cutoff"] = sum(e["above_cutoff"] for e in have)/(len(have)*evals)
        out[key] = row
    return out


def bare(unit):
    """The unit without its verdict patterns and the figures of gate 2. Gate 1 stays."""
    if isinstance(unit, dict):
        return {k: bare(v) for k, v in unit.items() if k not in ("patterns", "gate2")}
    return unit


def gate1_errors(gate, evals):
    """The larger of the "helps" and "harms" distances from the exact share, in standard errors of that share."""
    q = gate["exact"]
    se = math.sqrt(q*(1-q)/evals)
    gap = max(abs(gate[k]-q) for k in ("helps", "harms"))
    return gap/se if se else 0.0 if gap == 0 else 1e9


def gate_figures(settings, evals):
    entries = [e for s in settings.values() for key in ("P", "check1", "check2", "check3", "check4")
               for e in s.get(key, {}).values()]
    gap = max((max(abs(s["gate1"][k]-s["gate1"]["exact"]) for k in ("helps", "harms")) for s in settings.values()),
              default=None)
    errors = max((gate1_errors(s["gate1"], evals) for s in settings.values()), default=None)
    planted = max((e["gate2"][0] for e in entries), default=None)
    z = max((e["gate2"][1] for e in entries), default=None)
    return {"1": dict(passed=errors is not None and errors <= 4, largest_gap=gap, largest_standard_errors=errors),
            "2": dict(passed=bool(entries) and planted <= 0.001 and z <= 5, largest_planted_error=planted,
                      largest_standard_errors=z)}


def rises(settings_p, pairs_r, evals):
    """Beside test 3: "helps" at 30 runs and more, minus the better 18-run layout."""
    i = "skillcheck"
    out = {}
    for part, units, key in (("P", settings_p, lambda l: scenario("central", 0.20, l)), ("R", pairs_r, cell)):
        units = [u for u in units if key(EIGHTEEN[0]) in u]
        if units:
            share = lambda l: sum(u[key(l)]["rules"][i]["helps"] for u in units)/(len(units)*evals)
            out[part] = {cell(l): share(l)-max(share(x) for x in EIGHTEEN) for l in LAYOUTS[2:]}
    return out


def study(data_check, settings, pairs, evals):
    """Everything the output holds apart from the header."""
    main = [settings[n] for n in MAIN if n in settings]
    temp0 = [settings[n] for n in TEMP0 if n in settings]
    medium = [pairs[n] for n in GROUPS["medium"] if n in pairs]
    settings_p = [s["P"] for s in main]
    pairs_r = [p["R"] for p in medium]
    tests = four_tests(settings_p, pairs_r, evals)
    planted = [s["P"][scenario("central", 0.0, (3, 3))]["effects"][1] for s in main]
    planted = float(np.mean(planted)) if planted else None
    checks = {"1": four_tests([s["check1"] for s in temp0], None, evals, 1)}
    for c in (2, 3, 4):
        checks[str(c)] = four_tests([s[f"check{c}"] for s in main], [p[f"check{c}"] for p in medium], evals, c)
    checks["5"] = {str(n): p["check5"] for n, p in pairs.items() if "check5" in p}
    for n, p in pairs.items():
        group = next((g for g, numbers in GROUPS.items() if n in numbers), None)
        p["group"] = group
        p["outside_group_range"] = bool(group) and not IN_RANGE[group](abs(p["reference"]))
        p["published_gap"] = round(second_fetch.SETTINGS[p["higher"]][1][0]-second_fetch.SETTINGS[p["lower"]][1][0], 1)
    summary = dict(
        S=dict(main=means([s["S"] for s in main], evals), temperature_0=means([s["S"] for s in temp0], evals)),
        P=means(settings_p, evals),
        P_temperature_0=means([s["check1"] for s in temp0], evals),
        R={g: means([pairs[n]["R"] for n in numbers if n in pairs], evals) for g, numbers in GROUPS.items()},
        rises_from_18_runs=rises(settings_p, pairs_r, evals))
    return dict(
        data_check=data_check,
        left_out=dict(settings=[n for n in second_fetch.SETTINGS if n not in settings],
                      pairs=[n for n in PAIRS if n not in pairs],
                      no_20_points=[n for n, s in settings.items() if not s["reachable"]]),
        tests=tests, sentences=sentences(tests, planted), planted_spread_at_3x3=planted, checks=checks,
        gates=gate_figures(settings, evals), summary=summary,
        settings={str(n): bare(s) for n, s in settings.items()},
        pairs={str(n): bare({k: v for k, v in p.items() if k != "check5"}) for n, p in pairs.items()})


def run(data, out, evals=EVALS, workers=2, parts=PARTS):
    ids, arrays, data_check = load(data)
    django = np.array([t.startswith("django__") for t in ids])
    head = dict(rules_md5=md5(RULES_FILE), data_md5=md5(data), evals=evals, numpy=np.__version__,
                scipy=scipy.__version__, commit=replay_run.git("log", "-1", "--format=%H", "--", *CODE_PATHS))
    stamp = dict(data=head["data_md5"], rules=head["rules_md5"], code=code_hash(), evals=evals)
    jobs = [(setting_job, (n, a["resolved"], a["error"], django, evals), str(Path(parts)/f"setting-{n:02d}.json"), stamp)
            for n, a in sorted(arrays.items())]
    jobs += [(pair_job, (m, arrays[lo]["resolved"], arrays[hi]["resolved"],
                         (arrays[lo]["error"] | arrays[hi]["error"]).any(axis=1), django, evals),
              str(Path(parts)/f"pair-{m:02d}.json"), stamp)
             for m, (hi, lo) in PAIRS.items() if hi in arrays and lo in arrays]
    if workers > 1:
        with ProcessPoolExecutor(workers) as executor:
            units = list(executor.map(saved_job, jobs))
    else:
        units = [saved_job(j) for j in jobs]
    settings = {u["number"]: u for j, u in zip(jobs, units) if j[0] is setting_job}
    pairs = {u["number"]: u for j, u in zip(jobs, units) if j[0] is pair_job}
    document = dict(header=head, **replay_run.fixed(study(data_check, settings, pairs, evals)))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(document, sort_keys=True, separators=(",", ":"))+"\n", encoding="utf-8",
                         newline="\n")
    return document


def print_check(check):
    for number, (folder, _) in second_fetch.SETTINGS.items():
        row = check[str(number)]
        print(f"{number:>2} {folder:<48} {row.get('published', '')} {row.get('found', '')} {row['status']}")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--build", action="store_true")
    p.add_argument("--raw", default=str(second_fetch.RAW))
    p.add_argument("--files", default=str(second_fetch.FILES))
    p.add_argument("--data", default=str(DATA))
    p.add_argument("--out", default=str(OUT))
    p.add_argument("--parts", default=str(PARTS))
    p.add_argument("--evals", type=int, default=EVALS)
    p.add_argument("--workers", type=int, default=2)
    a = p.parse_args(argv)
    if a.build:
        print_check(build(a.raw, a.data, a.files or None))
        return 0
    if replay_run.git("status", "--porcelain", "--", *CODE_PATHS):
        print("uncommitted changes in the code or rules: commit before a run")
        return 2
    start = time.time()
    document = run(a.data, a.out, a.evals, a.workers, a.parts)
    for n, test in document["tests"].items():
        print(f"test {n}: {test['result']}")
    print(*document["sentences"]["findings"].values(), sep="\n")
    for n, gate in document["gates"].items():
        print(f"gate {n}: {'PASS' if gate['passed'] else 'FAIL'} {gate}")
    print(hashlib.sha256(Path(a.out).read_bytes()).hexdigest(), a.out)
    print(f"{time.time()-start:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
