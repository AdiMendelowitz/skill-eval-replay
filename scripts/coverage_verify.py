"""Rerun every cell of data/coverage.csv and data/coverage-U.csv from its stored seed and compare.

  python -m scripts.coverage_verify [--workers N]

Compares coverage, mc_se and undefined_fraction at 1e-12 (seconds is machine timing and is ignored).
Prints one PASS or FAIL line per grid and then `COVERAGE n of 84`; exits 0 only when n is 84.
Takes about 15 minutes on one core; cells run in parallel across cores.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import argparse
import csv
import os
from concurrent.futures import ProcessPoolExecutor

import skill_eval_stats

TOL = 1e-12
FIELDS = ["coverage", "mc_se", "undefined_fraction"]
FILES = {"main": "coverage.csv", "U": "coverage-U.csv"}
B = 1999  # not stored in the files; METHOD section 8 fixes it


def rerun(job):
    grid_name, row = job
    cell_fn = skill_eval_stats.GRIDS[grid_name][2]
    return cell_fn(int(row["cell_index"]), int(row["R"]), B, int(row["chunk_seed"]))


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=os.cpu_count())
    a = p.parse_args(argv)
    total = 0
    with ProcessPoolExecutor(a.workers) as pool:
        for name, fname in FILES.items():
            with open(ROOT / "data" / fname, newline="", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            fresh = pool.map(rerun, [(name, r) for r in rows])
            bad = [r["cell_index"] for r, f in zip(rows, fresh)
                   if any(abs(float(r[k])-f[k]) > TOL for k in FIELDS)]
            ok = len(rows)-len(bad)
            total += ok
            print(f"{'PASS' if not bad else 'FAIL'} grid {name}: {ok} of {len(rows)} cells"
                  + (f", differing cells {','.join(bad)}" if bad else ""))
    print(f"COVERAGE {total} of 84")
    return 0 if total == 84 else 1


if __name__ == "__main__":
    sys.exit(main())
