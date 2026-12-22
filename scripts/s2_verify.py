"""Rerun the benchmark reanalysis only and compare its four files with expected/ at 1e-12.

  python -m scripts.s2_verify [--out out] [--expected expected]

Prints one PASS or FAIL line per file and then `COUNT n of 4`; exits 0 only when n is 4.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import argparse
import json

import s2_reanalysis

TOL = 1e-12
S2_SEED = 20261122
# file -> (rows, M, null), the same calls that wrote expected/
RUNS = {f"s2-{kind}-{name}.json": (name, M, null)
        for name in ("primary", "pooled")
        for kind, M, null in (("result", 19999, "conditional"), ("registered", 1999, "registered"))}


def differences(a, b, path=""):
    """Yield (path, got, want) for each leaf where a differs from b; numbers within TOL (relative above 1) agree."""
    if isinstance(b, dict):
        if not isinstance(a, dict) or set(a) != set(b):
            yield path, sorted(a) if isinstance(a, dict) else a, sorted(b)
            return
        for k in sorted(b):
            yield from differences(a[k], b[k], f"{path}/{k}")
    elif isinstance(b, list):
        if not isinstance(a, list) or len(a) != len(b):
            yield path, a, b
            return
        for i, (x, y) in enumerate(zip(a, b)):
            yield from differences(x, y, f"{path}[{i}]")
    elif isinstance(b, (int, float)) and not isinstance(b, bool):
        if isinstance(a, bool) or not isinstance(a, (int, float)) or abs(a-b) > TOL*max(1.0, abs(b)):
            yield path, a, b
    elif a != b:
        yield path, a, b


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=ROOT / "out")
    p.add_argument("--expected", type=Path, default=ROOT / "expected")
    a = p.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    passed = 0
    for f, (name, M, null) in RUNS.items():
        res = s2_reanalysis.analyse(ROOT / f"data/s2-rows-{name}.jsonl.gz", S2_SEED, 1999, M, null=null)
        text = json.dumps(res, indent=1, sort_keys=True) + "\n"
        (a.out / f).write_text(text, encoding="utf-8", newline="\n")
        bad = list(differences(json.loads(text), json.loads((a.expected / f).read_text(encoding="utf-8"))))
        print(f"{'PASS' if not bad else 'FAIL'} {f}: {len(bad)} differences")
        for d in bad[:5]:
            print("   ", d)
        passed += not bad
    print(f"COUNT {passed} of {len(RUNS)}")
    return 0 if passed == len(RUNS) else 1


if __name__ == "__main__":
    sys.exit(main())
