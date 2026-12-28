"""Tests of the second dataset's code on a made-up archive: invented task ids, invented pass rates, a fixed seed."""
import sys
sys.dont_write_bytecode = True
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import second_dataset as sd          # first: it sets one BLAS thread before numpy loads

import numpy as np

from replay import draws, rules
from scripts import more_sizes, second_fetch

EVALS = 50
# invented pass levels; setting 3 is too high for a gain of 20 points
LEVELS = (0.20, 0.35, 0.85, 0.25, 0.33, 0.45, 0.18, 0.24, 0.60, 0.22, 0.30, 0.40)
IDS = [f"{'django' if i < 150 else 'madeup'}__task-{i:03d}" for i in range(500)]


def report_name(number, folder, run, code="ab12cd34"):
    if number in (8, 11):
        return f"agent.run_{run}__preds.jsonl__{code}.json"
    return f"agent.{folder}__run_{run}__{code}.json"


def make_archive(root):
    gen = np.random.default_rng(5)
    difficulty = gen.normal(0, 1.5, len(IDS))
    for number, (folder, _) in second_fetch.SETTINGS.items():
        level = LEVELS[number-1]
        p = 1/(1+np.exp(-(difficulty+np.log(level/(1-level))*1.5)))
        for run in range(10):
            name = f"traj_x_run_{run}" if folder.startswith("r2e") else f"run_{run}"
            where = root/folder/name
            where.mkdir(parents=True)
            u = gen.random(len(IDS))
            error = [t for t, x in zip(IDS, gen.random(len(IDS))) if x < 0.002]
            resolved = [t for t, x, q in zip(IDS, u, p) if x < q and t not in error]
            body = dict(resolved_ids=resolved, error_ids=error,
                        unresolved_ids=[t for t in IDS if t not in resolved and t not in error])
            (where/report_name(number, folder, run)).write_text(json.dumps(body), encoding="utf-8")
            if folder.startswith("r2e"):                     # the larger second JSON: not JSON, so opening it fails
                (where/f"model__r2egym__run_{run}.json").write_text("not json "*20000, encoding="utf-8")


def setUpModule():
    global TEMP, ROOT, ARCHIVE, DATA
    TEMP = tempfile.TemporaryDirectory()
    ROOT = Path(TEMP.name)
    ARCHIVE, DATA = ROOT/"raw", ROOT/"data.json.gz"
    make_archive(ARCHIVE)
    sd.build(ARCHIVE, DATA)


def tearDownModule():
    TEMP.cleanup()


class FileRule(unittest.TestCase):
    def test_both_name_forms(self):
        found = second_fetch.reports(p.relative_to(ARCHIVE).as_posix() for p in ARCHIVE.rglob("*.json"))
        self.assertTrue(all(len(paths) == 1 for runs in found.values() for paths in runs.values()))
        self.assertIn(".run_0__preds.jsonl__", found[second_fetch.SETTINGS[8][0]][0][0])

    def test_wrong_run_number_and_the_plain_json_do_not_count(self):
        folder = second_fetch.SETTINGS[1][0]
        found = second_fetch.reports([f"{folder}/run_1/a__run_2__x.json", f"{folder}/run_1/a__r2egym__run_1.json"])
        self.assertEqual(found[folder][1], [])

    def test_a_missing_report_and_two_reports_leave_the_setting_out(self):
        other = ROOT/"raw-broken"
        shutil.copytree(ARCHIVE, other)
        for number, run in ((10, 3), (12, 4)):
            folder = second_fetch.SETTINGS[number][0]
            where = other/folder/f"traj_x_run_{run}"
            path = where/report_name(number, folder, run)
            if number == 10:
                path.unlink()
            else:
                shutil.copy(path, where/report_name(number, folder, run, "zz99"))
        check = sd.build(other, ROOT/"broken.json.gz")
        self.assertEqual(check["10"], dict(status="missing report", runs=[3]))
        self.assertEqual(check["12"], dict(status="missing report", runs=[4]))
        self.assertEqual(sorted(map(int, sd.load(ROOT/"broken.json.gz")[1])), [1, 2, 3, 4, 5, 6, 7, 8, 9, 11])

    def test_figures_of_another_row(self):
        row7 = [72, 90, 82, 82, 82, 82, 82, 82, 82, 84]            # 14.4, 18.0 and a mean of 16.4
        self.assertEqual(sd.data_row(7, row7)["status"], "matches")
        self.assertEqual(sd.data_row(1, row7)["status"], "another row")
        self.assertEqual(sd.data_row(1, row7)["other_rows"], [7])
        self.assertEqual(sd.data_row(1, [100]*10)["status"], "mismatch")


