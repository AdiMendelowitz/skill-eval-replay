"""Make tools/fixtures/replay/golden.json by running each rule's pinned original on fixed inputs.

  uv run python -m scripts.replay_goldens          (needs node and the clones under out/third_party)

Only inputs and outputs are stored; none of the pinned source is copied here.
"""
import ast
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import types
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
THIRD = ROOT/"out"/"third_party"
FIXTURE = ROOT/"tools"/"fixtures"/"replay"/"golden.json"


def records(count=600):
    gen = np.random.default_rng(1)
    out = []
    for i in range(count):
        T, k = int(gen.choice([3, 5, 6, 9, 10, 18, 20, 20])), int(gen.integers(1, 4))
        base, lift = gen.uniform(0.05, 0.95), float(gen.choice([-0.5, -0.3, -0.1, 0.0, 0.1, 0.3, 0.5]))
        w = (gen.random((T, k)) < np.clip(base+lift, 0, 1)).astype(int).tolist()
        wo = (gen.random((T, k)) < base).astype(int).tolist()
        out.append(dict(w=w, wo=wo))
    return out


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


def originals():
    sys.dont_write_bytecode = True
    pack = types.ModuleType("agent_skill_eval")          # a bare package: its __init__ and dependencies are not run
    pack.__path__ = [str(THIRD/"agent-skill-eval"/"src"/"agent_skill_eval")]
    sys.modules["agent_skill_eval"] = pack
    analysis = module("agent_skill_eval.analysis", THIRD/"agent-skill-eval"/"src"/"agent_skill_eval"/"analysis.py")
    effects = module("effect_estimates", THIRD/"skill-eval-harness"/"effect_estimates.py")
    sys.path.insert(0, str(ROOT/"tools"))
    import skill_eval_stats as repo
    constants = {}
    tree = ast.parse((THIRD/"SkillEvaluator"/"src"/"skillevaluator"/"constants.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and node.targets[0].id.startswith("TIER3_LIFT"):
            constants[node.targets[0].id] = ast.literal_eval(node.value)
    return analysis, effects, repo, constants


def main():
    for key in ("GH_TOKEN", "GITHUB_TOKEN", "ANTHROPIC_API_KEY"):
        os.environ.pop(key, None)
    recs = records()
    gen = np.random.default_rng(2)
    score_sets = [gen.choice([1.0, 0.4, 0.0, -0.4, -1.0], int(n)).tolist() for n in gen.integers(1, 30, 60)]
    with tempfile.TemporaryDirectory() as d:
        inp, outp = Path(d)/"in.json", Path(d)/"out.json"
        inp.write_text(json.dumps(dict(records=recs, scoreSets=score_sets)))
        subprocess.run(["node", str(ROOT/"scripts"/"replay_goldens.mjs"), str(THIRD), str(inp), str(outp)], check=True)
        js = json.loads(outp.read_text())
    analysis, effects, repo, constants = originals()
    for r, out in zip(recs, js["out"]):
        w, wo = np.array(r["w"]), np.array(r["wo"])
        k = w.shape[1]
        rates_w, rates_wo = [round(float(x)/k, 4) for x in w.sum(1)], [round(float(x)/k, 4) for x in wo.sum(1)]
        boot = analysis._bootstrap_delta([round(a-b, 4) for a, b in zip(rates_w, rates_wo)])
        out["agent_skill_eval"] = dict(low=boot["low"], high=boot["high"])
        flip = effects.sign_flip_test([float(a)/k-float(b)/k for a, b in zip(w.sum(1), wo.sum(1))])
        out["harness"] = dict(p=flip["p_value"], mean=flip["observed_mean_delta"],
                              significant=flip["significant_at_0_05"])
        lift = float(w.sum()-wo.sum())/w.size
        out["nvidia"] = ("helps" if lift >= constants["TIER3_LIFT_PASS_THRESHOLD"]
                         else "harms" if lift <= constants["TIER3_LIFT_FAIL_THRESHOLD"] else "nothing")
        t = repo.passrate_diff(w.sum(1), np.full(len(w), k), wo.sum(1), np.full(len(w), k))
        lo, hi = t["interval"] if t["defined"] else (0.0, 0.0)
        out["paired_t"] = "helps" if lo > 0 else "harms" if hi < 0 else "nothing"
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps(dict(records=recs, outputs=js["out"], lcg1337=js["lcg1337"],
                                       meanWithCi=js["meanWithCi"]), separators=(",", ":"), sort_keys=True)+"\n",
                       encoding="utf-8", newline="\n")
    print("wrote", FIXTURE, len(recs), "records")


if __name__ == "__main__":
    main()
