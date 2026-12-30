"""The study's rules applied to evals of my own skills. Exploratory: every eval was finished before this was written.

  uv run python map/own_runs.py

Run in the root of the repository, with own-evals.json beside this file. Reads only, calls no model, and writes
own-runs.json beside this file. evalstats, the study's ninth rule, is left out because it lives outside replay/rules.py.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

import numpy as np

from replay import rules
from scripts import plan

WORDS = {rules.HELPS: "helps", rules.HARMS: "harms", rules.NOTHING: "no verdict"}
NEAREST = {"october": ("10x1", "18x1"), "claims": ("10x3",), "kb_search": ("20x1",), "one skill": ("3x1",)}


def judge(w, wo):
    """Every rule's answer on one eval, given as (tasks, tries) arrays of 0 and 1."""
    w, wo = np.array(w, np.int8)[None], np.array(wo, np.int8)[None]
    tasks, tries = w.shape[1:]
    answers = {name: WORDS[int(rule(w, wo)[0])] if rules.can_speak(name, tasks, tries) else "cannot speak"
               for name, rule in rules.RULES.items()}
    low, high = rules.skillcheck_bounds(w, wo)
    t_low, t_high, _ = rules.t_bounds(w, wo)
    return dict(tasks=tasks, tries=tries, passed_with=int(w.sum()), passed_without=int(wo.sum()),
                gain_points=100*float(w.mean()-wo.mean()), skillcheck_interval=[float(low[0]), float(high[0])],
                t_interval=[100*float(t_low[0]), 100*float(t_high[0])], answers=answers)


def single_tries(rows):
    return judge([[r["with"]] for r in rows], [[r["without"]] for r in rows])


def claims(missing):
    """The 71 published runs. One run of the skill's brief was excluded, so it is filled in with `missing`."""
    runs = json.loads((ROOT/"data"/"example-claims-check"/"runs.json").read_text(encoding="utf-8"))
    cells = defaultdict(list)
    for r in runs:
        cells[r["arm"], r["task"]].append(int(r["success"]))
    tasks = sorted({t for _, t in cells})
    short = [key for key in cells if len(cells[key]) != 3]
    if len(runs) != 71 or len(tasks) != 12 or len(short) != 1 or len(cells[short[0]]) != 2:
        raise ValueError(f"unexpected runs file: {len(runs)} runs, {len(tasks)} tasks, short cells {short}")
    cells[short[0]].append(missing)
    return judge([cells["claims_check", t] for t in tasks], [cells["plain", t] for t in tasks])


def main():
    evals = json.loads((HERE/"own-evals.json").read_text(encoding="utf-8"))
    october, search = evals["october"]["tasks"], evals["kb_search"]["tasks"]
    out = {"october": single_tries(october), "kb_search": single_tries(search),
           "claims, missing run passed": claims(1), "claims, missing run failed": claims(0)}

    out["october by skill"] = {}
    for skill in sorted({r["task"].rsplit(" ", 1)[0] for r in october}):
        rows = [r for r in october if r["task"].startswith(skill)]
        out["october by skill"][skill] = dict(tasks=len(rows), passed_with=sum(r["with"] for r in rows),
                                              passed_without=sum(r["without"] for r in rows))
    out["october by check"] = {
        label: dict(tasks=len(rows), passed_with=sum(r["with"] for r in rows),
                    passed_without=sum(r["without"] for r in rows))
        for label, rows in (("only the skill states a rule", [r for r in october if r["skill_only"]]),
                            ("the other tasks", [r for r in october if not r["skill_only"]]))}

    document = json.loads(plan.RESULTS.read_text(encoding="utf-8"))
    out["chances with SkillCheck's rule, real gain of 20 points"] = {
        name: [plan.layout_row(document, cell, 0.20, "skillcheck") for cell in cells]
        for name, cells in NEAREST.items()}

    text = json.dumps(out, indent=1)
    (HERE/"own-runs.json").write_text(text+"\n", encoding="utf-8", newline="\n")
    print(text)
    print("\nCHECK FINISHED")


if __name__ == "__main__":
    main()
