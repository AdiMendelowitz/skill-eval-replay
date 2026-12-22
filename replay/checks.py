"""Golden fixtures and mutants, one per rule (docs/PREREG.md section 9, gate 4).

Each check takes a rules module, so a mutated copy of replay/rules.py can be held against the same fixture.
"""
import json
import math
import sys
import types
from pathlib import Path

import numpy as np

from replay import rules

FIXTURES = Path(__file__).resolve().parents[1]/"tools"/"fixtures"/"replay"
CODE = dict(helps=1, harms=-1, nothing=0, placebo=0)


def load(name):
    return json.loads((FIXTURES/name).read_text(encoding="utf-8"))


def arrays(record):
    return np.array([record["w"]], np.int8), np.array([record["wo"]], np.int8)


def bonett_price(w, wo):
    """Independent direct calculation of the single-run interval: Bonett and Price (2012) adjusted Wald."""
    pairs = [(a[0], b[0]) for a, b in zip(w, wo)]
    n = len(pairs)+2
    up = (sum(a > b for a, b in pairs)+1)/n
    down = (sum(a < b for a, b in pairs)+1)/n
    d = up-down
    half = 1.959963984540054*math.sqrt((up+down-d*d)/n)
    return d-half, d+half


def skillcheck(m, g):
    state = [1337]

    def lcg():
        state[0] = (state[0]*1664525+1013904223) % 2**32
        return state[0]/2**32
    assert [lcg() for _ in g["lcg1337"]] == g["lcg1337"]
    index = m.lcg_indices(1, 8, 1337)
    assert index.shape == (8, 1)
    assert m.lcg_indices(1000, 1, 1337)[0, :8].tolist() == [int(v*1000) for v in g["lcg1337"]]
    for r, out in zip(g["records"], g["outputs"]):
        w, wo = arrays(r)
        lo, hi = m.skillcheck_bounds(w, wo)
        if [m.to_fixed2(lo[0]), m.to_fixed2(hi[0])] != out["skillcheck"]["ciPp"]:
            return False
        if m.skillcheck(w, wo)[0] != CODE[out["skillcheck"]["verdict"]]:
            return False
    return True


def dotnet(m, g):
    for r, out in zip(g["records"], g["outputs"]):
        want = out["dotnet"]
        if abs(m.sign_test_p(want["wins"], want["losses"])-want["p"]) > 1e-12:    # libm differs from V8 in the last digit
            return False
        if m.dotnet(*arrays(r))[0] != int(want["p"] <= 0.05 and want["wins"] > want["losses"]):
            return False
    return True


def vally(m, g):
    for r, out in zip(g["records"], g["outputs"]):
        want = out["vally"]
        b, t = want["baselineOnly"], want["treatmentOnly"]
        p = m.mcnemar_p(b, t)
        if (p is None) != (want["p"] is None) or (p is not None and abs(p-want["p"]) > 1e-12):
            return False
        verdict = 0 if p is None or not want["p"] < 0.05 or b == t else 1 if t > b else -1
        if m.vally(*arrays(r))[0] != verdict:
            return False
    return True


def agent_skill_eval(m, g):
    for r, out in zip(g["records"], g["outputs"]):
        w, wo = arrays(r)
        low, high = m.agent_bounds(w, wo)
        want = out["agent_skill_eval"]
        if abs(low[0]-want["low"]) > 1e-12 or abs(high[0]-want["high"]) > 1e-12:
            return False
        verdict = 0 if w.shape[1] < 20 else 1 if want["low"] > 0 else -1 if want["high"] < 0 else 0
        if m.agent_skill_eval(w, wo)[0] != verdict:
            return False
    return True


def harness(m, g):
    for r, out in zip(g["records"], g["outputs"]):
        want = out["harness"]
        verdict = 0 if not want["significant"] else 1 if want["mean"] > 0 else -1
        if m.harness(*arrays(r))[0] != verdict:
            return False
    return True


def nvidia(m, g):
    return all(m.nvidia(*arrays(r))[0] == CODE[out["nvidia"]] for r, out in zip(g["records"], g["outputs"]))


def any_difference(m, g):
    for r in g["records"]:                                   # worked out directly: the sign of the success difference
        diff = sum(map(sum, r["w"]))-sum(map(sum, r["wo"]))
        if m.any_difference(*arrays(r))[0] != (diff > 0)-(diff < 0):
            return False
    return True


def paired_t(m, g):
    return all(m.paired_t(*arrays(r))[0] == CODE[out["paired_t"]] for r, out in zip(g["records"], g["outputs"]))


def evalstats(m, g):
    """Their recorded intervals, read by this repository, against the direct single-run calculation."""
    f = load("evalstats.json")
    for r, s in zip(f["records"], f["scores"]):
        if len(r["w"]) < 15:
            if s.get("error") != "InsufficientItemsError":
                return False
            continue
        if len(r["w"][0]) == 1:
            lo, hi = bonett_price(r["w"], r["wo"])
            if abs(lo-s["ci_low"]) > 1e-9 or abs(hi-s["ci_high"]) > 1e-9:
                return False
            if m.read_interval(s["ci_low"], s["ci_high"]) != (1 if lo > 0 else -1 if hi < 0 else 0):
                return False
    return True


CHECKS = dict(skillcheck=skillcheck, dotnet=dotnet, vally=vally, agent_skill_eval=agent_skill_eval, harness=harness,
              nvidia=nvidia, any_difference=any_difference, paired_t=paired_t, evalstats=evalstats)

# rule, what is broken, the source text, its replacement
MUTANTS = [
    ("skillcheck", "seed changed", "SKILLCHECK_SEED = 1337", "SKILLCHECK_SEED = 1338"),
    ("skillcheck", "rounding dropped", 'return float(Decimal(float(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))',
     "return float(x)"),
    ("dotnet", "tail starts one later", "for k in range(wins, n+1):", "for k in range(wins+1, n+1):"),
    ("vally", "direction flipped", "return HELPS if t > b else HARMS", "return HELPS if t < b else HARMS"),
    ("agent_skill_eval", "seed changed", "AGENT_SEED = 7", "AGENT_SEED = 8"),
    ("harness", "comparison flipped", "> FLIP_ALPHA", "< FLIP_ALPHA"),
    ("nvidia", "threshold moved", "NVIDIA_PASS = (5, 100)", "NVIDIA_PASS = (15, 100)"),
    ("any_difference", "comparison flipped", "return _verdict(total > 0, total < 0)",
     "return _verdict(total >= 0, total < 0)"),
    ("paired_t", "comparison moved", "_verdict(defined & (lo > 0), defined & (hi < 0))",
     "_verdict(defined & (lo > -0.2), defined & (hi < 0))"),
    ("evalstats", "comparison flipped", "_verdict(ci_low > 0, ci_high < 0)", "_verdict(ci_low < 0, ci_high < 0)"),
]


def mutant(old, new):
    source = Path(rules.__file__).read_text(encoding="utf-8")
    assert source.count(old) == 1, old
    module = types.ModuleType("mutated_rules")
    exec(compile(source.replace(old, new), "mutated_rules", "exec"), module.__dict__)
    return module


def survives(name, module, golden):
    try:
        return CHECKS[name](module, golden)
    except AssertionError:
        return False
