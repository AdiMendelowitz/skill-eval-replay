"""run_tests.py [--private <folder>] [--root <dir>]: run the public tests and, optionally, the private ones.

Prints `found N` and `ran N, failures F, errors E`. Exits non-zero on any failure or error, when fewer than 89 public tests
are found, or when --private is given and the private suite has fewer than 23 tests or fewer than 31 ran.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse
import importlib.util
import os
import unittest

MIN_TOTAL = 31     # the 31 expanded archived cases are 25 test functions: 9 public, 16 private (some with subTests)
MIN_PRIVATE = 23   # private test functions expected when --private is given
MIN_PUBLIC = 89


def load(path, index):
    path = Path(path).resolve()
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(f"suite_{index}_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return unittest.defaultTestLoader.loadTestsFromModule(module)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--private", type=Path)
    p.add_argument("--root", type=Path, default=Path.cwd())
    a = p.parse_args(argv)
    os.environ["EVALSTATS_ROOT"] = str(a.root.resolve())
    tools = Path(__file__).resolve().parent
    files = [tools / "test_skill_eval_stats.py"]
    if (tools / "test_evalstats_alias.py").exists():          # the alias of the old name is not in every copy
        files.append(tools / "test_evalstats_alias.py")
    own = len(files)
    if a.private is not None:
        if not a.private.is_dir():
            print(f"private folder not found: {a.private}")
            return 2
        files += sorted(a.private.glob("test_*.py"))
    suite = unittest.TestSuite()
    counts = []
    for i, f in enumerate(files):
        part = load(f, i)
        counts.append(part.countTestCases())
        suite.addTests(part)
    public, private = sum(counts[:own]), sum(counts[own:])
    print(f"found {suite.countTestCases()} (public {public}, private {private})")
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    print(f"ran {result.testsRun}, failures {len(result.failures)}, errors {len(result.errors)}")
    if result.failures or result.errors:
        return 1
    if public < MIN_PUBLIC:
        print(f"fewer than {MIN_PUBLIC} public tests found")
        return 1
    if a.private is not None and (private < MIN_PRIVATE or result.testsRun < MIN_TOTAL):
        print(f"private suite has {private} tests (need {MIN_PRIVATE}) or fewer than {MIN_TOTAL} ran")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
