"""Small checks of scripts/ab_checks.py on data made by hand; no long run.  uv run python tools/test_ab_checks.py"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

from scripts import ab_checks


def test_each_task_weighs_once():
    # task a ran in three setups and task b in one: weighting by task gives 0.5, weighting by run would give 0.25
    assert ab_checks.task_weighted({"a": [0.0, 0.0, 0.0], "b": [1.0]}) == 0.5


def test_held_out_setups_do_not_pick():
    assert ab_checks.split({1: "one", 2: "two", 3: "three"}, {1, 3}) == (["one", "three"], ["two"])


def test_stops_at_the_first_verdict():
    # three looks, three evals: a verdict at the second look only, none at all, and one at the first look
    spoke = np.array([[False, False, True], [True, False, False], [False, False, True]])
    assert [s.tolist() for s in ab_checks.first_verdict(spoke)] == [[0, 0, 0], [1, 1, 0], [1, 2, 0]]


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("PASS", name)
