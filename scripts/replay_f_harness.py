"""Part F reproduction: the pinned harness's own command, resumable. Runs inside out/envs/evalstats.

  <evalstats python> scripts/replay_f_harness.py <clone> <cells.json> <seconds>

The command line is the harness's own. Only its per-cell worker is wrapped: a finished cell is saved and reused, cells
with a planted effect are skipped (each cell has its own seed, and the published rate pools the null cells only), and
the process stops after <seconds>. Exit 3 means run it again.
"""
import dataclasses
import json
import sys
import time
from pathlib import Path

clone, saved_path, budget = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), float(sys.argv[3])
sys.dont_write_bytecode = True
sys.path.insert(0, str(clone))
from simulations.harness import cli
from simulations.harness.cases import pvalues

ARGS = ["pvalues", "--mode", "pairwise", "--eval-types", "binary", "--reps", "300", "--sizes", "20", "--seed", "42",
        "--workers", "1", "--out-dir", str(saved_path.parent), "--plots", "off", "--save-results", "off",
        "--progress", "off"]


class OutOfTime(BaseException):
    """Not an Exception, so the case runner does not swallow it."""


start = time.time()
saved = json.loads(saved_path.read_text(encoding="utf-8")) if saved_path.exists() else {}
original = pvalues._run_pairwise_cell_worker


def worker(args):
    index, n = args[0], args[1]
    if not pvalues._PAIRWISE_SOURCES[index].is_null:
        return []
    key = f"{index}|{n}|{args[-1]}"                          # cell and its seed
    if key not in saved:
        if time.time()-start > budget:
            raise OutOfTime
        saved[key] = [dataclasses.asdict(r) for r in original(args)]
        saved_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = saved_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(saved), encoding="utf-8")
        temporary.replace(saved_path)
    return [pvalues.PairwiseResult(**r) for r in saved[key]]


pvalues._run_pairwise_cell_worker = worker
try:
    cli.main(ARGS)
except OutOfTime:
    print("null cells saved", len(saved))
    sys.exit(3)
except SystemExit as stop:                                   # their report may object to having no effect cells
    print("harness exit", stop.code)
print("null cells saved", len(saved), "DONE")
