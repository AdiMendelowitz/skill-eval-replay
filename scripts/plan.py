"""What the published replay says about an eval of a given size. Reads expected/replay-core.json; simulates nothing.

  uv run python -m scripts.plan --runs 18 --lift 0.20 [--rule skillcheck] [--task-cost X --run-cost Y] [--json]
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

import argparse
import json
import statistics

from replay.planning import best_repeats

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT/"expected"/"replay-core.json"
RULES = ("skillcheck", "dotnet", "vally", "agent_skill_eval", "harness", "nvidia", "any_difference", "paired_t",
         "evalstats")
LIFTS = (0.10, 0.20)
NO_RECOMMENDATION = "No recommendation: the study rules fix one comparison in advance."
LAST_LINE = "One benchmark, curated skills across tasks, at most 3 repeats."


def layout_row(document, cell, lift, rule):
    """One T x k layout: a dict of rates, a status text, or None when the results hold no data for it."""
    main = document["summary"]["main"]
    false_key, correct_key = f"B|central|0.00|{cell}", f"D|central|{lift:.2f}|{cell}"
    if false_key not in main or correct_key not in main:
        return None
    status = main[false_key]["rules"][rule]
    if isinstance(status, str):
        return dict(layout=cell, status=status)
    # PREREG section 5 D: both averages over the setups that have both scenarios, from the per-setup counts.
    usable = [s for s in document["setups"] if false_key in s["core"] and correct_key in s["core"]]
    evals = document["header"]["evals"]
    mean = lambda key, *fields: sum(s["core"][key]["rules"][rule][f] for s in usable for f in fields)/evals/len(usable)
    return dict(layout=cell, setups=len(usable), false_verdicts=mean(false_key, "helps", "harms"),
                correct_helps=mean(correct_key, "helps"), no_verdict=mean(correct_key, "nothing"))


def repeats(document, task_cost, run_cost):
    if not document["summary"]["planning_check"]["passed"]:
        return dict(withheld="the planning check failed, so PREREG section 6 forbids publishing the formula")
    best, no_limit = [], []
    for s in document["setups"]:
        k = best_repeats(task_cost, run_cost, float(s["planning"]["sigma2"]), float(s["planning"]["tau2"]))
        no_limit.append(s["name"]) if k is None else best.append(k)
    out = dict(setups=len(best), no_limit=no_limit)
    if best:
        out.update(median=statistics.median(best), low=min(best), high=max(best))
    return out


def plan(document, runs, lift, rule="skillcheck", task_cost=None, run_cost=None):
    if runs <= 0 or runs % 2:
        raise ValueError(f"--runs counts both arms, so it must be a positive even number, not {runs}")
    if lift not in LIFTS:
        raise ValueError(f"only lifts 0.10 and 0.20 exist, not {lift}")
    if (task_cost is None) != (run_cost is None):
        raise ValueError("give both --task-cost and --run-cost, or neither")
    if task_cost is not None and not (0 < task_cost < float("inf") and 0 < run_cost < float("inf")):
        raise ValueError("both costs must be positive numbers")
    half = runs//2
    out = dict(runs=runs, lift=lift, rule=rule, layouts=[], no_data=[])
    for k in range(1, half + 1):
        if half % k:
            continue
        cell = f"{half//k}x{k}"
        row = layout_row(document, cell, lift, rule)
        out["layouts"].append(row) if row else out["no_data"].append(cell)
    out["layouts"].sort(key=lambda r: int(r["layout"].split("x")[0]))
    out["recommendation"] = None
    if (runs, lift, rule) == (18, 0.20, "skillcheck"):
        headline = document["summary"]["headline"]["main"]
        out["recommendation"] = dict(layout=headline["central"]["recommend"],
                                     spread_dependent=headline["spread_dependent"])
    if task_cost is not None:
        out["best_repeats"] = repeats(document, task_cost, run_cost)
    out["limit"] = LAST_LINE
    return out


def render(result):
    pct = lambda x: f"{100*x:.1f}%"
    half = result["runs"]//2
    lines = [f"{result['runs']} runs: {half} with the skill and {half} without. Rule: {result['rule']}. "
             f"Planted lift: {round(100*result['lift'])} points. Central spread.", "",
             f"{'tasks x repeats':<17}{'false verdicts':>15}{'correct helps':>15}{'no verdict':>12}{'setups':>8}"]
    for r in result["layouts"]:
        if "status" in r:
            lines.append(f"{r['layout']:<17}{r['status']}")
        else:
            lines.append(f"{r['layout']:<17}{pct(r['false_verdicts']):>15}{pct(r['correct_helps']):>15}"
                         f"{pct(r['no_verdict']):>12}{r['setups']:>8}")
    lines.append("")
    lines.append("false verdicts: at zero average lift. correct helps and no verdict: at the planted lift.")
    if result["no_data"]:
        lines.append(f"No data for: {', '.join(result['no_data'])}.")
    recommendation = result["recommendation"]
    if recommendation is None:
        lines.append(NO_RECOMMENDATION)
    else:
        spread = "yes" if recommendation["spread_dependent"] else "no"
        lines.append(f"Recommendation: {recommendation['layout'] or 'neither layout'} (spread-dependent: {spread}).")
    best = result.get("best_repeats")
    if best:
        if "withheld" in best:
            lines.append(f"No best-repeats figure: {best['withheld']}.")
        else:
            if best["setups"]:
                lines.append(f"Best repeats per arm: median {best['median']:g}, range {best['low']} to {best['high']}, "
                             f"over {best['setups']} setups.")
            if best["no_limit"]:
                lines.append(f"No limit (tau squared is 0) in: {', '.join(best['no_limit'])}.")
            lines.append("The cost is per task and per pair of runs: a new task costs --task-cost before any run, "
                         "and one run with plus one without costs --run-cost.")
    lines.append(result["limit"])
    return "\n".join(lines) + "\n"


def main(argv=None, results=RESULTS):
    p = argparse.ArgumentParser(prog="plan")
    p.add_argument("--runs", type=int, required=True, help="agent runs in the whole eval, both arms")
    p.add_argument("--lift", type=float, required=True, help="0.10 or 0.20")
    p.add_argument("--rule", choices=RULES, default="skillcheck")
    p.add_argument("--task-cost", type=float)
    p.add_argument("--run-cost", type=float)
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        result = plan(json.loads(Path(results).read_text(encoding="utf-8")), a.runs, a.lift, a.rule, a.task_cost,
                      a.run_cost)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1) + "\n" if a.json else render(result), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
