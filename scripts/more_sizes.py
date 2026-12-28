"""docs/PREREG-2.md section 13: more eval sizes and gains on the first study's data. Descriptive; it tests nothing.

  uv run python -m scripts.more_sizes     writes expected/more-sizes.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import scipy

from replay import draws, planning, rules
from scripts import replay_run, second_dataset

OUT = replay_run.ROOT/"expected"/"more-sizes.json"
LAYOUTS = [(30, 1), (30, 3), (40, 1)]           # numbered from 1
GAINS = [0.05, 0.15, 0.30]                      # numbered from 1
PART, CENTRAL = 7, 2
CODE_PATHS = [*replay_run.CODE_PATHS, "scripts/more_sizes.py", "scripts/second_dataset.py"]


def table(pools, evals=second_dataset.EVALS):
    spreads = [planning.figures(pool)["spread"]["central"] for pool in pools]
    out = {}
    for i, (T, k) in enumerate(LAYOUTS, 1):
        for j, gain in enumerate(GAINS, 1):
            counts = []
            for pool, spread in zip(pools, spreads):
                if len(pool) < T or not draws.reachable(pool.p, gain):
                    continue
                gen = second_dataset.rng(PART, pool.number, i, CENTRAL, j)
                w, wo, _, _ = draws.placebo(gen, pool, evals, T, k, spread=spread, lift=gain)
                code = rules.skillcheck(w, wo)
                counts.append([int((code == v).sum()) for v in (rules.HELPS, rules.HARMS, rules.NOTHING)])
            row = dict(setups=len(counts), left_out=len(pools)-len(counts))
            for label, column in zip(("helps", "harms", "nothing"), zip(*counts)):
                row[label] = replay_run.roster_mean(list(column), evals)[0]
            out[f"{T}x{k}|{gain:.2f}"] = row
    return out


def main():
    if replay_run.git("status", "--porcelain", "--", *CODE_PATHS):
        print("uncommitted changes in the code or input paths: commit before a run")
        return 2
    pools = draws.roster(draws.task_table(replay_run.DATA))
    head = dict(input_md5=second_dataset.md5(replay_run.DATA), rules_md5=second_dataset.md5(second_dataset.RULES_FILE),
                commit=replay_run.git("log", "-1", "--format=%H", "--", *CODE_PATHS), evals=second_dataset.EVALS,
                numpy=np.__version__, scipy=scipy.__version__)
    document = dict(header=head, rule="skillcheck", sizes=replay_run.fixed(table(pools)))
    Path(OUT).write_text(json.dumps(document, sort_keys=True, indent=1)+"\n", encoding="utf-8", newline="\n")
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
