"""Known-answer checks for replay/ and scripts/replay_run.py, on synthetic data only.

  uv run python tools/test_replay.py
"""
import sys
sys.dont_write_bytecode = True
import json
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/"tools")]
from replay import checks, draws, planning, rules
from scripts import replay_run
import s2_reanalysis as s2


def pool(tasks=40, number=1, n=3, seed=0):
    gen = np.random.default_rng(seed)
    return draws.Pool(number, "h|m|b", {f"t{i:02d}": (int(gen.integers(0, n+1)), n, int(gen.integers(0, n+1)), n)
                                        for i in range(tasks)})


class Rules(unittest.TestCase):
    def test_golden_fixtures_and_mutants(self):
        golden = checks.load("golden.json")
        for name in checks.CHECKS:
            self.assertTrue(checks.survives(name, rules, golden), name)
        for name, what, old, new in checks.MUTANTS:
            self.assertFalse(checks.survives(name, checks.mutant(old, new), golden), f"{name}: {what}")

    def test_skillcheck_verdict_matches_its_rounded_bounds(self):
        for record in checks.load("golden.json")["records"]:
            w, wo = checks.arrays(record)
            lo, hi = rules.skillcheck_bounds(w, wo)
            want = 1 if rules.to_fixed2(lo[0]) > 0 else -1 if rules.to_fixed2(hi[0]) < 0 else 0
            self.assertEqual(rules.skillcheck(w, wo)[0], want)
        for x in (0.005, 0.00499999999999999, 0.0050000000000001):
            self.assertEqual(rules.to_fixed2(x) > 0, x >= rules.HALF_CENT)

    def test_cannot_speak(self):
        for name, T, k, want in (("vally", 5, 1, False), ("vally", 6, 1, True), ("dotnet", 3, 3, False),
                                 ("dotnet", 5, 1, True), ("harness", 5, 3, False), ("harness", 6, 1, True),
                                 ("agent_skill_eval", 18, 3, False), ("agent_skill_eval", 20, 1, True),
                                 ("paired_t", 3, 1, False), ("paired_t", 3, 3, True), ("skillcheck", 3, 1, True)):
            self.assertEqual(rules.can_speak(name, T, k), want, (name, T, k))

    def test_third_answer(self):
        same = np.ones((1, 9, 1), np.int8)                      # every difference equal: no t interval, no "no gain"
        self.assertEqual(rules.j_paired_t(same, same)[0], rules.NOTHING)
        w, wo = rules.records_from_differences(np.array([[1, -1]+[0]*18]), 1)
        self.assertEqual(rules.j_sign_test(w, wo)[0], rules.NOTHING)          # upper 90% end 0.13: not yet
        w, wo = rules.records_from_differences(np.array([[1, -1, -1]+[0]*17]), 1)
        self.assertEqual(rules.j_sign_test(w, wo)[0], rules.NOTHING)          # upper end 0.102: just not
        w, wo = rules.records_from_differences(np.array([[1, -1, -1, -1]+[0]*16]), 1)
        self.assertEqual(rules.j_sign_test(w, wo)[0], rules.NO_GAIN)          # upper end 0.073


class Draws(unittest.TestCase):
    def test_trials_are_drawn_without_replacement(self):
        gen = np.random.default_rng(1)
        successes, trials = np.full((500, 4), 2), np.full((500, 4), 5)
        x = draws.draw_trials(gen, successes, trials, 5)
        self.assertTrue((x.sum(axis=2) == 2).all())
        tasks = draws.draw_tasks(gen, 500, 9, 9)
        self.assertTrue((np.sort(tasks, axis=1) == np.arange(9)).all())

    def test_effects_keep_the_lift_and_the_limits(self):
        p = np.array([0.0, 0.1, 0.5, 0.9, 1.0]*4)
        for lift in (0.0, 0.2):
            e = draws.effects(np.random.default_rng(2), 1000, p, 0.3, lift)
            self.assertLess(np.abs(e.mean(axis=1)-lift).max(), 1e-9)
            self.assertTrue((e >= -p-1e-15).all() and (e <= 1-p+1e-15).all())
        self.assertFalse(draws.reachable(np.full(5, 0.9), 0.2))

    def test_flips_plant_the_effect(self):
        w = (np.random.default_rng(3).random((200000, 1, 1)) < 0.4).astype(np.int8)
        for e in (0.2, -0.2, 0.0):
            got = draws.flip(np.random.default_rng(4), w, np.full((200000, 1), e), np.full((200000, 1), 0.4)).mean()
            self.assertAlmostEqual(got, w.mean()+(e if e else 0.0), delta=0.004)

    def test_roster_and_seed(self):
        table = {"b": {f"t{i}": (1, 3, 1, 3) for i in range(40)}, "a": {f"t{i}": (1, 3, 1, 2) for i in range(40)}}
        self.assertEqual([(p.number, p.name) for p in draws.roster(table)], [(1, "b")])
        want = np.random.Generator(np.random.PCG64(np.random.SeedSequence([20261222, 2, 3, 4, 2, 1]))).random()
        self.assertEqual(draws.rng("B", 3, 4, 2, 1).random(), want)
        self.assertEqual(draws.cell_number(3, 1), 1)
        self.assertEqual(draws.cell_number(20, 3), 21)


