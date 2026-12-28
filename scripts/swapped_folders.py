"""Two source folders of the second dataset are probably swapped (settings 2 and 11): the evidence, and what the stored
counts give if they are exchanged.

  uv run python -m scripts.swapped_folders     writes expected/swapped-folders.json

Added after the results. It is not in the rules (docs/PREREG-2.md) and it can't change a result or a fixed sentence.
It reads only the stored files and draws nothing at random. Tests 1 to 3 are worked out for the planted gains only and
without intervals, because the results file doesn't store the verdict of each eval.
"""
import sys
sys.dont_write_bytecode = True
import itertools
import json
import re

import numpy as np

from scripts import replay_run, second_dataset as sd, second_fetch

OUT = replay_run.ROOT/"expected"/"swapped-folders.json"
MAIN = list(sd.MAIN)
TEMP0 = list(sd.TEMP0)
EXCHANGE = {2: 11, 11: 2}
GROUPS = dict(registered=dict(main=MAIN, temperature_0=TEMP0),
              exchanged=dict(main=[EXCHANGE.get(n, n) for n in MAIN],
                             temperature_0=[EXCHANGE.get(n, n) for n in TEMP0]))
# the temperature the rules give each of the other five r2e-gym folders
TEMPERATURE = {4: 0.6, 5: 1.0, 6: 0.2, 10: 0.0, 12: 0.0}
CORRELATED = ((2, 5), (2, 8), (11, 8), (11, 5))


def names(files):
    """What the 10 report names of each folder say."""
    of = {n: [r["path"].split("/")[2] for r in files if r["path"].split("/")[0] == folder]
          for n, (folder, _) in second_fetch.SETTINGS.items()}
    out = {str(n): dict(reports=len(of[n]), r2egym=sum("r2egym" in x for x in of[n]),
                        temp_0=sum("temp_0.0" in x for x in of[n]),
                        starts_nano_agent=sum(x.startswith("nano-agent") for x in of[n])) for n in EXCHANGE}
    for n, wanted in TEMPERATURE.items():
        found = [re.search(r"temp_(\d+\.\d+)", x) for x in of[n]]
        out[str(n)] = dict(reports=len(of[n]), label_temperature=sum(bool(m) and float(m[1]) == wanted for m in found))
    return out


def correlations(data):
    """Pearson correlation over the tasks of the two settings' pass rates."""
    settings = sd.load(data)[1]
    rate = {n: s["resolved"].mean(axis=1) for n, s in settings.items()}
    return {f"{a}-{b}": float(np.corrcoef(rate[a], rate[b])[0, 1]) for a, b in CORRELATED}


def unit(doc, n):
    """The stored part P evals of a setting: under P for the main roster, under check1 for temperature 0."""
    return doc["settings"][str(n)]["P" if n in MAIN else "check1"]


def count(units, scenario, rule, fields):
    return sum(u[scenario]["rules"][rule][f] for u in units for f in fields)


def test_4(units, evals):
    """sd.test_4, with the saving and the loss of nine tasks counted in evals."""
    out = {}
    for spread, found in sd.test_4(units, evals)["spreads"].items():
        total = {(lift, l): count(units, sd.scenario(spread, lift, l), "skillcheck",
                                  ("helps",) if lift else ("helps", "harms"))
                 for lift in (0.0, 0.20) for l in sd.EIGHTEEN}
        three, nine = sd.EIGHTEEN
        out[spread] = dict(verdict=found["verdict"], net_advantage_of_9x1=found["net_advantage_of_9x1"],
                           saving=total[0.0, three] - total[0.0, nine], loss=total[0.20, three] - total[0.20, nine])
    return out


def planted(units, evals):
    """The points of tests 1 to 3 for the planted gains, by the formulas of sd.tests_1_to_3."""
    n = len(units)*evals
    at = lambda lift, l: sd.scenario("central", lift, l)
    helps = lambda l: count(units, at(0.20, l), "skillcheck", ("helps",))
    one = {f"P {sd.cell(l)}": helps(l)/n for l in sd.EIGHTEEN}
    two = {}
    for label, named in (("all four rules", sd.NAMED),
                         ("without any positive difference", [r for r in sd.NAMED if r != "any_difference"])):
        false = {(r, l): count(units, at(0.0, l), r, ("helps", "harms")) for r in named for l in sd.EIGHTEEN}
        pairs = list(itertools.combinations(named, 2))
        by_rule = sum(abs(false[a, l] - false[b, l]) for a, b in pairs for l in sd.EIGHTEEN)
        by_layout = sum(abs(false[r, sd.EIGHTEEN[0]] - false[r, sd.EIGHTEEN[1]]) for r in named)
        gaps = len(pairs)*len(sd.EIGHTEEN)
        two[label] = (by_rule*len(named) - by_layout*gaps)/(gaps*len(named)*n)
    a, b, more = (helps(l) for l in sd.TEST_LAYOUTS)
    return {"1": one, "2": two, "3": dict(P=(more - max(a, b) - abs(a - b))/n)}


def study(doc, files, data):
    evals = doc["header"]["evals"]
    units = {v: {g: [unit(doc, n) for n in numbers] for g, numbers in groups.items()} for v, groups in GROUPS.items()}
    four = {v: {g: test_4(u, evals) for g, u in groups.items()} for v, groups in units.items()}
    for group, stored in (("main", doc["tests"]["4"]), ("temperature_0", doc["checks"]["1"]["4"])):
        for spread, row in four["registered"][group].items():
            same = {k: replay_run.fixed(row[k]) for k in ("verdict", "net_advantage_of_9x1")}
            if same != {k: stored["spreads"][spread][k] for k in same}:
                raise SystemExit(f"test 4, {group}, {spread} spread: {same} is not the stored result")
    points = {v: planted(groups["main"], evals) for v, groups in units.items()}
    for test, quantities in points["registered"].items():
        for name, value in quantities.items():
            stored = doc["tests"][test]["quantities"][name]["point"]
            if replay_run.fixed(value) != stored:
                raise SystemExit(f"test {test}, {name}: {value} is not the stored {stored}")
    return replay_run.fixed(dict(names=names(files), correlations=correlations(data), test4=four, planted=points,
                                 evals_each_group=len(MAIN)*evals))


def text():
    """The bytes of the output file, as text."""
    doc = json.loads(sd.OUT.read_text(encoding="utf-8"))
    files = json.loads(second_fetch.FILES.read_text(encoding="utf-8"))["files"]
    return json.dumps(study(doc, files, sd.DATA), sort_keys=True, indent=1) + "\n"


def main():
    OUT.write_text(text(), encoding="utf-8", newline="\n")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