class Draws(unittest.TestCase):
    def setUp(self):
        _, settings, _ = sd.load(DATA)
        self.lo, self.hi = settings[1]["resolved"], settings[6]["resolved"]
        self.passes = self.lo.sum(axis=1, dtype=np.int64)
        self.pool = sd.one_setting_pool(1, self.passes)

    def test_seeds_differ(self):
        parts = [1, 2, 3, 7, 12, 22, 23, 32, 33, 42, 43, 53, 61, 62, 63, 71, 81, 91, 101, 111]
        states = {tuple(sd.rng(a, b, c, d, e).bit_generator.state["state"].values())
                  for a in parts for b in (0, 1, 2, 24) for c in (0, 1, 2, 11) for d in (0, 1, 4) for e in (0, 1, 3)}
        self.assertEqual(len(states), len(parts)*4*4*3*3)

    def test_no_run_twice_in_parts_s_and_p(self):
        w, wo, tasks, _ = draws.placebo(sd.rng(1, 1, 9), self.pool, 200, 12, 5)        # all 10 runs of each task
        np.testing.assert_array_equal(w.sum(axis=2)+wo.sum(axis=2), self.passes[tasks])

    def test_no_run_twice_in_part_r(self):
        hi = self.hi.sum(axis=1, dtype=np.int64)
        w, wo, tasks = draws.real(sd.rng(3, 1, 9), sd.pair_pool(1, self.passes, hi), 200, 12, 5)
        for arm, k in ((w, hi), (wo, self.passes)):
            got = arm.sum(axis=2)
            self.assertTrue((got <= k[tasks]).all() and (got >= k[tasks]-5).all())

    def test_no_run_twice_in_whole_runs(self):
        a, b = sd.pick_runs(sd.rng(22, 1, 1), 500, 5, True)
        self.assertTrue((np.sort(np.hstack([a, b]), axis=1) == np.arange(10)).all())
        a, b = sd.pick_runs(sd.rng(23, 1, 1), 500, 5, False)
        for arm in (a, b):
            self.assertTrue((np.diff(np.sort(arm, axis=1), axis=1) > 0).all())
        runs = np.tile(np.arange(10) < 4, (500, 1)).astype(np.int8)                    # runs 0-3 pass every task
        w, wo, _, _ = sd.whole_runs(sd.rng(22, 1, 9), runs, runs, 100, (12, 5), True)
        self.assertTrue((w == w[:, :1]).all())
        self.assertTrue((w[:, 0].sum(axis=1)+wo[:, 0].sum(axis=1) == 4).all())

    def test_part_s_has_no_true_difference_and_gate_1_holds(self):
        self.assertEqual(int((self.pool.k1+self.pool.n1).sum()), 0)                    # both arms read one column
        w, wo, _, _ = draws.placebo(sd.rng(1, 1, 2), self.pool, 10000, 9, 1)
        counts = sd.score(w, wo)["rules"]["any_difference"]
        exact = sd.gate1_exact(self.passes)
        self.assertLess(abs(counts["helps"]/10000-exact), 0.01)
        self.assertLess(abs(counts["harms"]/10000-exact), 0.01)

    def test_gate1_exact_by_hand(self):
        # one task of 10 drawn, 5 of 10 runs pass: P(with passes, without fails) = 5/10 * 5/9
        self.assertAlmostEqual(sd.gate1_exact(np.full(10, 5), T=1), 25/90)

    def test_gate_2(self):
        w, wo, _, e = draws.placebo(sd.rng(2, 1, 1, 2, 3), self.pool, 4000, 9, 1, spread=0.3286, lift=0.20)
        planted, errors = sd.part_p_entry(w, wo, e, self.pool.p, 0.20)["gate2"]
        self.assertLess(planted, 0.001)
        self.assertLess(errors, 4)

    def test_cutoff_by_hand(self):
        diffs = np.array([0]*38+[3, 5])                                                 # 2.5% of 40 is one eval
        self.assertEqual(sd.cutoff(diffs, 9), dict(total=3, runs_per_arm=9, cutoff=1/3))


def entry(helps, evals=10000):
    """An entry whose rules say "helps" in the given shares of the evals."""
    w = np.zeros((evals, len(sd.NAMES)), np.int64)
    for i, name in enumerate(sd.NAMES):
        w[:round(helps.get(name, 0)*evals), i] = rules.HELPS
    patterns, counts = np.unique(w, axis=0, return_counts=True)
    return dict(patterns=np.column_stack([patterns, counts]).tolist())


def every(share):
    return entry({n: share for n in sd.NAMES})


def judged(test, sources):
    return sd.tests_1_to_3(test, sources, sd.rng(71, test), 10000)["result"]


