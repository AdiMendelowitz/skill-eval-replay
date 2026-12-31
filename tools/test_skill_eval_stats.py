"""Synthetic tests for skill_eval_stats.py (unittest). Nothing here reads or writes the disk."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import math
import unittest

import numpy as np
from scipy import stats

import skill_eval_stats as ev

PIN = dict(claude_version="synthetic", model_id="m", harness_md5="0"*32, runlib_md5="0"*32,
           pricing_md5="0"*32, exclusion_cap=0)
RATES = {"m": {"input": 2e-06, "output": 1e-05, "read": 1e-07, "write_1h": 4e-06, "write_5m": 2.5e-06}}
CONFIG = dict(comparisons=[["arm_x", "arm_y"], ["arm_y", "arm_z"]], pilot_pair=["arm_y", "arm_z"],
              context_arms=dict(candidate="ctx_a", reference="ctx_b", trigger="ctx_t"),
              insample_fixture="fx_in", power_fixture="fx_g", title="Example report", open_point="note")


def rec(i, track, item, arm, cost, extra=None):
    u = {"inputTokens": 8, "outputTokens": 500, "cacheReadInputTokens": 40000, "cacheCreationInputTokens": 4000, "costUSD": cost}
    r = {k: PIN[k] for k in ("claude_version", "model_id", "harness_md5", "runlib_md5", "pricing_md5")}
    r.update(run_id="B-%04d" % i, batch_id="B", track=track, task_or_fixture_id=item, arm=arm, flags=[],
             check_exit_code=0 if track == "B" else None, triggered=True, computed_cost_total=cost,
             computed_cost_per_model={"m": cost}, modelUsage={"m": u}, unit_rates=RATES,
             usage={"input_tokens": 8, "output_tokens": 500, "cache_creation_input_tokens": 4000, "cache_read_input_tokens": 40000},
             cache_write_5m=0, cache_write_1h=4000)
    r.update(extra or {})
    return r


def context_run(i, fixture, arm, content, first=0.8):
    tri = [{"BASE": 9000, "FILE": 9000 + 50 + content, "WRAP": 50, "content": content}] * 5
    return rec(i, "A", fixture, arm, 0.06, dict(triples=tri, first_pass_score=first, second_pass_score=None, dry_run=False))


def batch(arm_costs, tasks=4, runs=3):
    out, i = [], 0
    for t in range(1, tasks+1):
        for _ in range(runs):
            for arm, cost in arm_costs:
                i += 1
                out.append(rec(i, "B", "T%02d" % t, arm, cost))
    return out, i


PREREG = dict(PIN, bootstrap_seed=1, within_seed=2, preregistered_r=5, pool_size=100, task_count=4,
              fixture_count=1, probe_count=15, probe_thresholds={"fx_g": [0.7]*5},
              unedited_content_tokens={"fx_g": 1000})


class ArchivedArithmetic(unittest.TestCase):
    def test_worked_sd_upper_factor(self):
        for df, expected in [(5, 1.46), (4, 1.56)]:
            with self.subTest(df=df):
                self.assertEqual(round(ev.sd_upper_factor(df), 2), expected)

    def test_worked_rule4_r_and_power(self):
        for cv, r, power in [(.02, 4, .98), (.03, 6, .75), (.05, 14, .36), (.08, 32, .17), (.10, 50, .12)]:
            with self.subTest(cv=cv):
                self.assertEqual((ev.rule4_r(cv), round(ev.rule4_power(5, cv), 2)), (r, power))

    def test_worked_exact_interval(self):
        for k, expected in [(5, [.48, 1.0]), (0, [0.0, .52])]:
            with self.subTest(k=k):
                self.assertEqual([round(v, 2) for v in ev.clopper_pearson(k, 5)], expected)

    def test_practical_bar_and_zero_pass_sensitivity(self):
        self.assertEqual(f"{math.log(.85):.4f}", "-0.1625")
        self.assertEqual(round(math.log(2), 2), .69)

    def test_paired_and_bootstrap_reproducible(self):
        x = [-.30, -.25, -.20, -.35, -.28, -.31]
        self.assertTrue(ev.paired(x)["pass_test"])
        self.assertFalse(ev.paired([-v for v in x])["pass_test"])
        self.assertEqual(ev.bootstrap(x, 17), ev.bootstrap(x, 17))

    def test_welch_zero_variance_and_underpowered(self):
        self.assertEqual(ev.welch_rule4([1]*5, [2]*5, 5)["reason"], "both arms have zero variance")
        self.assertEqual(ev.welch_rule4([1]*4, [2]*5, 5)["reason"], "underpowered")
        self.assertTrue(ev.welch_rule4([80, 81, 79, 80, 82], [100, 101, 99, 102, 98], 5)["pass_test"])

    def test_write_rate_blends_the_cache_write_split(self):
        rates = dict(input=1.0, write_5m=1.25, write_1h=2.0)
        self.assertEqual(ev.write_rate(dict(cache_write_5m=0, cache_write_1h=0), rates), 1.25)
        self.assertEqual(ev.write_rate(dict(cache_write_5m=100, cache_write_1h=0), rates), 1.25)
        self.assertEqual(ev.write_rate(dict(cache_write_5m=0, cache_write_1h=100), rates), 2.0)
        self.assertEqual(ev.write_rate(dict(cache_write_5m=50, cache_write_1h=50), rates), 1.625)

    def test_no_pass_divisor_and_sentinel(self):
        r = [{"computed_cost_total": 1.0, "check_exit_code": 1}]
        self.assertEqual(ev.cost_success(r), math.log(2))
        self.assertEqual(ev.cost_success(r, 1), 0)

    def test_minimum_n_is_minimal(self):
        n = ev.smallest_n(.20, .1625)
        self.assertGreaterEqual(ev.paired_power(n, .20), .8)
        self.assertLess(ev.paired_power(n-1, .20), .8)


class ConfigParameters(unittest.TestCase):
    def test_config_names_drive_comparisons_and_stay_out_of_constants(self):
        records, _ = batch([("arm_x", 0.04), ("arm_y", 0.02), ("arm_z", 0.03)])
        res = ev.analyse(records, PREREG, "final", CONFIG)
        self.assertEqual(list(res["task_comparisons"]), ["arm_x against arm_y", "arm_y against arm_z"])
        self.assertEqual(res["constants"], dict(ev.CONSTANTS, **PREREG))
        text = ev.render(res)
        self.assertNotIn("Example report", text)
        self.assertEqual(res["open_point"], "note")
        self.assertTrue(math.isclose(res["task_comparisons"]["arm_x against arm_y"]["primary"]["mean"], math.log(2), abs_tol=1e-12))

    def test_no_config_means_no_arm_names_and_no_open_point(self):
        records, _ = batch([("arm_x", 0.04), ("arm_y", 0.02)])
        res = ev.analyse(records, PREREG)
        self.assertEqual(res["task_comparisons"], {})
        self.assertNotIn("open_point", res)

    def test_stage_s3_drops_rule_verdicts_and_unknown_stage_is_rejected(self):
        records, _ = batch([("arm_x", 0.04), ("arm_y", 0.02)])
        res = ev.analyse(records, PREREG, "s3", CONFIG)
        for comparison in res["task_comparisons"].values():
            self.assertNotIn("rule1_pass", comparison)
            self.assertNotIn("practical_pass", comparison)
        with self.assertRaises(ValueError):
            ev.analyse(records, PREREG, "baseline", CONFIG)

    def test_insample_fixture_label_and_skipped_fixture(self):
        records, i = batch([("arm_x", 0.04), ("arm_y", 0.02)])
        records.append(context_run(i+1, "fx_in", "ctx_b", 2000))
        records.append(context_run(i+2, "fx_g", "ctx_b", 2000))
        res = ev.analyse(records, PREREG, "s3", CONFIG)
        self.assertEqual(res["context"]["skipped_without_threshold"], {"fx_in": 1})
        self.assertEqual(res["context"]["verdicts"]["fx_g"]["label"], "gating")
        c = dict(ev.CONSTANTS, **dict(PREREG, probe_thresholds={"fx_in": [0.7]*5, "fx_g": [0.7]*5},
                                      unedited_content_tokens={"fx_in": 1000, "fx_g": 1000}))
        again = ev.context_runs(records[-2:], c, CONFIG)
        self.assertEqual(again["verdicts"]["fx_in"]["label"], "in-sample; never gates")

    def test_rule4_from_sizes_matches_bound_at_n5_and_grows_with_cv(self):
        c = dict(ev.CONSTANTS, **PREREG)
        sizes = [2000, 2010, 2020, 2030, 2040]
        out = ev.rule4_from_sizes(sizes, c)
        cv = float(np.std(sizes, ddof=1)/np.mean(sizes))
        self.assertTrue(math.isclose(out["upper_cv"], cv*ev.sd_upper_factor(4, 0.80)))
        low = ev.rule4_from_sizes([2000, 2010, 2020, 2030, 2040, 2050], c)["rule4_r"]
        high = ev.rule4_from_sizes([1800, 2400, 2000, 2600, 1900, 2200], c)["rule4_r"]
        self.assertGreater(high, low)
        with self.assertRaises(ValueError):
            ev.rule4_from_sizes([2000], c)

    def test_power_report_needs_its_config(self):
        with self.assertRaises(ValueError):
            ev.power_report({}, {}, [], dict(ev.CONSTANTS, **PREREG), None)


def reference_bca(Ca, Cb, Sa, Sb, B, seed, level=0.95):
    """Slow loop version of method section 3 for data where every resample has a success in both arms, used as an
    independent reference."""
    T = len(Ca)
    theta = math.log((sum(Ca)/sum(Sa))/(sum(Cb)/sum(Sb)))
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(T, np.full(T, 1.0/T), size=B)
    boot = []
    for row in counts:
        ca = sum(row[t]*Ca[t] for t in range(T)); cb = sum(row[t]*Cb[t] for t in range(T))
        sa = sum(row[t]*Sa[t] for t in range(T)); sb = sum(row[t]*Sb[t] for t in range(T))
        if sa > 0 and sb > 0:
            boot.append(math.log((ca/sa)/(cb/sb)))
    less = sum(v < theta for v in boot); equal = sum(v == theta for v in boot)
    z0 = stats.norm.ppf((less+0.5*equal)/len(boot))
    jack = []
    for i in range(T):
        k = [t for t in range(T) if t != i]
        jack.append(math.log((sum(Ca[t] for t in k)/sum(Sa[t] for t in k))/(sum(Cb[t] for t in k)/sum(Sb[t] for t in k))))
    m = sum(jack)/T
    s2 = sum((m-j)**2 for j in jack); s3 = sum((m-j)**3 for j in jack)
    a = s3/(6*s2**1.5) if s2 else 0.0
    out = []
    for zj in (stats.norm.ppf((1-level)/2), stats.norm.ppf(1-(1-level)/2)):
        out.append(stats.norm.cdf(z0+(z0+zj)/(1-a*(z0+zj))))
    return theta, z0, a, [float(v) for v in np.quantile(boot, out)]


class RatioOfCostPerSuccess(unittest.TestCase):
    Ca = [2.0, 4.0, 1.5, 3.0, 2.5]
    Cb = [3.0, 3.0, 2.0, 3.5, 3.0]
    Sa = [1, 2, 1, 2, 2]
    Sb = [1, 1, 2, 1, 1]

    def test_hand_computed_point_estimate(self):
        res = ev.ratio_cps([2.0, 4.0], [3.0, 3.0], [1, 2], [1, 1], B=50, seed=1)
        self.assertTrue(math.isclose(res["theta"], math.log(2/3), rel_tol=1e-15))
        self.assertTrue(math.isclose(res["ratio"], 2/3, rel_tol=1e-15))

    def test_point_estimate_is_aggregate_not_mean_of_task_ratios(self):
        Ca, Cb, Sa, Sb = [1.0, 9.0], [1.0, 3.0], [1, 3], [1, 1]
        res = ev.ratio_cps(Ca, Cb, Sa, Sb, B=50, seed=1)
        wrong = math.log(np.mean([(Ca[i]/Sa[i])/(Cb[i]/Sb[i]) for i in range(2)]))
        self.assertTrue(math.isclose(res["theta"], math.log((10/4)/(4/2)), rel_tol=1e-15))
        self.assertGreater(abs(res["theta"]-wrong), 0.05)

    def test_matches_loop_reference(self):
        res = ev.ratio_cps(self.Ca, self.Cb, self.Sa, self.Sb, B=1999, seed=5)
        theta, z0, a, interval = reference_bca(self.Ca, self.Cb, self.Sa, self.Sb, 1999, 5)
        self.assertTrue(res["interval_defined"])
        self.assertTrue(math.isclose(res["theta"], theta, rel_tol=1e-12))
        self.assertTrue(math.isclose(res["z0"], z0, rel_tol=1e-10, abs_tol=1e-12))
        self.assertTrue(math.isclose(res["a"], a, rel_tol=1e-10, abs_tol=1e-12))
        for got, want in zip(res["interval"], interval):
            self.assertTrue(math.isclose(got, want, rel_tol=1e-12))
        self.assertTrue(math.isclose(res["ratio_interval"][0], math.exp(res["interval"][0]), rel_tol=1e-15))

    def test_reference_would_catch_a_wrong_interval(self):
        # On these data the BCa correction moves both bounds; the reference must tell the BCa interval from the
        # uncorrected percentile interval of the same draws, and ratio_cps must match the BCa reference, not the other.
        res = ev.ratio_cps(self.Ca, self.Cb, self.Sa, self.Sb, B=1999, seed=5)
        theta, z0, a, interval = reference_bca(self.Ca, self.Cb, self.Sa, self.Sb, 1999, 5)
        counts = np.random.default_rng(5).multinomial(5, np.full(5, 0.2), size=1999)
        boot = np.log(((counts @ self.Ca)/(counts @ self.Sa))/((counts @ self.Cb)/(counts @ self.Sb)))
        percentile = np.quantile(boot, [0.025, 0.975]).tolist()
        self.assertGreater(abs(z0)+abs(a), 1e-3)
        for want, wrong in zip(interval, percentile):
            self.assertGreater(abs(want-wrong), 1e-6)
        for got, want in zip(res["interval"], interval):
            self.assertTrue(math.isclose(got, want, rel_tol=1e-12), (got, want))
        self.assertLessEqual(res["interval"][0], res["theta"])
        self.assertLessEqual(res["theta"], res["interval"][1])

    def test_identical_tasks_give_degenerate_interval(self):
        res = ev.ratio_cps([2.0]*4, [3.0]*4, [1]*4, [1]*4, B=99, seed=2)
        self.assertEqual(res["z0"], 0.0)
        self.assertEqual(res["a"], 0.0)
        self.assertEqual(res["interval"], [math.log(2/3)]*2)

    def test_same_seed_same_answer_different_seed_differs(self):
        args = (self.Ca, self.Cb, self.Sa, self.Sb)
        self.assertEqual(ev.ratio_cps(*args, B=199, seed=3), ev.ratio_cps(*args, B=199, seed=3))
        self.assertNotEqual(ev.ratio_cps(*args, B=199, seed=3)["interval"], ev.ratio_cps(*args, B=199, seed=4)["interval"])

    def test_zero_successes_make_the_estimate_undefined(self):
        res = ev.ratio_cps([1.0, 2.0], [1.0, 2.0], [0, 0], [1, 1], B=50, seed=1)
        self.assertFalse(res["defined"])
        self.assertNotIn("theta", res)

    def test_more_than_five_per_cent_undefined_replicates_voids_the_interval(self):
        # A replicate is undefined only when both arms have zero successes: here a quarter of the two-task resamples draw
        # task 2 twice, which has no success in either arm.
        res = ev.ratio_cps([1.0, 1.0], [1.0, 1.0], [3, 0], [1, 0], B=400, seed=1)
        self.assertTrue(res["defined"])
        self.assertFalse(res["interval_defined"])
        self.assertLess(res["B_defined"], 400)
        self.assertIn("5 per cent", res["reason"])
        # zero successes in arm a only is +inf in the ordering, not undefined: every replicate is kept
        kept = ev.ratio_cps([1.0, 1.0], [1.0, 1.0], [3, 0], [1, 1], B=400, seed=1)
        self.assertEqual(kept["B_defined"], 400)

    def test_undefined_jackknife_value_voids_the_interval(self):
        T = 40
        Sa = [0]*T; Sa[0] = 5
        res = ev.ratio_cps([1.0]*T, [1.0]*T, Sa, [1]*T, B=999, seed=1)
        self.assertFalse(res["interval_defined"])


class PassRateDifference(unittest.TestCase):
    def test_hand_computed_interval(self):
        res = ev.passrate_diff([3, 2, 4], [5, 5, 5], [2, 2, 3], [5, 5, 5], margin=0.05)
        delta = np.array([.2, 0.0, .2])
        sd = math.sqrt(((delta-delta.mean())**2).sum()/2)
        half = 4.302652729911275*sd/math.sqrt(3)
        self.assertTrue(math.isclose(res["mean"], 0.4/3, rel_tol=1e-12))
        self.assertTrue(math.isclose(res["interval"][0], 0.4/3-half, rel_tol=1e-9))
        self.assertTrue(math.isclose(res["interval"][1], 0.4/3+half, rel_tol=1e-9))
        self.assertEqual(res["df"], 2)

    def test_non_inferiority_holds_when_lower_bound_exceeds_minus_margin(self):
        res = ev.passrate_diff([10]*5, [10]*5, [9, 10, 10, 9, 10], [10]*5, margin=0.2)
        self.assertTrue(res["non_inferior"])

    def test_non_inferiority_fails_when_lower_bound_is_below(self):
        res = ev.passrate_diff([5, 6, 4, 5], [10]*4, [9, 10, 9, 10], [10]*4, margin=0.05)
        self.assertLess(res["interval"][0], -0.05)
        self.assertFalse(res["non_inferior"])

    def test_bound_equal_to_minus_margin_is_not_non_inferior(self):
        args = ([1, 2, 1], [4, 4, 4], [2, 2, 2], [4, 4, 4])                  # differences -0.25, 0, -0.25: sd above 0
        lower = ev.passrate_diff(*args)["interval"][0]
        self.assertFalse(ev.passrate_diff(*args, margin=-lower)["non_inferior"])
        self.assertTrue(ev.passrate_diff(*args, margin=-lower+1e-9)["non_inferior"])
        # zero spread: the interval is undefined, so no margin makes it non-inferior
        flat = ev.passrate_diff([1, 1, 1], [4, 4, 4], [2, 2, 2], [4, 4, 4], margin=0.3)
        self.assertFalse(flat["defined"])
        self.assertFalse(flat["non_inferior"])

    def test_zero_sd_leaves_the_interval_undefined(self):
        res = ev.passrate_diff([4, 4, 4], [5, 5, 5], [3, 3, 3], [5, 5, 5], margin=0.5)
        self.assertFalse(res["defined"])
        self.assertNotIn("interval", res)
        self.assertFalse(res["non_inferior"])
        self.assertTrue(math.isclose(res["mean"], 0.2))
        self.assertEqual(res["sd"], 0.0)
        self.assertIn("zero spread", res["reason"])

    def test_single_task_is_undefined(self):
        self.assertFalse(ev.passrate_diff([4], [5], [3], [5])["defined"])


def exposure_runs():
    runs = []
    for t in ("t1", "t2"):
        for i in range(5):
            runs.append(dict(task=t, arm="assigned", success=i < 4, cost=1.0, exposed=(t == "t1" and i < 5) or (t == "t2" and i < 1)))
            runs.append(dict(task=t, arm="forced", success=i < 4, cost=0.5, exposed=True))
            runs.append(dict(task=t, arm="base", success=i < 3, cost=1.5))
    return runs


class IntentionToTreat(unittest.TestCase):
    def test_trigger_interval_is_clopper_pearson_of_the_assigned_arm(self):
        out = ev.intention_to_treat(exposure_runs(), "assigned", "base", forced="forced", B=99, seed=1)
        self.assertEqual((out["trigger"]["k"], out["trigger"]["n"]), (6, 10))
        self.assertEqual(out["trigger"]["interval"], ev.clopper_pearson(6, 10))
        self.assertAlmostEqual(out["trigger"]["interval"][0], stats.beta.ppf(.025, 6, 5))

    def test_closed_form_edges_of_the_trigger_interval(self):
        runs = [dict(task="t", arm="a", success=True, cost=1.0, exposed=True) for _ in range(10)]
        self.assertAlmostEqual(ev.trigger_rate(runs, "a")["interval"][0], 0.025**0.1, places=12)
        runs = [dict(task="t", arm="a", success=True, cost=1.0, exposed=False) for _ in range(10)]
        self.assertAlmostEqual(ev.trigger_rate(runs, "a")["interval"][1], 1-0.025**0.1, places=12)

    def test_itt_counts_every_run_and_is_not_rescaled(self):
        runs = exposure_runs()
        out = ev.intention_to_treat(runs, "assigned", "base", forced="forced", B=99, seed=1)
        direct = math.log((20/8)/(30/6))
        self.assertTrue(math.isclose(out["itt"]["ratio"]["theta"], direct, rel_tol=1e-12))
        self.assertFalse(math.isclose(out["itt"]["ratio"]["theta"], direct/0.6, rel_tol=1e-3))
        self.assertTrue(math.isclose(out["forced"]["ratio"]["theta"], math.log((10/8)/(30/6)), rel_tol=1e-12))

    def test_effects_are_reported_side_by_side_and_never_combined(self):
        out = ev.intention_to_treat(exposure_runs(), "assigned", "base", forced="forced", B=99, seed=1)
        self.assertEqual(set(out), {"itt", "forced", "trigger"})
        self.assertNotIn("complier", ev.json.dumps(out, default=str).lower())

    def test_missing_exposure_flag_is_an_error(self):
        runs = [dict(task="t", arm="a", success=True, cost=1.0)]
        with self.assertRaises(ValueError):
            ev.trigger_rate(runs, "a")

    def test_tasks_without_both_arms_are_ignored(self):
        runs = exposure_runs()+[dict(task="t3", arm="assigned", success=True, cost=9.0, exposed=True)]
        self.assertEqual(ev.tasks_from_runs(runs, "assigned", "base")["tasks"], ["t1", "t2"])
        with self.assertRaises(ValueError):
            ev.tasks_from_runs(runs, "assigned", "nobody")


def fake_power(threshold):
    def fn(T, n, p, r, **kw):
        return dict(power=1.0 if (r <= threshold) else 0.0)
    return fn


def fake_runs_power(threshold):
    def fn(T, n, p, r, **kw):
        return dict(power=1.0 if n >= threshold else 0.0)
    return fn


class PowerMdeRuns(unittest.TestCase):
    def test_large_effect_with_many_tasks_has_high_power(self):
        res = ev.power(87, 10, 0.95, 0.5, S=30, B=199, seed=11)
        self.assertGreaterEqual(res["power"], 0.9)
        self.assertTrue(math.isclose(res["mc_se"], math.sqrt(res["power"]*(1-res["power"])/30)))

    def test_no_effect_has_low_power(self):
        res = ev.power(87, 10, 0.95, 1.0, S=30, B=199, seed=11)
        self.assertLessEqual(res["power"], 0.1)

    def test_decision_rule_requires_all_three_conditions(self):
        rng = np.random.default_rng(1)
        n = np.full(40, 10.0)
        ds = dict(Ca=np.full(40, 5.0)+rng.normal(0, .1, 40), Cb=np.full(40, 10.0)+rng.normal(0, .1, 40),
                  Sa=9.0+np.arange(40) % 2, Sb=np.full(40, 9.0), na=n, nb=n)
        self.assertTrue(ev.decision(ds, 199, np.random.default_rng(2)))
        # equal pass rates on every task: zero spread, undefined pass-rate interval, so the rule fails
        self.assertFalse(ev.decision(dict(ds, Sa=np.full(40, 9.0)), 199, np.random.default_rng(2)))
        self.assertFalse(ev.decision(ds, 199, np.random.default_rng(2), bar=0.4))
        worse = dict(ds, Sa=5.0+np.arange(40) % 2)            # differences -0.4 and -0.3: defined interval below -0.05
        self.assertFalse(ev.decision(worse, 199, np.random.default_rng(2)))
        none = dict(ds, Sa=np.zeros(40))
        self.assertFalse(ev.decision(none, 199, np.random.default_rng(2)))

    def test_mde_returns_largest_ratio_reaching_the_target(self):
        self.assertEqual(ev.mde(12, 5, .5, power_fn=fake_power(0.70))["mde_ratio"], 0.70)

    def test_mde_is_none_when_no_ratio_reaches_the_target(self):
        self.assertIsNone(ev.mde(12, 5, .5, power_fn=fake_power(0.40))["mde_ratio"])

    def test_runs_for_power_returns_smallest_trials(self):
        self.assertEqual(ev.runs_for_power(12, .5, .8, power_fn=fake_runs_power(8))["trials_per_task"], 8)
        self.assertEqual(ev.runs_for_power(12, .5, .8, power_fn=fake_runs_power(9))["trials_per_task"], 10)

    def test_runs_for_power_is_none_when_never_reached(self):
        self.assertIsNone(ev.runs_for_power(12, .5, .8, power_fn=fake_runs_power(31))["trials_per_task"])

    def test_scan_grids_follow_the_method(self):
        self.assertEqual(ev.MDE_RATIOS, [0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.65, 0.60, 0.55, 0.50])
        self.assertEqual(ev.TRIALS, [3, 5, 8, 10, 15, 20, 30])


class DataGeneratingProcess(unittest.TestCase):
    T = 20000

    def test_success_rate_equals_p_in_both_arms(self):
        ds = ev.simulate_dataset(np.random.default_rng(1), self.T, 4, 0.5, 0.8)
        for key in ("Sa", "Sb"):
            self.assertAlmostEqual(ds[key].sum()/(self.T*4), 0.5, delta=0.01)

    def test_mean_cost_ratio_equals_r_and_not_another_value(self):
        ds = ev.simulate_dataset(np.random.default_rng(2), self.T, 3, 0.5, 0.8)
        ratio = ds["Ca"].sum()/ds["Cb"].sum()
        self.assertAlmostEqual(ratio, 0.8, delta=0.02)
        self.assertGreater(abs(ratio-1.0), 0.1)

    def test_log_cost_mean_matches_closed_form(self):
        costs = ev.run_costs(np.random.default_rng(3), self.T, 3, 1.0)
        self.assertAlmostEqual(float(np.log(costs).mean()), -(0.5**2+0.5**2)/2, delta=0.01)
        self.assertAlmostEqual(float(costs.mean()), 1.0, delta=0.02)

    def test_task_effect_is_shared_between_arms(self):
        ds = ev.simulate_dataset(np.random.default_rng(4), self.T, 3, 0.5, 1.0)
        shared = np.corrcoef(np.log(ds["Ca"]), np.log(ds["Cb"]))[0, 1]
        self.assertGreater(shared, 0.3)
        a = ev.run_costs(np.random.default_rng(4), 5000, 3, 1.0)
        b = ev.run_costs(np.random.default_rng(5), 5000, 3, 1.0)
        self.assertLess(abs(np.corrcoef(np.log(a.sum(axis=1)), np.log(b.sum(axis=1)))[0, 1]), 0.05)

    def test_pass_rate_copula_correlation(self):
        pa, pb = ev.task_pass_rates(np.random.default_rng(6), self.T, 0.5)
        target = 6/math.pi*math.asin(0.5/2)
        self.assertAlmostEqual(float(stats.spearmanr(pa, pb).statistic), target, delta=0.02)
        pa, pb = ev.task_pass_rates(np.random.default_rng(6), self.T, 0.5, rho=0.0)
        self.assertLess(abs(float(stats.spearmanr(pa, pb).statistic)), 0.03)

    def test_beta_margin_has_the_stated_variance(self):
        pa, _ = ev.task_pass_rates(np.random.default_rng(7), self.T, 0.5)
        self.assertAlmostEqual(float(pa.var()), 0.5*0.5/(10+1), delta=0.003)

    def test_same_generator_state_same_dataset(self):
        a = ev.simulate_dataset(np.random.default_rng(8), 12, 3, 0.5, 0.8)
        b = ev.simulate_dataset(np.random.default_rng(8), 12, 3, 0.5, 0.8)
        for key in a:
            self.assertTrue(np.array_equal(a[key], b[key]))


def always(interval):
    def fn(Ca, Cb, Sa, Sb, B=0, rng=None):
        return dict(interval_defined=interval is not None, interval=interval)
    return fn


class CoverageStudy(unittest.TestCase):
    def test_grid_has_36_cells_in_method_order(self):
        g = ev.grid()
        self.assertEqual(len(g), 36)
        self.assertEqual(g[0], (12, 3, 0.05, 1.0))
        self.assertEqual(g[1], (12, 3, 0.05, 0.8))
        self.assertEqual(g[2], (12, 3, 0.5, 1.0))
        self.assertEqual(g[6], (12, 5, 0.05, 1.0))
        self.assertEqual(g[18], (87, 3, 0.05, 1.0))
        self.assertEqual(g[35], (87, 10, 0.95, 0.8))

    def test_columns_are_exactly_the_method_columns(self):
        self.assertEqual(ev.COVERAGE_COLUMNS, ["T", "n", "p", "r", "R", "coverage", "mc_se", "undefined_fraction", "chunk_seed", "cell_index", "seconds"])
        row = ev.coverage_cell(1, R=2, B=9, chunk_seed=5, ratio_fn=always([-9.0, 9.0]))
        self.assertEqual(list(row), ev.COVERAGE_COLUMNS)
        self.assertEqual((row["T"], row["n"], row["p"], row["r"], row["cell_index"], row["chunk_seed"]), (12, 3, 0.05, 0.8, 1, 5))

    def test_interval_containing_truth_counts_as_coverage(self):
        row = ev.coverage_cell(1, R=4, B=9, chunk_seed=5, ratio_fn=always([math.log(0.8)-0.1, math.log(0.8)+0.1]))
        self.assertEqual((row["coverage"], row["undefined_fraction"], row["mc_se"]), (1.0, 0.0, 0.0))

    def test_interval_missing_truth_is_non_coverage(self):
        row = ev.coverage_cell(1, R=4, B=9, chunk_seed=5, ratio_fn=always([0.1, 0.2]))
        self.assertEqual((row["coverage"], row["undefined_fraction"]), (0.0, 0.0))

    def test_undefined_interval_counts_as_non_coverage_and_is_reported(self):
        row = ev.coverage_cell(1, R=4, B=9, chunk_seed=5, ratio_fn=always(None))
        self.assertEqual((row["coverage"], row["undefined_fraction"]), (0.0, 1.0))

    def test_mc_se_formula(self):
        row = ev.coverage_cell(0, R=20, B=99, chunk_seed=3)
        self.assertTrue(math.isclose(row["mc_se"], math.sqrt(row["coverage"]*(1-row["coverage"])/20)))

    def test_cell_stream_follows_the_seed_scheme(self):
        seen = []

        def spy(Ca, Cb, Sa, Sb, B=0, rng=None):
            seen.append(float(rng.random()))
            return dict(interval_defined=False)
        ev.coverage_cell(7, R=2, B=9, chunk_seed=42, ratio_fn=spy)
        rng = np.random.default_rng(np.random.SeedSequence([42, 7]))
        T, n, p, r = ev.grid()[7]
        want = []
        for _ in range(2):
            ev.simulate_dataset(rng, T, n, p, r)
            want.append(float(rng.random()))
        self.assertEqual(seen, want)
        other = []
        ev.coverage_cell(8, R=1, B=9, chunk_seed=42, ratio_fn=lambda *a, rng=None, **k: other.append(float(rng.random())) or dict(interval_defined=False))
        self.assertNotEqual(other[0], seen[0])

    def test_csv_round_trip_and_merge_orders_by_cell(self):
        r1 = ev.coverage_cell(3, R=2, B=9, chunk_seed=1, ratio_fn=always(None))
        r2 = ev.coverage_cell(1, R=2, B=9, chunk_seed=2, ratio_fn=always(None))
        merged = ev.merge_csv_texts([ev.rows_to_csv([r1]), ev.rows_to_csv([r2])])
        lines = merged.splitlines()
        self.assertEqual(lines[0], ",".join(ev.COVERAGE_COLUMNS))
        self.assertEqual([int(l.split(",")[9]) for l in lines[1:]], [1, 3])
        self.assertNotIn("\r", merged)

    def test_merge_rejects_duplicate_cells_and_wrong_columns(self):
        r = ev.coverage_cell(3, R=2, B=9, chunk_seed=1, ratio_fn=always(None))
        with self.assertRaises(ValueError):
            ev.merge_csv_texts([ev.rows_to_csv([r]), ev.rows_to_csv([r])])
        with self.assertRaises(ValueError):
            ev.merge_csv_texts(["a,b\n1,2\n"])

    def test_cell_range_parsing(self):
        self.assertEqual(ev.parse_cells("0-3"), [0, 1, 2, 3])
        self.assertEqual(ev.parse_cells("4,9,35"), [4, 9, 35])
        with self.assertRaises(ValueError):
            ev.parse_cells("30-36")

    def test_real_estimator_covers_a_well_behaved_cell_at_small_scale(self):
        row = ev.coverage_cell(30, R=12, B=199, chunk_seed=9)
        self.assertGreaterEqual(row["coverage"], 0.6)


class CommandLine(unittest.TestCase):
    def test_subcommands_parse(self):
        p = ev.build_parser()
        self.assertEqual(p.parse_args(["analyse", "logs", "prereg.json", "--json", "o.json", "--stage", "s3", "--config", "c.json"]).stage, "s3")
        self.assertEqual(p.parse_args(["coverage", "--cells", "0-3", "--R", "50", "--seed", "7", "--out", "c.csv"]).R, 50)
        self.assertEqual(p.parse_args(["timing", "--cells", "0,5", "--R", "3", "--seed", "7"]).cells, "0,5")
        self.assertEqual(p.parse_args(["merge", "a.csv", "b.csv", "--out", "all.csv"]).out.name, "all.csv")
        self.assertEqual(p.parse_args(["ratio", "runs.json", "--a", "x", "--b", "y"]).B, 1999)


class AmendmentTwo(unittest.TestCase):
    """Input checks, the hand-computed acceleration, structure config and grid U (docs/METHOD.md, sections 1, 3, 2 and 8)."""

    GOOD = dict(task="t1", arm="a", success=True, cost=0.5)

    def test_tasks_from_runs_rejects_each_bad_field(self):
        bad = [("not a mapping", "x"), ("missing field task", {k: v for k, v in self.GOOD.items() if k != "task"}),
               ("missing field cost", {k: v for k, v in self.GOOD.items() if k != "cost"}),
               ("task must be a non-empty string", dict(self.GOOD, task="")),
               ("arm must be a non-empty string", dict(self.GOOD, arm=3)),
               ("success must be a bool", dict(self.GOOD, success=1)),
               ("cost must be a finite number above 0", dict(self.GOOD, cost=True)),
               ("cost must be a finite number above 0", dict(self.GOOD, cost="0.5")),
               ("cost must be a finite number above 0", dict(self.GOOD, cost=float("nan"))),
               ("cost must be a finite number above 0", dict(self.GOOD, cost=0.0)),
               ("cost must be a finite number above 0", dict(self.GOOD, cost=-1.0)),
               ("cost must be a finite number above 0", dict(self.GOOD, cost=float("inf"))),
               ("cost must be a finite number above 0", dict(self.GOOD, cost=10**400)),
               ("cost must be a finite number above 0", dict(self.GOOD, cost=np.bool_(True))),
               ("missing field arm", {k: v for k, v in self.GOOD.items() if k != "arm"}),
               ("missing field success", {k: v for k, v in self.GOOD.items() if k != "success"}),
               ("task must be a non-empty string", dict(self.GOOD, task=7)),
               ("success must be a bool", dict(self.GOOD, success="yes")),
               ("arm must be a non-empty string", dict(self.GOOD, arm=""))]
        for message, run in bad:
            with self.subTest(message=message, run=run):
                runs = [dict(self.GOOD), dict(self.GOOD, arm="b"), run]
                with self.assertRaisesRegex(ValueError, "run 2: .*" + message):
                    ev.tasks_from_runs(runs, "a", "b")

    def test_numpy_numbers_and_other_mappings_are_accepted(self):
        from types import MappingProxyType
        runs = [MappingProxyType(dict(self.GOOD, cost=np.float32(0.5))), dict(self.GOOD, arm="b", cost=np.int64(2)),
                dict(self.GOOD, arm="b", success=np.bool_(False), cost=1)]
        t = ev.tasks_from_runs(runs, "a", "b")
        self.assertEqual((t["Ca"].tolist(), t["Cb"].tolist(), t["Sb"].tolist()), ([0.5], [3.0], [1.0]))

    def test_a_generator_of_runs_is_aggregated(self):
        runs = (r for r in [dict(self.GOOD), dict(self.GOOD, arm="b", cost=2.0)])
        self.assertEqual(ev.tasks_from_runs(runs, "a", "b")["Cb"].tolist(), [2.0])

    def test_runs_of_other_arms_are_checked_too(self):
        runs = [dict(self.GOOD), dict(self.GOOD, arm="b"), dict(self.GOOD, arm="c", cost=-1.0)]
        with self.assertRaisesRegex(ValueError, "run 2"):
            ev.tasks_from_runs(runs, "a", "b")

    def test_valid_runs_still_aggregate(self):
        runs = [dict(self.GOOD), dict(self.GOOD, success=False, cost=1), dict(self.GOOD, arm="b", cost=2.0)]
        t = ev.tasks_from_runs(runs, "a", "b")
        self.assertEqual((t["Ca"].tolist(), t["Sa"].tolist(), t["na"].tolist()), ([1.5], [1.0], [2.0]))

    def test_acceleration_hand_computed(self):
        # Leave-one-task-out values ln 2.5, ln 2, ln 1.5 (docs/METHOD.md, section 3); a = 0.014745 by hand.
        j = [math.log(2.5), math.log(2.0), math.log(1.5)]
        m = sum(j)/3
        d = [m-x for x in j]
        closed = sum(x**3 for x in d)/(6*sum(x*x for x in d)**1.5)
        jack = ev.jackknife_values([1, 2, 3], [1, 1, 1], [1, 1, 1], [1, 1, 1])
        self.assertEqual(jack.tolist(), [math.log(2.5), math.log(2.0), math.log(1.5)])
        a = ev.bca_acceleration(jack)
        self.assertAlmostEqual(a, 0.0147453, delta=1e-6)
        self.assertAlmostEqual(a, closed, delta=1e-12)
        res = ev.ratio_cps([1, 2, 3], [1, 1, 1], [1, 1, 1], [1, 1, 1], seed=1)
        self.assertTrue(res["interval_defined"])
        self.assertEqual(res["a"], a)

    def test_acceleration_is_zero_for_identical_tasks(self):
        self.assertEqual(ev.bca_acceleration(ev.jackknife_values([1, 1], [1, 1], [1, 1], [1, 1])), 0.0)

    def test_structure_defaults_overrides_and_unknown_keys(self):
        with self.assertRaisesRegex(ValueError, "structure must be a mapping"):
            ev.make_config(dict(structure=[("pilot_tasks", 7)]))
        cfg = ev.make_config(dict(structure=dict(pilot_tasks=7)))
        self.assertEqual(cfg["structure"]["pilot_tasks"], 7)
        self.assertEqual(cfg["structure"]["triples_per_run"], 5)
        self.assertEqual(ev.make_config()["structure"], ev.DEFAULT_STRUCTURE)
        with self.assertRaisesRegex(ValueError, "unknown structure keys"):
            ev.make_config(dict(structure=dict(pilot_task=7)))
        for bad in (dict(budget_runs=[4]), dict(budget_runs=[9, 4]), dict(pilot_runs=0), dict(min_pool=2.5),
                    dict(triples_per_run=True), dict(budget_runs=5), dict(reference_runs=1), dict(pilot_tasks=1),
                    dict(first_pass_per_probe=4, max_pass_per_probe=3)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ev.make_config(dict(structure=bad))

    def test_structure_default_cannot_be_mutated_through_a_config(self):
        cfg = ev.make_config()
        self.assertIsInstance(cfg["structure"]["budget_runs"], tuple)
        cfg["structure"]["pilot_runs"] = 99
        self.assertEqual(ev.make_config()["structure"]["pilot_runs"], 5)
        self.assertEqual(ev.DEFAULT_STRUCTURE["budget_runs"], (4, 50))

    def test_each_structure_key_reaches_its_use(self):
        st = dict(pilot_tasks=4, pilot_runs=3, reference_runs=4, arms_in_budget=2, base_invocations=10,
                  first_pass_per_probe=2, max_pass_per_probe=7, budget_runs=[5, 6], min_pool=20, pool_multiplier=3)
        records, i = batch([("arm_y", 0.02), ("arm_z", 0.03)], tasks=4, runs=3)
        for k, r in enumerate(records):
            r["computed_cost_total"] *= 1+0.13*(k % 7)  # spread, so the pilot variances are not zero
        sizes = [2000, 2010, 2030, 2060]
        records += [context_run(i+1+k, "fx_g", "ctx_b", v) for k, v in enumerate(sizes)]
        with self.assertRaisesRegex(ValueError, "pilot power needs 5 runs per task and arm"):
            ev.analyse(records, PREREG, "pilot", CONFIG)
        res = ev.analyse(records, PREREG, "pilot", dict(CONFIG, structure=st))["power"]
        self.assertEqual([row["r"] for row in res["budget"]], [5, 6])
        for row in res["budget"]:
            r = row["r"]
            self.assertEqual(row["task_runs"], 2*4*r)
            self.assertEqual(row["context_runs"], 2*1*r)
            self.assertEqual(row["context_invocations_first"], 2*1*r*(10+2*15))
            self.assertEqual(row["context_invocations_max"], 2*1*r*(10+7*15))
        for row in res["task_counts"]:
            self.assertEqual(row["required_pool"], max(20, 3*row["held_out_tasks"]))
            self.assertAlmostEqual(row["sd"], math.sqrt(res["between_variance"]+res["within_variance"]*3/row["repeats"]), delta=1e-15)
        cv = float(np.std(sizes, ddof=1)/np.mean(sizes))
        self.assertAlmostEqual(res["upper_cv"], cv*ev.sd_upper_factor(3, 0.80), delta=1e-15)
        cells = {}
        for r in records:
            if r["track"] == "B":
                cells.setdefault((r["task_or_fixture_id"], r["arm"]), []).append(r)
        rng = np.random.default_rng(PREREG["within_seed"])
        within = []
        for task in sorted({t for t, _ in cells}):
            arms = [cells[task, "arm_y"], cells[task, "arm_z"]]
            sim = []
            for _ in range(ev.CONSTANTS["within_resamples"]):
                draw = [[a[j] for j in rng.integers(0, 3, 3)] for a in arms]
                sim.append(ev.cost_success(draw[0], 0.5)-ev.cost_success(draw[1], 0.5))
            within.append(float(np.var(sim, ddof=1)))
        self.assertEqual(res["within_variance"], float(np.mean(within)))
        bad = dict(st, pilot_tasks=6)
        with self.assertRaisesRegex(ValueError, "pilot requires 6 tasks and 4 reference-arm runs"):
            ev.analyse(records, PREREG, "pilot", dict(CONFIG, structure=bad))

    def test_triples_and_probe_scores_are_separate_keys(self):
        records = [context_run(1, "fx_g", "ctx_b", 2000)]
        c = dict(ev.CONSTANTS, **PREREG)
        with self.assertRaisesRegex(ValueError, "must have 4 triples"):
            ev.context_runs(records, c, dict(CONFIG, structure=dict(triples_per_run=4, probe_scores=3)))
        with self.assertRaisesRegex(ValueError, "requires 3 unedited scores"):
            ev.context_runs(records, c, dict(CONFIG, structure=dict(triples_per_run=5, probe_scores=3)))

    def test_structure_stays_out_of_constants(self):
        self.assertFalse(set(ev.DEFAULT_STRUCTURE) & set(ev.CONSTANTS))

    def test_default_draws_are_unchanged_by_the_new_parameters(self):
        for args in [(12, 5, 0.5, 0.8), (87, 3, 0.05, 1.0)]:
            a = ev.simulate_dataset(np.random.default_rng(7), *args)
            b = ev.simulate_dataset(np.random.default_rng(7), *args, p_b=args[2], fail_factor=1.0)
            for k in a:
                self.assertTrue(np.array_equal(a[k], b[k]), k)

    def test_default_draws_match_the_values_of_the_earlier_code(self):
        # Golden values produced by the code as it stood before the section 7 extensions (evalstats.py md5 b45699e9).
        ds = ev.simulate_dataset(np.random.default_rng(7), 12, 5, 0.5, 0.8)
        self.assertEqual(ds["Sa"].astype(int).tolist(), [4, 2, 2, 1, 2, 3, 3, 2, 0, 0, 2, 1])
        self.assertEqual(ds["Sb"].astype(int).tolist(), [3, 0, 3, 4, 1, 2, 2, 2, 2, 2, 0, 2])
        ca = [2.798506370329674, 2.49157310042392, 7.062224541243063, 5.335342839920545, 2.032724308040625, 3.2760313504563756,
              5.242793513990276, 2.539601121139302, 5.273280254398836, 2.829523011035025, 4.503204350762872, 6.4256864422179]
        cb = [3.4735099110854684, 2.292384371690307, 10.847214539339396, 7.623334235988343, 2.0333879140134696, 4.592071756061017,
              4.491288845736793, 3.6468198274522603, 5.471609832554371, 3.372647181809925, 5.080439995831441, 7.997115733508586]
        for got, want in ((ds["Ca"], ca), (ds["Cb"], cb)):
            for g, w in zip(got.tolist(), want):
                self.assertTrue(math.isclose(g, w, rel_tol=1e-12), (g, w))
        for index, cov, undef in ((2, 0.95, 0.0), (3, 0.95, 0.0), (13, 0.7, 0.2)):     # cell 13 was (0.4, 0.5) when one empty arm voided a replicate
            row = ev.coverage_cell(index, R=20, B=199, chunk_seed=20261122)
            self.assertEqual((row["coverage"], row["undefined_fraction"]), (cov, undef), index)

    def test_fail_factor_scales_only_failed_runs(self):
        a = ev.simulate_dataset(np.random.default_rng(3), 40, 5, 0.5, 1.0)
        b = ev.simulate_dataset(np.random.default_rng(3), 40, 5, 0.5, 1.0, fail_factor=2.0)
        self.assertTrue(np.array_equal(a["Sa"], b["Sa"]))
        full = a["Sa"] == 5
        self.assertTrue(np.array_equal(a["Ca"][full], b["Ca"][full]))
        self.assertTrue(np.all(b["Ca"][~full] > a["Ca"][~full]))
        self.assertTrue(np.all(b["Ca"] <= 2.0*a["Ca"]+1e-12))

    def test_fail_weights_hand_example(self):
        w = ev.fail_weights([2, 0, 3], 3, 2.0)
        self.assertEqual(w.tolist(), [[1, 1, 2], [2, 2, 2], [1, 1, 1]])

    def test_unequal_pass_rates_follow_p_b(self):
        rng = np.random.default_rng(11)
        pa, pb = ev.task_pass_rates(rng, 20000, 0.6, p_b=0.5)
        self.assertAlmostEqual(pa.mean(), 0.6, delta=0.01)
        self.assertAlmostEqual(pb.mean(), 0.5, delta=0.01)

    def test_true_theta_closed_forms(self):
        self.assertAlmostEqual(ev.true_theta(0.6, 0.5, 1.0, 0.8), math.log(0.8*0.5/0.6), delta=1e-15)
        self.assertAlmostEqual(ev.true_theta(0.5, 0.5, 2.0, 0.8), math.log(0.8), delta=1e-15)
        # f = 2, pa = 0.6, pb = 0.5: CPS ratio = 0.8 * (1.4/0.6) / (1.5/0.5)
        self.assertAlmostEqual(ev.true_theta(0.6, 0.5, 2.0, 0.8), math.log(0.8*(1.4/0.6)/(1.5/0.5)), delta=1e-15)

    def test_population_cost_per_success_matches_true_theta(self):
        rng = np.random.default_rng(5)
        ds = ev.simulate_dataset(rng, 40000, 5, 0.6, 0.8, p_b=0.5, fail_factor=2.0)
        est = math.log((ds["Ca"].sum()/ds["Sa"].sum())/(ds["Cb"].sum()/ds["Sb"].sum()))
        self.assertAlmostEqual(est, ev.true_theta(0.6, 0.5, 2.0, 0.8), delta=0.02)

    def test_grid_u_has_48_cells_in_method_order(self):
        g = ev.grid_u()
        self.assertEqual(len(g), 48)
        self.assertEqual(g[0], (12, 3, 0.6, 0.5, 1.0, 1.0))
        self.assertEqual(g[1], (12, 3, 0.6, 0.5, 1.0, 0.8))
        self.assertEqual(g[2], (12, 3, 0.6, 0.5, 2.0, 1.0))
        self.assertEqual(g[4], (12, 3, 0.5, 0.6, 1.0, 1.0))
        self.assertEqual(g[24][0], 87)
        self.assertEqual(g[47], (87, 10, 0.5, 0.6, 2.0, 0.8))

    def test_grid_u_cell_uses_its_truth_and_columns(self):
        calls = []

        def fake(Ca, Cb, Sa, Sb, B, rng):
            calls.append(1)
            return dict(interval_defined=True, interval=[-10.0, 10.0])
        row = ev.coverage_cell_u(5, R=3, B=9, chunk_seed=1, ratio_fn=fake)
        self.assertEqual(len(calls), 3)
        self.assertEqual(row["coverage"], 1.0)
        self.assertAlmostEqual(row["truth"], ev.true_theta(0.5, 0.6, 1.0, 0.8), delta=1e-12)
        text = ev.rows_to_csv([row], ev.COVERAGE_U_COLUMNS)
        self.assertEqual(text.splitlines()[0].split(","), ev.COVERAGE_U_COLUMNS)
        self.assertEqual(ev.merge_csv_texts([text], ev.COVERAGE_U_COLUMNS), text)
        with self.assertRaises(ValueError):
            ev.merge_csv_texts([text])

    def test_grid_u_coverage_compares_with_the_grid_u_truth(self):
        T, n, pa, pb, f, r = ev.grid_u()[7]
        truth, wrong = ev.true_theta(pa, pb, f, r), math.log(r)
        self.assertGreater(abs(truth-wrong), 0.05)
        lo, hi = min(truth, wrong), max(truth, wrong)
        gap = (hi-lo)/4
        answers = iter([dict(interval_defined=True, interval=[truth-gap, truth+gap]),     # truth only
                        dict(interval_defined=True, interval=[truth-gap, truth+gap]),     # truth only
                        dict(interval_defined=True, interval=[wrong-gap, wrong+gap]),     # ln r only
                        dict(interval_defined=False)])
        row = ev.coverage_cell_u(7, R=4, B=9, chunk_seed=1, ratio_fn=lambda *a, **k: next(answers))
        self.assertEqual((row["coverage"], row["undefined_fraction"]), (0.5, 0.25))

    def test_grid_u_cell_simulates_its_own_process(self):
        seen = []

        def capture(Ca, Cb, Sa, Sb, B, rng):
            seen.append((np.array(Ca), np.array(Cb), np.array(Sa), np.array(Sb)))
            return dict(interval_defined=False)
        ev.coverage_cell_u(7, R=1, B=9, chunk_seed=1, ratio_fn=capture)
        T, n, pa, pb, f, r = ev.grid_u()[7]
        self.assertEqual((pa, pb, f, r), (0.5, 0.6, 2.0, 0.8))
        want = ev.simulate_dataset(ev.cell_rng(1, 7), T, n, pa, r, p_b=pb, fail_factor=f)
        for got, key in zip(seen[0], ("Ca", "Cb", "Sa", "Sb")):
            self.assertTrue(np.array_equal(got, want[key]), key)
        plain = ev.simulate_dataset(ev.cell_rng(1, 7), T, n, pa, r)
        swapped = ev.simulate_dataset(ev.cell_rng(1, 7), T, n, pb, r, p_b=pa, fail_factor=f)
        self.assertFalse(np.array_equal(seen[0][0], plain["Ca"]))
        self.assertFalse(np.array_equal(seen[0][2], swapped["Sa"]) and np.array_equal(seen[0][0], swapped["Ca"]))
        self.assertTrue(np.array_equal(ev.cell_dataset("U", 7, ev.cell_rng(1, 7))["Ca"], want["Ca"]))

    def test_commands_dispatch_on_the_grid(self):
        from unittest import mock
        written, seen = {}, []

        def fake_write(self_path, text, **kw):
            written[str(self_path)] = text

        def fake_ratio(Ca, Cb, Sa, Sb, B, rng):
            return dict(interval_defined=False)
        p = ev.build_parser()
        with mock.patch.object(ev.Path, "write_text", fake_write), mock.patch.object(ev, "ratio_cps", fake_ratio), \
                mock.patch("builtins.print"):
            a = p.parse_args(["coverage", "--grid", "U", "--cells", "5", "--R", "1", "--B", "9", "--seed", "1", "--out", "u.csv"])
            a.func(a)
            self.assertEqual(written["u.csv"].splitlines()[0].split(","), ev.COVERAGE_U_COLUMNS)
            self.assertEqual(written["u.csv"].splitlines()[1].split(",")[:6], ["12", "3", "0.5", "0.6", "1.0", "0.8"])
            chunk = written["u.csv"]
            with mock.patch.object(ev.Path, "read_text", lambda self_path, **kw: chunk):
                a = p.parse_args(["merge", "--grid", "U", "c1.csv", "--out", "m.csv"])
                a.func(a)
            self.assertEqual(written["m.csv"], chunk)
            real = ev.cell_dataset

            def spy(grid_name, index, rng):
                seen.append((grid_name, index))
                return real(grid_name, index, rng)
            with mock.patch.object(ev, "cell_dataset", spy):
                for grid_name in ("U", "main"):
                    a = p.parse_args(["timing", "--grid", grid_name, "--cells", "3", "--R", "1", "--B", "9", "--seed", "1"])
                    a.func(a)
                ev.coverage_cell_u(4, R=1, B=9, chunk_seed=1, ratio_fn=fake_ratio)
        self.assertEqual(seen, [("U", 3), ("main", 3), ("U", 4)])

    def test_grid_option_parses_on_coverage_merge_and_timing(self):
        p = ev.build_parser()
        self.assertEqual(p.parse_args(["coverage", "--cells", "0", "--seed", "1", "--out", "x.csv", "--grid", "U"]).grid, "U")
        self.assertEqual(p.parse_args(["merge", "a.csv", "--out", "x.csv", "--grid", "U"]).grid, "U")
        self.assertEqual(p.parse_args(["timing", "--cells", "0", "--R", "1", "--seed", "1", "--grid", "U"]).grid, "U")
        self.assertEqual(p.parse_args(["timing", "--cells", "0", "--R", "1", "--seed", "1"]).grid, "main")

    def test_grid_u_cell_indices_are_range_checked(self):
        self.assertEqual(ev.parse_cells("40-47", 48), list(range(40, 48)))
        with self.assertRaises(ValueError):
            ev.parse_cells("47-48", 48)
        with self.assertRaises(ValueError):
            ev.parse_cells("36")

class RoundThreeFixes(unittest.TestCase):
    def test_decision_rule_isolates_each_condition(self):
        n = np.full(6, 10.0)
        # (1) pass-rate guard alone fails: ratio 0.32, upper bound below 1, pass rate lower by 0.2 on every task.
        rng = np.random.default_rng(1)
        ds = dict(Ca=np.full(40, 2.5)+rng.normal(0, .05, 40), Cb=np.full(40, 10.0)+rng.normal(0, .05, 40),
                  Sa=np.full(40, 7.0), Sb=np.full(40, 9.0), na=np.full(40, 10.0), nb=np.full(40, 10.0))
        res = ev.ratio_cps(ds["Ca"], ds["Cb"], ds["Sa"], ds["Sb"], B=199, rng=np.random.default_rng(2))
        self.assertTrue(res["ratio_interval"][1] < 1.0 and res["ratio"] <= 0.90)
        self.assertFalse(ev.decision(ds, 199, np.random.default_rng(2)))
        self.assertTrue(ev.decision(dict(ds, Sa=7.0+np.arange(40) % 2), 199, np.random.default_rng(2), margin=0.25))  # differences -0.2 and -0.1: real spread
        # (2) upper bound alone fails: point ratio 0.833, interval upper bound above 1, equal pass rates.
        wide = dict(Ca=np.array([2.0, 2.0, 2.0, 2.0, 2.0, 40.0]), Cb=np.full(6, 10.0),
                    Sa=np.full(6, 9.0), Sb=np.full(6, 9.0), na=n, nb=n)
        res = ev.ratio_cps(wide["Ca"], wide["Cb"], wide["Sa"], wide["Sb"], B=999, rng=np.random.default_rng(2))
        self.assertTrue(res["interval_defined"])
        self.assertLessEqual(res["ratio"], 0.90)
        self.assertGreaterEqual(res["ratio_interval"][1], 1.0)
        self.assertFalse(ev.decision(wide, 999, np.random.default_rng(2)))

    def test_itt_and_forced_pass_rate_differences_are_hand_computed(self):
        runs = []
        for t, k_assigned in (("t1", 4), ("t2", 3)):
            for i in range(5):
                runs.append(dict(task=t, arm="assigned", success=i < k_assigned, cost=1.0, exposed=True))
                runs.append(dict(task=t, arm="forced", success=True, cost=0.5, exposed=True))
                runs.append(dict(task=t, arm="base", success=i < 3, cost=1.5))
        out = ev.intention_to_treat(runs, "assigned", "base", forced="forced", B=99, seed=1, margin=0.5)
        itt, forced = out["itt"]["pass_rate"], out["forced"]["pass_rate"]
        self.assertAlmostEqual(itt["mean"], 0.1, delta=1e-12)          # (4/5-3/5 + 3/5-3/5)/2
        half = 12.706204736174694*math.sqrt(0.02)/math.sqrt(2)         # t(0.975, 1) * sd / sqrt(T)
        self.assertAlmostEqual(itt["interval"][0], 0.1-half, delta=1e-9)
        self.assertAlmostEqual(itt["interval"][1], 0.1+half, delta=1e-9)
        self.assertEqual((itt["margin"], forced["margin"]), (0.5, 0.5))
        self.assertFalse(itt["non_inferior"])
        # forced: 5/5-3/5 on both tasks, zero spread, so the interval is undefined
        self.assertAlmostEqual(forced["mean"], 0.4, delta=1e-12)
        self.assertFalse(forced["defined"])
        self.assertNotIn("interval", forced)
        self.assertFalse(forced["non_inferior"])

    def test_ratio_and_power_commands_pass_their_arguments_through(self):
        from unittest import mock
        printed = []
        text = ev.json.dumps(exposure_runs())
        p = ev.build_parser()
        with mock.patch.object(ev.Path, "read_text", lambda self_path, **kw: text), \
                mock.patch("builtins.print", lambda *a, **k: printed.append(a[0])):
            a = p.parse_args(["ratio", "runs.json", "--a", "assigned", "--b", "base", "--forced", "forced",
                              "--B", "99", "--seed", "1", "--margin", "0.5"])
            a.func(a)
        out = ev.json.loads(printed[0])
        self.assertAlmostEqual(out["itt"]["ratio"]["theta"], math.log((20/8)/(30/6)), delta=1e-12)
        self.assertAlmostEqual(out["forced"]["ratio"]["theta"], math.log((10/8)/(30/6)), delta=1e-12)
        self.assertEqual(out["itt"]["pass_rate"]["margin"], 0.5)
        self.assertEqual((out["trigger"]["k"], out["trigger"]["n"]), (6, 10))
        seen = []
        with mock.patch.object(ev, "power", lambda *a, **k: seen.append((a, k)) or dict(power=1.0)), \
                mock.patch("builtins.print"):
            a = p.parse_args(["power", "--T", "12", "--n", "3", "--p", "0.5", "--r", "0.7", "--S", "4", "--B", "9",
                              "--bar", "0.8", "--margin", "0.2", "--seed", "6"])
            a.func(a)
        self.assertEqual(seen, [((12, 3, 0.5, 0.7), dict(S=4, B=9, bar=0.8, margin=0.2, seed=6))])
        self.assertEqual(ev._clean(dict(x=float("nan"), y=np.float64("inf"), z=np.int64(3))), dict(x=None, y=None, z=3))

    def test_power_forwards_bar_and_margin_and_scans_use_target_and_streams(self):
        from unittest import mock
        seen = []
        with mock.patch.object(ev, "decision", lambda ds, B, rng, bar, margin: seen.append((B, bar, margin)) or True):
            res = ev.power(12, 3, 0.5, 0.8, S=2, B=9, bar=0.7, margin=0.2, seed=1)
        self.assertEqual(seen, [(9, 0.7, 0.2)]*2)
        self.assertEqual(res["power"], 1.0)
        streams = []

        def near(T, n, p, r, **kw):
            streams.append(kw["stream"])
            return dict(power=0.80 if r <= 0.70 else 0.79)
        self.assertEqual(ev.mde(12, 5, .5, power_fn=near)["mde_ratio"], 0.70)
        self.assertEqual(streams, [0, 1, 2, 3, 4, 5])
        self.assertIsNone(ev.mde(12, 5, .5, target=0.81, power_fn=near)["mde_ratio"])

        def near_n(T, n, p, r, **kw):
            return dict(power=0.80 if n >= 8 else 0.79)
        self.assertEqual(ev.runs_for_power(12, .5, .8, power_fn=near_n)["trials_per_task"], 8)
        self.assertIsNone(ev.runs_for_power(12, .5, .8, target=0.81, power_fn=near_n)["trials_per_task"])

    def test_loop_reference_with_some_undefined_replicates_and_both_ratio_bounds(self):
        Ca, Cb = [2.0, 4.0, 1.5, 3.0, 2.5, 3.5], [3.0, 3.0, 2.0, 3.5, 3.0, 2.5]
        Sa, Sb = [0, 2, 0, 2, 0, 1], [1, 1, 2, 1, 1, 2]
        res = ev.ratio_cps(Ca, Cb, Sa, Sb, B=1999, seed=5)
        # Loop reference: replicates with no arm-a success are +inf and stay in the ordering, B in the
        # denominator; the quantile interpolates linearly and returns the infinity when both neighbours are infinite.
        theta = math.log((sum(Ca)/sum(Sa))/(sum(Cb)/sum(Sb)))
        boot = []
        for row in np.random.default_rng(5).multinomial(6, np.full(6, 1/6), size=1999):
            ca, cb = sum(r*c for r, c in zip(row, Ca)), sum(r*c for r, c in zip(row, Cb))
            sa, sb = sum(r*s for r, s in zip(row, Sa)), sum(r*s for r, s in zip(row, Sb))
            boot.append(math.inf if sa == 0 else math.log((ca/sa)/(cb/sb)))
        infinite = sum(math.isinf(v) for v in boot)
        self.assertTrue(0 < infinite <= 99)
        z0 = stats.norm.ppf((sum(v < theta for v in boot)+0.5*sum(v == theta for v in boot))/1999)
        jack = [math.log((sum(Ca)-Ca[i])/(sum(Sa)-Sa[i])/((sum(Cb)-Cb[i])/(sum(Sb)-Sb[i]))) for i in range(6)]
        m = sum(jack)/6
        a = sum((m-j)**3 for j in jack)/(6*sum((m-j)**2 for j in jack)**1.5)
        ordered = sorted(boot)

        def quantile(q):
            h = (len(ordered)-1)*q
            i = int(math.floor(h))
            lo, hi = ordered[i], ordered[min(i+1, len(ordered)-1)]
            return lo if lo == hi else lo+(h-i)*(hi-lo)
        interval = [quantile(stats.norm.cdf(z0+(z0+zj)/(1-a*(z0+zj)))) for zj in stats.norm.ppf([0.025, 0.975])]
        self.assertTrue(res["interval_defined"])
        self.assertEqual(res["B_defined"], 1999)
        self.assertTrue(math.isclose(res["z0"], z0, rel_tol=1e-10, abs_tol=1e-12))
        self.assertTrue(math.isclose(res["a"], a, rel_tol=1e-10, abs_tol=1e-12))
        for got, want in zip(res["interval"], interval):
            self.assertTrue(math.isclose(got, want, rel_tol=1e-12), (got, want))
        self.assertEqual(res["ratio_interval"], [math.exp(v) for v in res["interval"]])
        self.assertIn("roughly 90 per cent", res["coverage_note"])
        big = ev.ratio_cps(np.linspace(1, 2, 87), np.linspace(2, 3, 87), np.ones(87), np.ones(87), B=99, seed=1)
        self.assertTrue(big["interval_defined"])
        self.assertNotIn("coverage_note", big)

    def test_archived_interval_arithmetic_is_pinned(self):
        x = [-.30, -.25, -.20, -.35, -.28, -.31]
        mean = sum(x)/6
        sd = math.sqrt(sum((v-mean)**2 for v in x)/5)
        half = 2.5705818356363146*sd/math.sqrt(6)                      # t(0.975, 5)
        got = ev.paired(x)
        self.assertAlmostEqual(got["sd"], sd, delta=1e-12)
        self.assertAlmostEqual(got["interval"][0], mean-half, delta=1e-9)
        self.assertAlmostEqual(got["interval"][1], mean+half, delta=1e-9)
        rng = np.random.default_rng(17)
        means = np.asarray(x)[rng.integers(0, 6, size=(10000, 6))].mean(axis=1)
        self.assertEqual(ev.bootstrap(x, 17)["interval"], np.quantile(means, [0.025, 0.975]).tolist())
        self.assertGreater(ev.bootstrap(x, 17)["interval"][0], float(np.quantile(means, 0.01)))
        self.assertLess(ev.bootstrap(x, 17)["interval"][0], float(np.quantile(means, 0.04)))
        # candidate about 5 per cent below the comparator: significant unscaled, not against 0.9 times the comparator
        self.assertFalse(ev.welch_rule4([95, 96, 94, 95, 97], [100, 101, 99, 102, 98], 5)["pass_test"])
        self.assertAlmostEqual(ev.clopper_pearson(6, 10)[1], 0.8784477, delta=1e-6)   # tabulated exact bound

    def test_undefined_jackknife_value_voids_the_interval_when_every_replicate_is_defined(self):
        self.assertIsNone(ev.jackknife_values([1.0]*3, [1.0]*3, [5, 0, 0], [1, 1, 1]))

        class EveryTaskOnce:
            def multinomial(self, T, pvals, size):
                return np.ones((size, T), dtype=int)
        res = ev.ratio_cps([1.0]*3, [1.0]*3, [5, 0, 0], [1, 1, 1], B=50, rng=EveryTaskOnce())
        self.assertEqual(res["B_defined"], 50)
        self.assertFalse(res["interval_defined"])
        self.assertIn("leave-one-task-out", res["reason"])



class StageCChecks(unittest.TestCase):
    def test_trigger_cluster_interval_resamples_tasks(self):
        # exposure_runs(): t1 exposed 5 of 5, t2 1 of 5. Two-task resamples give rates 1.0, 0.6 or 0.2 with
        # probabilities 1/4, 1/2, 1/4, so the 2.5 and 97.5 per cent quantiles are 0.2 and 1.0.
        out = ev.trigger_rate(exposure_runs(), "assigned", B=4000, seed=3)
        self.assertEqual(out["cluster_interval"], [0.2, 1.0])
        self.assertEqual((out["cluster_tasks"], out["cluster_B"]), (2, 4000))
        lo, hi = out["interval"]
        self.assertLess(out["cluster_interval"][0], lo)
        self.assertGreater(out["cluster_interval"][1], hi)
        even = [dict(task=f"t{i}", arm="a", success=True, cost=1.0, exposed=j < 2) for i in range(4) for j in range(5)]
        self.assertEqual(ev.trigger_rate(even, "a", B=200, seed=1)["cluster_interval"], [0.4, 0.4])

    def test_power_scans_carry_mc_se_and_use_the_coverage_b(self):
        import inspect
        for fn in (ev.power, ev.mde, ev.runs_for_power):
            self.assertEqual(inspect.signature(fn).parameters["B"].default, 1999, fn.__name__)
        self.assertEqual(ev.build_parser().parse_args(["power", "--T", "12", "--p", "0.5"]).B, 1999)

        def fake(T, n, p, r, **kw):
            pw = 0.85 if r <= 0.80 else 0.5
            return dict(power=pw, mc_se=math.sqrt(pw*(1-pw)/kw["S"]))
        res = ev.mde(12, 5, .5, S=1000, power_fn=fake)
        self.assertEqual(res["mde_ratio"], 0.80)
        self.assertEqual([row["mc_se"] for row in res["table"]], [math.sqrt(0.25/1000)]*3+[math.sqrt(0.85*0.15/1000)])
        runs = ev.runs_for_power(12, .5, .8, S=1000, power_fn=lambda T, n, p, r, **kw: dict(power=0.9, mc_se=0.0095))
        self.assertEqual(runs["table"], [dict(n=3, power=0.9, mc_se=0.0095)])


class StageDChecks(unittest.TestCase):
    def test_quantile_across_an_infinity(self):
        inf = math.inf
        got = ev.quantiles_with_infinities([1.0, 2.0, inf, inf], [1.4/3, 1.6/3])
        self.assertEqual(got.tolist(), [inf, inf])          # between 2 and +inf at t 0.4 and t 0.6: +inf both times
        self.assertEqual(ev.quantiles_with_infinities([1.0, inf, inf], [0.75]).tolist(), [inf])          # upper neighbour +inf
        self.assertEqual(ev.quantiles_with_infinities([-inf, 1.0, 2.0, 3.0], [0.4/3]).tolist(), [-inf])  # lower neighbour -inf
        self.assertEqual(ev.quantiles_with_infinities([-inf, -inf, 1.0], [0.25]).tolist(), [-inf])
        self.assertEqual(ev.quantiles_with_infinities([1.0, 2.0, 3.0, 4.0], [0.5]).tolist(), [2.5])       # finite: numpy value

    def test_constant_differences_with_float_noise_are_zero_spread(self):
        # 7/10 against 9/10 on 40 tasks: every difference is -0.2 up to rounding, and numpy's sd is about 3e-17
        res = ev.passrate_diff([7]*40, [10]*40, [9]*40, [10]*40, margin=0.25)
        self.assertFalse(res["defined"])
        self.assertFalse(res["non_inferior"])
        self.assertIn("zero spread", res["reason"])

if __name__ == "__main__":
    unittest.main()
