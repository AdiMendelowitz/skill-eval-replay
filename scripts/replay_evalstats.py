"""Score records with the pinned evalstats in its own environment. Not for this project's environment.

  out/envs/evalstats/Scripts/python.exe -I scripts/replay_evalstats.py records.json scores.json
  out/envs/evalstats/Scripts/python.exe -I scripts/replay_evalstats.py --fixture tools/fixtures/replay/evalstats.json

records.json: [{"w": [[0, 1, ...] per task], "wo": [...]}, ...]. scores.json: one {"ci_low", "ci_high"} or {"error"} each.
"""
import contextlib
import io
import json
import sys
import warnings
from pathlib import Path

import evalstats as es

TABLE_TASKS = 20


def score(record):
    k = len(record["w"][0])
    rows = []
    for t, (with_, without) in enumerate(zip(record["w"], record["wo"])):
        for arm, trials in (("with", with_), ("without", without)):
            for j, passed in enumerate(trials):
                row = dict(prompt=arm, item=f"t{t:02d}", score=int(passed))
                if k > 1:
                    row["run"] = j
                rows.append(row)
    try:
        with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            warnings.simplefilter("ignore")
            pair = es.compare(es.load_from(rows), factors="prompt").pairwise.get("with", "without")
        return dict(ci_low=float(pair.ci_low), ci_high=float(pair.ci_high))
    except Exception as error:                  # counted by the caller, never raised
        return dict(error=type(error).__name__)


def table_records(tasks=TABLE_TASKS):
    """Every single-run record of `tasks` tasks up to task order: counts of (with, without) in 11, 10, 01, 00."""
    for a in range(tasks+1):
        for b in range(tasks+1-a):
            for c in range(tasks+1-a-b):
                pairs = [(1, 1)]*a+[(1, 0)]*b+[(0, 1)]*c+[(0, 0)]*(tasks-a-b-c)
                yield (a, b, c), dict(w=[[x] for x, _ in pairs], wo=[[y] for _, y in pairs])


def main(argv):
    if argv[0] == "--fixture":
        root = Path(__file__).resolve().parents[1]
        golden = json.loads((root/"tools"/"fixtures"/"replay"/"golden.json").read_text(encoding="utf-8"))["records"]
        picked = [r for r in golden if len(r["w"]) >= 15][:80]+[r for r in golden if len(r["w"]) < 15][:10]
        fixture = dict(version=es.__version__, records=picked, scores=[score(r) for r in picked],
                       table_tasks=TABLE_TASKS, table=[[*key, score(r)] for key, r in table_records()])
        Path(argv[1]).write_text(json.dumps(fixture, separators=(",", ":"), sort_keys=True)+"\n",
                                 encoding="utf-8", newline="\n")
    else:
        records = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
        Path(argv[1]).write_text(json.dumps([score(r) for r in records]), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