class Planning(unittest.TestCase):
    def test_figures_by_hand(self):
        tasks = {"a": (0, 3, 3, 3), "b": (3, 3, 0, 3), "c": (1, 3, 2, 3)}
        f = planning.figures(draws.Pool(1, "s", tasks))
        self.assertAlmostEqual(f["sigma2"], (0+0+2*(2/9)*1.5)/3)
        self.assertAlmostEqual(f["tau2"], np.var([1, -1, 1/3], ddof=1)-(2*(2/9)/2)/3)
        self.assertEqual(planning.best_repeats(1, 1, 1.0, 0.0), None)
        self.assertEqual(planning.best_repeats(9, 1, 1.0, 1.0), 3)
        self.assertEqual(planning.best_repeats(1, 100, 1.0, 1.0), 1)

    def test_replay_variance_matches_the_formula(self):
        rows = planning.pool_check(pool(20))["rows"]
        self.assertEqual(len(rows), 30)
        self.assertLess(max(abs(r["ratio"]-1) for r in rows), 0.10)


class Run(unittest.TestCase):
    def test_decisions(self):
        flat = (0.10, 0.0)
        self.assertEqual(replay_run.decide(flat, (0.20, 0.0), flat, flat), dict(rule=1, recommend="3x3"))
        self.assertEqual(replay_run.decide((0.05, 0.0), (0.20, 0.0), (0.50, 0.0), (0.60, 0.0)),
                         dict(rule=2, recommend="3x3"))
        self.assertEqual(replay_run.decide((0.05, 0.0), (0.08, 0.0), (0.50, 0.0), (0.60, 0.0)),
                         dict(rule=2, recommend=None))
        self.assertEqual(replay_run.decide(flat, flat, flat, flat), dict(rule=3, recommend=None))

    def test_effects_are_averaged_over_setups_and_setup_counts_are_printed(self):
        def setup(effects, helps, harms):
            counts = dict(helps=helps, harms=harms, nothing=100-helps-harms, no_gain=0, abs_estimate=0.3*(helps+harms))
            return dict(core={"D|central|0.20|3x3": dict(rules={r: counts for r in rules.RULES}, effects=effects)})

        entry = replay_run.summarise([setup([0.2, 0.1, 0.5], 30, 10), setup([0.2, 0.3, None], 0, 0),
                                      setup([0.2, 0.2, -0.1], 10, 10)], "core", 100)["D|central|0.20|3x3"]
        self.assertAlmostEqual(entry["effects"]["spread"], 0.2)
        self.assertAlmostEqual(entry["effects"]["correlation_with_p"], 0.2)          # (0.5 - 0.1) / 2
        self.assertEqual(entry["effects"]["correlation_setups"], 2)
        row = entry["rules"]["skillcheck"]
        self.assertEqual(row["verdict_setups"], 2)
        self.assertAlmostEqual(row["wrong_sign"], (10/40+10/20)/2)
        self.assertAlmostEqual(row["exaggeration"], 1.5)
        self.assertEqual(entry["rules"]["evalstats"], "cannot speak")
        self.assertEqual([replay_run.evalstats_status(T) for T in (10, 18, 20)],
                         ["cannot speak", "see part F", "see part F"])
        p = np.array([0.1, 0.5, 0.9])
        self.assertIsNone(replay_run.effect_figures(np.full((4, 3), 0.2), p)[2])
        self.assertAlmostEqual(replay_run.effect_figures(np.tile(p, (4, 1)), p)[2], 1.0)

    def test_small_run_on_synthetic_rows_is_the_same_twice(self):
        with tempfile.TemporaryDirectory() as d:
            data = Path(d)/"rows.jsonl"
            s2.simulate(data, 3, tasks=42, setups=2, trials=3, heterogeneity=0.5)
            # a third setup with one trial per arm: outside the study roster, inside part E's primary run
            thin = [json.dumps(dict(setup="thin|model|b", condition=arm, task=f"extra-{i}", reward=1.0, error=None,
                                    verifier_error=None, source="x")) for i in range(2) for arm in s2.ARMS]
            data.write_text(data.read_text(encoding="utf-8")+"\n".join(thin)+"\n", encoding="utf-8", newline="\n")
            cells = [(3, 3), (6, 3), (9, 1), (18, 1), (20, 1)]
            for out in ("one", "two"):
                summary = replay_run.run(data, Path(d)/out, 200, 1, cells=cells)
            for suffix in (".json", ".csv"):
                self.assertEqual((Path(d)/f"one{suffix}").read_bytes(), (Path(d)/f"two{suffix}").read_bytes())
            # a resumed run: the finished setups are read back and the bytes do not change
            with unittest.mock.patch.object(replay_run, "one_setup", side_effect=AssertionError("recomputed")):
                replay_run.run(data, Path(d)/"one", 200, 1, cells=cells)
            self.assertEqual((Path(d)/"one.json").read_bytes(), (Path(d)/"two.json").read_bytes())
            self.assertEqual(summary["main"]["A|3x3"]["rules"]["vally"]["helps"] >= 0, True)
            self.assertEqual(summary["main"]["A|3x3"]["rules"]["agent_skill_eval"], "cannot speak")
            self.assertIn(summary["headline"]["main"]["central"]["rule"], (1, 2, 3))
            every, study = summary["part_e"]["all_setups"], summary["part_e"]["study_setups"]
            self.assertEqual((every["setups"], len(every["tasks"])), (3, 44))
            self.assertEqual((study["setups"], len(study["tasks"])), (2, 42))
            pools = draws.roster(draws.task_table(data))
            seeded = np.random.Generator(np.random.PCG64(np.random.SeedSequence([20261222, 5, 0, 1, 0, 0])))
            self.assertEqual(study["tasks"], replay_run.harm_per_task(pools, seeded))
            json.loads((Path(d)/"one.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
