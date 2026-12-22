"""The headline of PREREG section 8 with each setup and each model left out in turn.

  uv run python -m scripts.leave_one_out          reads expected/replay-core.json, writes expected/leave-one-out.json

Added after the results existed: it cannot change the headline or the outcome sentence.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

import json

from scripts.replay_run import fixed, headline

ROOT = Path(__file__).resolve().parents[1]


def model_of(setup):
    return setup["name"].split("|")[1]           # the grouping the runner uses for one_setup_per_model


def one_run(setups, evals, left_out):
    out = headline(setups, "core", evals)
    central = out["central"]
    rates = central["rates"]
    margin = lambda label: rates[f"{label} 3x3"][0] - rates[f"{label} 9x1"][0]
    return fixed(dict(left_out=left_out, setups=central["setups"], rule=central["rule"],
                      recommend=central["recommend"], spread_dependent=out["spread_dependent"], rates=rates,
                      margins=dict(false_3x3_minus_9x1=margin("false"), correct_3x3_minus_9x1=margin("correct"))))


def leave_one_out(document):
    setups, evals = document["setups"], document["header"]["evals"]
    full = fixed(headline(setups, "core", evals))
    if full != document["summary"]["headline"]["main"]:
        raise ValueError("all setups do not give summary.headline.main: the rule or the file has changed")
    recommend = full["central"]["recommend"]
    out = {}
    for label, groups in (("setups", [s["name"] for s in setups]), ("models", sorted({model_of(s) for s in setups}))):
        key = (lambda s: s["name"]) if label == "setups" else model_of
        runs = [one_run([s for s in setups if key(s) != g], evals, g) for g in groups]
        differ = [r["left_out"] for r in runs if r["recommend"] != recommend]
        out[label] = dict(runs=runs, total=len(runs), same=len(runs) - len(differ), differ=differ)
    return dict(recommend=recommend, full=one_run(setups, evals, None), **out)


def main():
    document = json.loads((ROOT/"expected"/"replay-core.json").read_text(encoding="utf-8"))
    result = leave_one_out(document)
    (ROOT/"expected"/"leave-one-out.json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n",
                                                      encoding="utf-8", newline="\n")
    for label in ("setups", "models"):
        r = result[label]
        print(f"without each of {r['total']} {label}: {r['same']} recommend {result['recommend']}; differ: {r['differ']}")


if __name__ == "__main__":
    main()
