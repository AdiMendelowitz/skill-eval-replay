"""Small checks for s2_reanalysis.py: a hand-computed Mantel-Haenszel value, the exclusion rule and a simulated end-to-end run."""
import sys
sys.dont_write_bytecode = True
import json
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s2_reanalysis as s2


class S2Checks(unittest.TestCase):
    def test_mh_log_or_by_hand(self):
        # one cell: with-skills 3 of 4, no-skills 1 of 4: num = 3*3/8, den = 1*1/8, odds ratio 9
        got = s2.mh_log_or(np.array([3.0]), np.array([4.0]), np.array([1.0]), np.array([4.0]))
        self.assertAlmostEqual(got, math.log(9.0), delta=1e-12)

    def test_infrastructure_failures_are_excluded_and_counted(self):
        base = dict(setup="s", task="t", source="x", error=None, verifier_error=None)
        rows = [dict(base, condition="with-skills", reward=1.0), dict(base, condition="no-skills", reward=None),
                dict(base, condition="no-skills", reward=0.0, verifier_error="boom"), dict(base, condition="no-skills", reward=0.0),
                dict(base, condition="self-gen", reward=1.0)]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "rows.jsonl"
            path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
            kept, excluded = s2.load_rows(path)
        self.assertEqual((len(kept), excluded), (2, 2))

    def test_simulated_run_is_deterministic_and_reaches_a_verdict(self):
        # The verdict must follow from the reported reproduction flag and p, and the null must separate a shared
        # effect (heterogeneity 0: no excess negatives) from strongly task-dependent effects (heterogeneity 3).
        out = {}
        with tempfile.TemporaryDirectory() as d:
            for h in (0.0, 3.0):
                path = Path(d) / f"rows-{h}.jsonl"
                s2.simulate(path, 3, tasks=40, setups=9, trials=4, heterogeneity=h)
                first, second = s2.analyse(path, 1, 99, 199), s2.analyse(path, 1, 99, 199)
                self.assertEqual(first, second)
                self.assertNotEqual(s2.analyse(path, 2, 99, 199)["primary"]["interval_95"], first["primary"]["interval_95"])
                out[h] = first
        for res in out.values():
            head = "REPRODUCED" if res["reproduction"]["reproduced"] else "NOT REPRODUCED"
            tail = ("MORE NEGATIVE TASKS THAN A SHARED EFFECT PRODUCES" if res["negatives"]["p_one_sided"] < 0.05
                    else "NEGATIVE TASKS CONSISTENT WITH A SHARED EFFECT")
            self.assertEqual(res["verdict"], f"{head}; {tail}")
        self.assertGreater(out[0.0]["primary"]["odds_ratio"], 1.0)
        self.assertGreaterEqual(out[0.0]["negatives"]["p_one_sided"], 0.05)
        self.assertLess(out[3.0]["negatives"]["p_one_sided"], 0.05)


def one_cell_per_task(k1, n1, k0, n0):
    k1, n1, k0, n0 = (np.asarray(v, float) for v in (k1, n1, k0, n0))
    T = len(k1)
    return dict(keys=[(f"s{i}", f"t{i:02d}") for i in range(T)], tasks=[f"t{i:02d}" for i in range(T)],
                ti=np.arange(T), k1=k1, n1=n1, k0=k0, n0=n0)


class NullAndP(unittest.TestCase):
    def test_null_keeps_each_cell_margins_and_follows_the_odds_direction(self):
        # Every cell has 3 trials per arm and 3 successes in total. At a huge odds ratio every success goes to the
        # with-skills arm (no task negative); at a tiny one every success goes to the no-skills arm (every task negative).
        A = one_cell_per_task([2, 1, 0, 3], [3]*4, [1, 2, 3, 0], [3]*4)
        rng = np.random.default_rng(0)
        self.assertEqual(s2.null_negatives(A, 50.0, 20, rng).tolist(), [0]*20)
        self.assertEqual(s2.null_negatives(A, -50.0, 20, rng).tolist(), [4]*20)
        # cells with no successes or all successes are fixed by their margins: never negative
        B = one_cell_per_task([0, 3], [3, 3], [0, 3], [3, 3])
        self.assertEqual(s2.null_negatives(B, 0.0, 50, rng).tolist(), [0]*50)
        lo, cdf = s2.null_cdf(A, 0.0)
        self.assertEqual(lo.tolist(), [0, 0, 0, 0])
        for row in cdf:                                       # central hypergeometric(6, 3, 3) by hand: 1, 9, 9, 1 over 20
            np.testing.assert_allclose(row, [1/20, 10/20, 19/20, 1.0], rtol=1e-12)

    def test_p_formula_and_floor(self):
        self.assertEqual(s2.mc_p([0, 1, 2, 3], 2), (3/5, False))
        self.assertEqual(s2.mc_p([0, 1, 2, 3], 4), (1/5, True))
        self.assertEqual(s2.mc_p([5]*9, 5), (1.0, False))

    def test_null_is_calibrated_at_no_effect(self):
        # theta = 0, identical arms, one cell per task: P(task negative) is exact under the central hypergeometric
        # distribution (scipy.stats.hypergeom, independent of the noncentral code), tasks are independent, and the
        # mean null count must match the exact expectation within 4 Monte Carlo standard errors.
        n = np.array([3, 3, 4, 5, 2, 3, 6, 3, 4, 3]*3)
        k = np.array([1, 2, 2, 3, 1, 0, 3, 3, 1, 2]*3)
        A = one_cell_per_task(k, n, k, n)
        probs = []
        for kk, nn in zip(k, n):
            K = 2*kk
            x = np.arange(0, K+1)
            pmf = stats.hypergeom.pmf(x, 2*nn, nn, K)
            probs.append(float(pmf[x/nn < (K-x)/nn].sum()))
        probs = np.array(probs)
        M = 4000
        null = s2.null_negatives(A, 0.0, M, np.random.default_rng(np.random.SeedSequence([20261122, 2])))
        se = math.sqrt(float(np.sum(probs*(1-probs)))/M)
        self.assertLess(abs(null.mean()-probs.sum()), 4*se)

    def test_registered_null_reproduces_the_041ebbe9_null_mean(self):
        # The pre-registered binomial null at M = 1,999 and seed SeedSequence([20261122, 2]) on the shipped rows.
        data = Path(__file__).resolve().parents[1] / "data"
        for name, want in (("primary", 0.176088044022011), ("pooled", 0.17108554277138568)):
            A = s2.arrays(s2.cells(s2.load_rows(data / f"s2-rows-{name}.jsonl.gz")[0]))
            theta = s2.mh_log_or(A["k1"], A["n1"], A["k0"], A["n0"])
            null = s2.null_negatives_registered(A, theta, 1999, np.random.default_rng(np.random.SeedSequence([20261122, 2])))
            self.assertLess(abs(float(null.mean())-want), 1e-12, name)

if __name__ == "__main__":
    unittest.main()
