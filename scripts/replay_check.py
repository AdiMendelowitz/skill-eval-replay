"""Compare two pairs of replay-core files. Only the header's `commit` field may differ.

  python -m scripts.replay_check out/x/replay-core [expected/replay-core]

Each argument is a path without the suffix; .json and .csv are both read. The header's input_md5 and prereg_md5 must
also equal the md5 of the data file and of docs/PREREG.md in this clone.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

import argparse
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"data"/"s2-rows-primary.jsonl.gz"
PREREG = ROOT/"docs"/"PREREG.md"


def differences(a, b, path=""):
    """Names of the places where two parsed JSON values differ."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                yield f"{path}/{k} is in one file only"
            else:
                yield from differences(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from differences(x, y, f"{path}[{i}]")
    elif type(a) is not type(b) or a != b:
        yield f"{path}: {str(a)[:60]!r} against {str(b)[:60]!r}"


def without_commit(raw, suffix):
    """The file's bytes with the value of the header's commit blanked."""
    pattern = rb'("commit":")[0-9a-f]+(")' if suffix == ".json" else rb'(?m)^(# commit: )[0-9a-f]+($)'
    return re.sub(pattern, rb"\1\2", raw, count=1)


def check(a, b, data=DATA, prereg=PREREG):
    """Every reason the two pairs fail; empty when they pass."""
    bad = []
    md5 = {key: hashlib.md5(Path(p).read_bytes()).hexdigest() for key, p in (("input_md5", data), ("prereg_md5", prereg))}
    for suffix in (".json", ".csv"):
        files = [Path(f"{p}{suffix}") for p in (a, b)]
        raw = [f.read_bytes() for f in files]
        for f, content in zip(files, raw):
            text = content.decode("utf-8")
            if suffix == ".json":
                head = json.loads(text).get("header", {})
            else:
                head = dict(line[2:].split(": ", 1) for line in text.split("\n") if line.startswith("# ") and ": " in line)
            bad += [f"{f}: header {k} is {head.get(k)}, this clone has {v}" for k, v in md5.items() if head.get(k) != v]
        if without_commit(raw[0], suffix) == without_commit(raw[1], suffix):
            continue
        if suffix == ".json":
            x, y = (json.loads(r) for r in raw)
            for doc in (x, y):
                doc.get("header", {}).pop("commit", None)
            named = list(differences(x, y)) or ["same values, different bytes or a missing commit field"]
        else:
            x, y = (without_commit(r, suffix).split(b"\n") for r in raw)
            named = [f"line {i}: {p!r} against {q!r}" for i, (p, q) in enumerate(zip(x, y), 1) if p != q]
            if len(x) != len(y):
                named.append(f"{len(x)} lines against {len(y)}")
        bad += [f"{suffix[1:]} {n}" for n in named]
    return bad


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("got")
    p.add_argument("want", nargs="?", default=str(ROOT/"expected"/"replay-core"))
    a = p.parse_args(argv)
    bad = check(a.got, a.want)
    for line in bad[:20]:
        print("FAIL", line)
    print(f"FAIL: {len(bad)} differences" if bad else "PASS replay_check: .json and .csv match apart from the commit")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