def skill(helps):
    return dict(rules=dict(skillcheck=dict(helps=helps, harms=0, nothing=10000-helps)))


def units_4(low, central, high):
    """Six made-up settings. Each argument: (false 3x3, false 9x1, correct 3x3, correct 9x1) counts of 10,000."""
    unit = {}
    for spread, (f3, f9, c3, c9) in zip(("low", "central", "high"), (low, central, high)):
        for lift, layout, count in ((0.0, (3, 3), f3), (0.0, (9, 1), f9), (0.2, (3, 3), c3), (0.2, (9, 1), c9)):
            unit[sd.scenario(spread, lift, layout)] = skill(count)
    return [unit]*6


NINE, THREE = (2000, 500, 2000, 3000), (500, 2000, 3000, 2000)
TRADE, NONE = (1000, 700, 4000, 2000), (1000, 1000, 2000, 2000)
NARROW = (1300, 1000, 2000, 2000)


class Tests(unittest.TestCase):
    def test_1(self):
        for share, want in ((0.2, "holds"), (0.8, "fails"), (0.5, "unsettled")):
            unit = {"3x3": every(share), "9x1": every(0.2)}
            self.assertEqual(judged(1, dict(P=[unit], R=[unit])), want)

    def test_2(self):
        same = lambda u: dict(P=[u]*6)
        apart = entry(dict(skillcheck=0.3, any_difference=0.4, paired_t=0.1))
        self.assertEqual(judged(2, same({"3x3": apart, "9x1": apart})), "holds")
        self.assertEqual(judged(2, same({"3x3": every(0.1), "9x1": every(0.3)})), "fails")
        base = dict(skillcheck=0.10, vally=0.13, any_difference=0.10, paired_t=0.10)    # rule gaps 1.5 and 2 points
        other = {n: v+0.015 for n, v in base.items()}
        self.assertEqual(judged(2, same({"3x3": entry(base), "9x1": entry(other)})), "unsettled")

    def test_3(self):
        for more, want in ((0.5, "holds"), (0.25, "fails"), (0.30, "unsettled")):
            unit = {"3x3": every(0.2), "9x1": every(0.25), "5x3": every(more)}
            self.assertEqual(judged(3, dict(P=[unit], R=[unit])), want)

    def test_a_source_without_units_is_not_a_pass(self):
        unit = {"3x3": every(0.2), "9x1": every(0.2)}
        self.assertEqual(judged(1, dict(P=[unit], R=[])), "unsettled")

    def test_4(self):
        for counts, result, verdict in ((NINE, "holds", "9x1"), (THREE, "fails", "3x3"),
                                        (TRADE, "fails", "trade-off"), (NONE, "unsettled", "unsettled")):
            out = sd.test_4(units_4(counts, counts, counts), 10000)
            self.assertEqual((out["result"], out["spreads"]["central"]["verdict"]), (result, verdict))
        self.assertAlmostEqual(sd.test_4(units_4(NINE, NINE, NINE), 10000)["spreads"]["central"]
                               ["net_advantage_of_9x1"], 25.0)

    def sentences(self, results, four, planted=0.3):
        tests = {str(n): dict(result=r) for n, r in enumerate(results, 1)}
        tests["4"] = sd.test_4(units_4(*four), 10000)
        return sd.sentences(tests, planted)["findings"]

    def test_sentences(self):
        out = self.sentences(("holds", "fails", "unsettled"), (NINE, NINE, NINE))
        self.assertEqual(out["1"], "This finding also holds on a second set of recorded runs, from coding agents "
                                   "that were given no skills: most evals of 18 runs miss a real gain.")
        self.assertTrue(out["2"].startswith("This finding did not hold") and out["2"].endswith("for SkillsBench."))
        self.assertTrue(out["3"].startswith("The second set of recorded runs can't settle"))
        self.assertTrue(out["4"].startswith("This finding also holds"))
        self.assertNotIn(sd.ADD_SMALL, out["4"])
        three = ("holds",)*3
        self.assertEqual(self.sentences(three, (THREE,)*3)["4"], sd.REVERSES)
        self.assertEqual(self.sentences(three, (TRADE,)*3)["4"], sd.TRADE_OFF)
        self.assertEqual(self.sentences(three, (NONE,)*3)["4"],
                         "The second set of recorded runs can't settle this finding: " + sd.FINDINGS[4] + ".")

    def test_additions(self):
        three = ("holds",)*3
        self.assertIn(sd.ADD_SPREAD, self.sentences(three, (NONE, NINE, NINE))["4"])
        self.assertNotIn(sd.ADD_SPREAD, self.sentences(three, (NINE,)*3)["4"])
        self.assertIn(sd.ADD_SMALL, self.sentences(three, (NARROW,)*3)["4"])
        low = self.sentences(three, (NINE,)*3, planted=0.178)
        self.assertEqual([sd.ADD_PLANTED in low[n] for n in "1234"], [False, True, False, True])
        self.assertNotIn(sd.ADD_PLANTED, self.sentences(three, (NINE,)*3, planted=0.179)["4"])


