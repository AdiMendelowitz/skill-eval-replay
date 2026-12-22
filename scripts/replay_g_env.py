"""Runs inside out/envs/july: the pinned July replay's own functions on rows this repository prepared.

  python -I scripts/replay_g_env.py their_script.py in.json out.json
"""
import importlib.util
import json
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("july", sys.argv[1])
july = importlib.util.module_from_spec(spec)
sys.modules["july"] = july
spec.loader.exec_module(july)

job = json.loads(open(sys.argv[2], encoding="utf-8").read())
args = SimpleNamespace(n_replays=500, bootstrap_samples=200, alpha=0.05, thresholds=job["thresholds"],
                       budget_caps=[0.25, 0.50, 0.75], coverage_target=0.05, defer_target=0.25, coverage_slack=0)
summary = []
for setup in job["setups"]:
    rows = [dict(system_id=arm, task_key=t, task_id=t, scenario_id=t, split="all", difficulty=0, success=setup[arm][i])
            for arm in ("with", "without") for i, t in enumerate(setup["tasks"])]
    pair = july.Pair(tested="with", comparison="without")
    frame = july.prepare_pair(pd.DataFrame(rows), pair)
    rng = np.random.default_rng(np.random.SeedSequence(setup["entropy"]))
    _, out = july.run_pair(frame, pair, args, rng)
    for r in out:
        r["tested_system"] = setup["name"]              # so their aggregate counts one pair per setup
    summary.extend(out)
aggregate = july.aggregate(pd.DataFrame(summary))
sufficient = july.summarize_sufficiency(aggregate, args.alpha, args.coverage_target, args.defer_target)
open(sys.argv[3], "w", encoding="utf-8").write(json.dumps(dict(
    aggregate=json.loads(aggregate.to_json(orient="records", double_precision=12)),
    sufficient=json.loads(sufficient.to_json(orient="records", double_precision=12)))))