class Gates(unittest.TestCase):
    def gates(self, helps=0.2, harms=0.2, planted=0.0, z=0.0):
        unit = dict(gate1=dict(exact=0.2, helps=helps, harms=harms), P=dict(x=dict(gate2=[planted, z])))
        return sd.gate_figures({1: unit}, 10000)

    def test_gate_1_limit_is_four_standard_errors(self):              # q = 0.2, 10,000 evals: one is 0.004
        for arm in ("helps", "harms"):
            for share, passed in ((0.2159, True), (0.2161, False), (0.1841, True), (0.1839, False)):
                self.assertEqual(self.gates(**{arm: share})["1"]["passed"], passed, (arm, share))
        self.assertAlmostEqual(self.gates(helps=0.21)["1"]["largest_standard_errors"], 2.5)

    def test_gate_2_limit_is_five_standard_errors(self):
        self.assertTrue(self.gates(z=4.99)["2"]["passed"])
        self.assertFalse(self.gates(z=5.01)["2"]["passed"])
        self.assertFalse(self.gates(planted=0.0011)["2"]["passed"])


class Intervals(unittest.TestCase):
    def test_multinomial_agrees_with_direct_resampling(self):
        gen = np.random.default_rng(3)
        codes = (gen.random((2000, len(sd.NAMES))) < 0.3).astype(np.int8)
        patterns, counts = np.unique(codes, axis=0, return_counts=True)
        helps, _ = sd.resampled(dict(patterns=np.column_stack([patterns, counts]).tolist()), sd.rng(71, 1), 2000)
        direct = codes[:, 0][gen.integers(0, 2000, (2000, 2000))].sum(axis=1)
        self.assertEqual(helps[0, 0], codes[:, 0].sum())
        np.testing.assert_allclose(np.quantile(helps[1:, 0]/2000, [0.025, 0.5, 0.975]),
                                   np.quantile(direct/2000, [0.025, 0.5, 0.975]), atol=0.004)


class Pipeline(unittest.TestCase):
    def run_once(self, name):
        out = ROOT/f"{name}.json"
        sd.run(DATA, out, EVALS, 1, ROOT/f"parts-{name}")
        return out.read_bytes()

    def test_same_bytes_and_resume(self):
        seeds, real = [], sd.rng
        with mock.patch.object(sd, "rng", lambda *a: seeds.append(a) or real(*a)):
            first = self.run_once("a")
        self.assertEqual(len(seeds), len(set(seeds)))                     # no two draws share a seed
        self.assertEqual(first, self.run_once("b"))
        saved = sorted((ROOT/"parts-b").glob("*.json"))
        for path in saved[::2]:
            path.unlink()
        self.assertEqual(first, self.run_once("b"))

        document = json.loads(first)
        self.assertEqual(document["left_out"]["settings"], [])
        self.assertIn(3, document["left_out"]["no_20_points"])
        self.assertNotIn("D|central|0.20|3x3", document["settings"]["3"]["P"])
        self.assertIn("B|central|0.00|3x3", document["settings"]["3"]["P"])
        self.assertEqual(document["settings"]["3"]["S"]["60x1"]["rules"]["harness"], "not run")
        self.assertEqual(sorted(document["tests"]), ["1", "2", "3", "4"])
        self.assertEqual(sorted(document["checks"]), ["1", "2", "3", "4", "5"])
        self.assertEqual(sorted(map(int, document["checks"]["5"])), list(range(1, 16)))
        self.assertNotIn("R", document["checks"]["1"]["1"]["quantities"])
        self.assertIn("B|central|0.00|60x1", document["settings"]["7"]["check1"])
        self.assertEqual(len(document["pairs"]), 24)
        self.assertNotIn(b"patterns", first)


class MoreSizes(unittest.TestCase):
    def test_left_out_setups_are_counted(self):
        pools = [draws.Pool(n, str(n), {t: (k, 3, k, 3) for t in range(35)}) for n, k in ((1, 1), (2, 3))]
        out = more_sizes.table(pools, 20)
        self.assertEqual(len(out), 9)
        self.assertEqual((out["40x1|0.05"]["setups"], out["40x1|0.05"]["left_out"]), (0, 2))     # 35 tasks
        self.assertEqual((out["30x1|0.05"]["setups"], out["30x1|0.05"]["left_out"]), (1, 1))     # setup 2 is at 100%


if __name__ == "__main__":
    unittest.main()
