"""Tests of the scripts that read the published results, on small made-up files and on the published
files themselves."""
import sys
sys.dont_write_bytecode = True
import contextlib
import hashlib
import io
import json
import posixpath
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import second_dataset          # first: it sets one BLAS thread before numpy loads
from scripts import build_chart, build_figures, build_readme, plan, replay_check, replay_f, second_fetch, swapped_folders


class ReplayCheck(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        (self.dir/"data").write_bytes(b"rows")
        (self.dir/"prereg").write_bytes(b"rules")
        self.head = dict(commit="a1", input_md5=hashlib.md5(b"rows").hexdigest(),
                         prereg_md5=hashlib.md5(b"rules").hexdigest(), evals=10)

    def pair(self, name, head, value="0.123456", summary=None):
        prefix = self.dir/name
        doc = dict(header=head, summary=summary or dict(rate=value))
        Path(f"{prefix}.json").write_text(json.dumps(doc, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
        lines = [f"# {k}: {head[k]}" for k in sorted(head)] + ["rate", value]
        Path(f"{prefix}.csv").write_text("\n".join(lines)+"\n", encoding="utf-8", newline="\n")
        return prefix

    def check(self, a, b):
        return replay_check.check(a, b, self.dir/"data", self.dir/"prereg")

    def test_identical_and_changed_commit_pass(self):
        a = self.pair("a", self.head)
        self.assertEqual(self.check(a, a), [])
        self.assertEqual(self.check(a, self.pair("b", dict(self.head, commit="b2"))), [])

    def test_wrong_md5_fails_even_when_both_files_agree(self):
        for key in ("input_md5", "prereg_md5"):
            a = self.pair("a", {**self.head, key: "0"*32})
            self.assertTrue(any(key in line for line in self.check(a, a)), key)

    def test_one_digit_fails_in_both_files(self):
        bad = self.check(self.pair("a", self.head), self.pair("b", self.head, "0.123457"))
        self.assertTrue(any(line.startswith("json /summary/rate") for line in bad), bad)
        self.assertTrue(any(line.startswith("csv line") for line in bad), bad)

    def test_missing_key_fails(self):
        bad = self.check(self.pair("a", self.head), self.pair("b", self.head, summary=dict(other="1")))
        self.assertTrue(any("in one file only" in line for line in bad), bad)
        short = {k: v for k, v in self.head.items() if k != "commit"}
        self.assertTrue(self.check(self.pair("a", self.head), self.pair("c", short)))


def results(passed=True, tau2="0.100000", lift_setups=2):
    """A made-up results file: two setups with 3x3, 9x1 and 3x1. The second lacks the lift when lift_setups is 1."""
    cells, counts = ("3x3", "9x1", "3x1"), dict(helps=10, harms=10, nothing=80)
    setups, main = [], {}
    for i in range(2):
        core = {}
        for cell in cells:
            core[f"B|central|0.00|{cell}"] = dict(rules=dict(skillcheck=dict(counts, helps=10*(i+1))))
            if i < lift_setups:
                core[f"D|central|0.20|{cell}"] = dict(rules=dict(skillcheck=dict(helps=30, harms=0, nothing=70)))
        setups.append(dict(name=f"s{i}", core=core, planning=dict(sigma2="0.100000", tau2=tau2 if i else "0.100000")))
    for name in [f"{s}|{c}" for s in ("B|central|0.00", "D|central|0.20") for c in cells]:
        main[name] = dict(rules=dict(skillcheck={}, dotnet="cannot speak", evalstats="see part F"))
    headline = dict(central=dict(recommend="9x1"), spread_dependent=True)
    return dict(header=dict(evals=100), setups=setups,
                summary=dict(main=main, headline=dict(main=headline), planning_check=dict(passed=passed)))


class Plan(unittest.TestCase):
    def test_two_layouts_recommendation_and_the_layout_without_data(self):
        out = plan.plan(results(), 18, 0.20)
        self.assertEqual([r["layout"] for r in out["layouts"]], ["3x3", "9x1"])
        self.assertEqual(out["no_data"], ["1x9"])
        self.assertAlmostEqual(out["layouts"][0]["false_verdicts"], 0.25)
        text = plan.render(out)
        self.assertIn("Recommendation: 9x1 (spread-dependent: yes).", text)
        self.assertEqual(text.splitlines()[-1], plan.LAST_LINE)

    def test_averages_cover_the_same_setups(self):
        row = plan.plan(results(lift_setups=1), 18, 0.20)["layouts"][0]
        self.assertEqual(row["setups"], 1)
        self.assertAlmostEqual(row["false_verdicts"], 0.20)

    def test_no_recommendation_for_any_other_query(self):
        text = plan.render(plan.plan(results(), 6, 0.20))
        self.assertIn(plan.NO_RECOMMENDATION, text)
        self.assertNotIn("Recommendation:", text)

    def test_cannot_speak_is_words_and_evalstats_prints_its_status(self):
        for rule, words in (("dotnet", "cannot speak"), ("evalstats", "see part F")):
            out = plan.plan(results(), 18, 0.20, rule)
            text = plan.render(out)
            self.assertIn(words, text)
            self.assertNotIn("0.0%", text)
            self.assertIsNone(out["recommendation"])

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "0.10 and 0.20"):
            plan.plan(results(), 18, 0.15)
        with self.assertRaisesRegex(ValueError, "even number"):
            plan.plan(results(), 17, 0.20)
        with self.assertRaisesRegex(ValueError, "both"):
            plan.plan(results(), 18, 0.20, task_cost=1.0)

    def test_best_repeats(self):
        costs = dict(task_cost=4.0, run_cost=1.0)
        out = plan.plan(results(), 18, 0.20, **costs)
        self.assertEqual((out["best_repeats"]["median"], out["best_repeats"]["no_limit"]), (2, []))
        self.assertIn("per task and per pair of runs", plan.render(out))
        self.assertEqual(plan.plan(results(tau2="0.000000"), 18, 0.20, **costs)["best_repeats"]["no_limit"], ["s1"])
        text = plan.render(plan.plan(results(passed=False), 18, 0.20, **costs))
        self.assertIn("No best-repeats figure", text)
        self.assertNotIn("median", text)


class FirstScreen(unittest.TestCase):
    def files(self, recommend="9x1", rule=2, **other):
        def block(name):
            return {s: dict(recommend=other.get(f"{name}_{s}", recommend), rule=rule) for s in ("low", "central", "high")}

        names = ("main", "exact_three_trials", "one_setup_per_model")
        return {"replay-core": dict(summary=dict(headline={n: block(n) for n in names}))}

    def fill(self, **change):
        return build_readme.fill("{{ @require_narrow }}{{ @require_robust }}ok", True, self.files(**change))

    def test_the_expected_outcome_builds(self):
        self.assertEqual(self.fill(), "ok")

    def test_any_other_outcome_fails(self):
        for change in (dict(recommend="3x3"), dict(rule=1)):
            with self.assertRaisesRegex(ValueError, "fits only"):
                self.fill(**change)
        for key in ("main_low", "main_high", "exact_three_trials_central", "one_setup_per_model_central"):
            with self.assertRaisesRegex(ValueError, "every check", msg=key):
                self.fill(**{key: "3x3"})

    def test_without_the_earlier_text_only_a_public_build_runs(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(build_readme, "ROOT", Path(folder)):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(build_readme.main(["--check"]), 1)
        self.assertEqual(len(out.getvalue().splitlines()), 1)
        self.assertIn("--public", out.getvalue())


PUBLIC = {}


def public():
    """The public build, made once."""
    if not PUBLIC:
        pages, images = build_readme.build(True)
        PUBLIC.update(pages=pages, images=images, by_name={Path(p).stem.lower(): t for p, t in pages.items()})
    return PUBLIC


def expected(name):
    return json.loads((build_readme.ROOT/"expected"/f"{name}.json").read_text(encoding="utf-8"))


def outside_comments(page):
    return re.sub(r"<!--.*?-->", "", page, flags=re.S)


class Pictures(unittest.TestCase):
    def test_the_committed_pictures_are_a_fresh_build_and_nothing_else_is_there(self):
        folder, built = build_readme.ROOT/"docs"/"img", public()["images"]
        self.assertEqual(sorted(p.name for p in folder.iterdir()), sorted(built))
        self.assertEqual(len(built), 110)
        for name, content in built.items():
            self.assertEqual((folder/name).read_bytes(), content.encode("utf-8"), name)
            for banned in ("<text", "<script", "<image", 'href="http', "url("):
                self.assertNotIn(banned, content, name)
            self.assertIn('role="img">\n<title>', content, name)
            ElementTree.fromstring(content)

    def test_every_number_in_a_picture_traces_to_a_results_file_a_page_or_a_scale(self):
        number = re.compile(r"\d[\d,]*(?:\.\d+)?")
        traced = set()

        def add(value):
            traced.update((f"{value:.1f}", f"{value:.2f}", f"{value:.3f}", f"{value:.0f}", f"{int(value):,}",
                           f"{100*value:.1f}", f"{100*value:.0f}"))

        def walk(x):
            if isinstance(x, dict):
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
            elif isinstance(x, (int, float)):
                add(abs(x))
            elif isinstance(x, str):
                for found in number.findall(x):
                    add(float(found.replace(",", "")))
                    traced.add(found)

        for path in sorted((build_readme.ROOT/"expected").glob("*.json")):
            walk(expected(path.stem))
        for setup in expected("replay-core")["setups"]:                  # rates from the per-setup counts
            for cell in ("3x3", "9x1"):
                zero = setup["core"][f"B|central|0.00|{cell}"]["rules"]["skillcheck"]
                add((zero["helps"] + zero["harms"])/10000)
                add(setup["core"][f"D|central|0.20|{cell}"]["rules"]["skillcheck"]["helps"]/10000)
                add(setup["c"]["cells"][cell]["rules"]["skillcheck"]["helps"]/10000)
        second = expected("second-dataset")                               # shares of "helps" per pair of agents
        for pair in second["pairs"].values():
            for cell in ("9x1", "5x3", "10x3", "20x3"):
                add(pair["R"][cell]["rules"]["skillcheck"]["helps"]/second["header"]["evals"])
        for text in public()["pages"].values():
            traced.update(number.findall(re.sub(r"<img [^>]*>", "", text)))
        # axis ticks, sizes of evals, section numbers and the mean of the worked acceleration
        scales = {str(i) for i in range(31)} | {"35", "36", "40", "50", "60", "75", "100", "120", "0.0", "0.5", "1.0",
                                                "1.5", "2.0", "2.5", "0.00", "0.85", "0.90", "0.95", "1.00", "0.05",
                                                "-0.3", "0.1", "0.2", "0.3"}
        data = build_figures.Data(public()["by_name"])
        sources = {f"table-{Path(p).stem.lower()}-{n}": src for p in build_readme.HAND
                   for n, src in build_readme.COMMENTED.findall(public()["pages"][p])}
        sources.update(build_readme.templated("docs/RESULTS.md", True, {})[1])
        names = [n for t in public()["pages"].values() for n in re.findall(r"^<!-- figure (\S+) -->$", t, re.M)]
        self.assertEqual(len(names), 55)
        for name in names:
            for narrow in (False, True):
                svg, alt, pen = build_figures.draw(name, data, narrow, sources.get(name))
                for line in [alt, *pen.words]:
                    for found in number.findall(line):
                        self.assertTrue(found in traced or found.rstrip(",") in traced or found in scales,
                                        f"{name}: {found} in {line[:80]!r}")


class FigureGuards(unittest.TestCase):
    def data(self):
        return build_figures.Data(dict(public()["by_name"]))

    def fails(self, name, message, change):
        data = self.data()
        change(data)
        with self.assertRaisesRegex(ValueError, message, msg=name):
            build_figures.draw(name, data, False)

    def test_the_unchanged_results_draw(self):
        data = self.data()
        for name in build_figures.FIGURES:
            build_figures.draw(name, data, False)

    def test_an_untrue_title_or_a_value_off_its_scale_fails(self):
        def main(d, key):
            return d.core["summary"]["main"][key]["rules"]["skillcheck"]

        def put(target, **values):
            target.update(values)

        self.fails("hero", "outside the fan", lambda d: d.cells[0].update(c=25.1))
        self.fails("two", "untrue", lambda d: d.cells[0].update(v=50.0))
        self.fails("decide", "9x1 under rule 2",
                   lambda d: d.core["summary"]["headline"]["main"]["central"].update(recommend="3x3"))
        self.fails("budget", "more real gains", lambda d: put(main(d, "D|central|0.20|20x3"), helps="0.100000"))
        self.fails("setups", "17|seventeen", lambda d: d.core["setups"].pop())
        self.fails("setups", "0 to 40",
                   lambda d: put(d.core["setups"][0]["core"]["D|central|0.20|3x3"]["rules"]["skillcheck"], helps=4100))
        self.fails("worked", "equal pass rates", lambda d: d.example["itt"]["pass_rate"].update(mean=0.001))
        self.fails("worked", "not yet established",
                   lambda d: d.example["itt"]["ratio"].update(ratio_interval=[1.01, 2.0]))
        self.fails("margin", "non-inferiority", lambda d: d.example["itt"]["pass_rate"].update(interval=[-0.04, 0.1]))
        self.fails("harm", "none significantly",
                   lambda d: d.core["summary"]["part_e"]["all_setups"]["tasks"][0].update(harm=True))
        for name in ("split", "own"):
            self.fails(name, "is chosen", lambda d: d.core["summary"]["part_j"].update(chosen="j2_sign_flip"))
            self.fails(name, "beats none", lambda d: d.core["summary"]["part_j"]["beats"].update(skillcheck=True))
        self.fails("placebo", "does not|does", lambda d: d.i["placebo_pairs"].update(cost_ratio_interval_excludes_1=11))
        self.fails("costs", "outside the scale",
                   lambda d: d.i["skills"]["caveman"].update(published_interval=["0.400000", "1.000000"]))

    def test_the_reanalysis_figures_fail_on_each_of_their_conditions(self):
        for name in ("negatives", "cells", "nulls", "band"):
            self.fails(name, "of the result file", lambda d: d.s2[0].update(rows=1))
            self.fails(name, "more than one shared effect", lambda d: (
                d.s2[0]["negatives"].update(null_95th=16.0),
                d.pages.update(s2=d.pages["s2"].replace("| 1.17, 3 |", "| 1.17, 16 |"))))
            self.fails(name, "reached the observed", lambda d: d.s2[0]["negatives"].update(p_is_floor=False))
            self.fails(name, "reproduces", lambda d: d.s2[0]["reproduction"].update(band=[1, 2]))

    def test_coverage_ranges_must_be_those_of_the_files(self):
        for old, new in (("0.925 to 0.965", "0.924 to 0.965"), ("about 0.91", "about 0.92"),
                         ("77.0 to 77.7", "77.0 to 77.8")):
            self.assertIn(old, public()["by_name"]["method"])
            self.fails("coverage", "files give",
                       lambda d: d.pages.update(method=d.pages["method"].replace(old, new)))


class SwappedFolders(unittest.TestCase):
    def test_the_stored_file_is_a_fresh_run(self):
        self.assertEqual(swapped_folders.OUT.read_text(encoding="utf-8"), swapped_folders.text())

    def test_the_registered_groups_give_the_stored_results_and_a_changed_count_is_caught(self):
        doc = expected("second-dataset")
        files = json.loads(second_fetch.FILES.read_text(encoding="utf-8"))["files"]
        out = swapped_folders.study(doc, files, second_dataset.DATA)          # stops unless they reproduce
        self.assertEqual(out["test4"]["registered"]["main"]["central"]["verdict"], "9x1")
        for number, part, key, message in (("1", "P", "B|central|0.00|3x3", "test 4, main"),
                                           ("7", "check1", "B|central|0.00|3x3", "test 4, temperature_0"),
                                           ("1", "P", "D|central|0.20|5x3", "test 3")):
            changed = json.loads(json.dumps(doc))
            changed["settings"][number][part][key]["rules"]["skillcheck"]["helps"] += 500
            with self.assertRaisesRegex(SystemExit, message):
                swapped_folders.study(changed, files, second_dataset.DATA)


class PartsFAndH(unittest.TestCase):
    def test_part_f_matches_only_when_it_is_whole_and_in_the_band(self):
        def line(rate=0.0094, scenarios=60, replications=18000):
            return replay_f.reading(dict(rate=rate, scenarios=scenarios, replications=replications, band=[0.004, 0.014]))

        self.assertEqual(line(), "match: 0.0094 is consistent with the published 0.009")
        self.assertIn("outside 0.004 to 0.014", line(rate=0.02))
        self.assertIn("only 17700 of 18000 replications in 59 of 60", line(scenarios=59, replications=17700))
        self.assertTrue(line(rate=None, scenarios=0, replications=0).startswith("mismatch: only 0 of 18000"))

    def test_part_h_counts_every_verdict_once(self):
        rule = dict(draws=100, unresolved=20, agrees=30, opposite=10, helps=25, harms=15)
        with mock.patch.object(build_readme, "load", return_value={"rules": {"a|3": rule, "b|3": "cannot speak"}}):
            self.assertEqual(build_readme.counted(), {"a|3": dict(verdict_rate=0.5, wrong_sign_share=0.25)})
        with mock.patch.object(build_readme, "load", return_value={"rules": {"a|3": dict(rule, helps=26)}}):
            with self.assertRaisesRegex(ValueError, "the counts of part H add up"):
                build_readme.counted()


class SentenceGuards(unittest.TestCase):
    names = ("replay-core", "leave-one-out", "replay-F", "replay-G", "replay-H", "replay-I")

    def fails(self, sentence, change):
        files = {name: expected(name) for name in self.names}
        files["derived"] = build_readme.derived()
        change(files)
        with self.assertRaisesRegex(ValueError, re.escape(sentence)):
            build_readme.require_sentences(files)

    def test_each_wording_fails_when_it_stops_being_true(self):
        build_readme.require_sentences({})

        def rate(files, key, rule="skillcheck", **values):
            files["replay-core"]["summary"]["main"][key]["rules"][rule].update(values)

        lift, zero = "D|central|0.20|", "B|central|0.00|"
        self.fails("1 eval in 5", lambda f: rate(f, lift + "3x3", helps="0.300000"))
        self.fails("nine rules", lambda f: f["replay-core"]["summary"]["main"][lift + "3x3"]["rules"].update(
            dotnet=dict(helps="0.1", harms="0.0", nothing="0.9")))
        self.fails("rule matters more", lambda f: rate(f, zero + "9x1", helps="0.900000"))
        self.fails("more than doubles", lambda f: rate(f, lift + "10x3", helps="0.400000"))
        self.fails("more than half", lambda f: rate(f, lift + "10x3", helps="0.510000"))
        self.fails("3 times in 10", lambda f: rate(f, "D|central|0.10|20x3", helps="0.310000"))
        self.fails("all 17 agent setups", lambda f: f["derived"].update(fewer_false=16))
        self.fails("only 12", lambda f: f["derived"].update(covered=17))
        self.fails("1 time in 5", lambda f: f["replay-core"]["summary"]["real_labels"]["9x1"]["rules"]["skillcheck"]
                   .update(flip_rate="0.300000"))
        self.fails("20 points on average", lambda f: f["derived"].update(recorded_gain=0.25))
        self.fails("4 evals in 100", lambda f: rate(f, "A|3x3", helps="0.060000"))
        self.fails("left out", lambda f: f["leave-one-out"]["setups"].update(differ=["x"]))
        self.fails("two side checks", lambda f: f["leave-one-out"]["models"]["runs"][0].update(spread_dependent=True))
        self.fails("all three match", lambda f: f["replay-G"].update(result="no match"))
        self.fails("the right data file", lambda f: f["replay-H"].update(result="no match"))
        self.fails("only 41 and 15 of the 392 pairs", lambda f: f["replay-H"]["rules"]["dotnet|5"].update(pairs_with_a_verdict=16))
        self.fails("significant harm",
                   lambda f: f["replay-core"]["summary"]["part_e"]["all_setups"]["tasks"][0].update(harm=True))
        self.fails("0.2 points", lambda f: f["derived"].update(widest_interval=0.0021))
        self.fails("OpenHands", lambda f: f["derived"].update(openhands=6))

    def test_each_wording_about_the_second_dataset_fails_when_it_stops_being_true(self):
        page = public()["pages"]["docs/DEVIATIONS.md"]
        build_readme.require_second({}, page)

        def fails(sentence, change):
            files = {name: expected(name) for name in ("second-dataset", "more-sizes")}
            files["second"] = build_readme.second_derived()
            change(files["second-dataset"], files["second"], files["more-sizes"])
            with self.assertRaisesRegex(ValueError, re.escape(sentence), msg=sentence):
                build_readme.require_second(files, page)

        fails("sentences of the second dataset", lambda d, s, m: d["sentences"]["findings"].update({"1": "No."}))
        fails("weakest of the four", lambda d, s, m: s.update(net_low=0.1))
        fails("weakest of the four",
              lambda d, s, m: d["checks"]["4"]["4"]["spreads"]["central"].update(verdict="trade-off"))
        fails("every 95% interval",
              lambda d, s, m: d["tests"]["2"]["quantities"]["all four rules"].update(result="unsettled"))
        fails("With 18 runs", lambda d, s, m: s.update(noticed_high=0.72))
        fails("With 18 runs", lambda d, s, m: s.update(missed_in_10=8))
        with self.assertRaisesRegex(ValueError, "exact tie"):
            build_readme.require_second({}, page.replace("1,270", "1,271"))
        fails("misses gains too", lambda d, s, m: d["summary"]["R"]["medium"]["9x1"].update(above_cutoff="0.010000"))
        fails("hardly differ", lambda d, s, m: s.update(close_3_high=0.09))
        fails("true gaps", lambda d, s, m: s.update(sign_kept=13))
        fails("Three more sizes", lambda d, s, m: m["sizes"]["30x1|0.05"].update(left_out=1))

    def test_each_wording_about_the_swapped_folders_fails_when_it_stops_being_true(self):
        page = public()["pages"]["docs/DEVIATIONS.md"]

        def fails(sentence, change):
            files = {"swapped-folders": expected("swapped-folders")}
            change(files["swapped-folders"])
            with self.assertRaisesRegex(ValueError, re.escape(sentence), msg=sentence):
                build_readme.require_swapped(files, page)

        build_readme.require_swapped({}, page)
        fails("two source folders", lambda s: s["test4"]["exchanged"]["main"]["central"].update(verdict="9x1"))
        fails("meet their marks", lambda s: s["planted"]["exchanged"]["3"].update(P="-0.010000"))
        fails("probably swapped", lambda s: s["names"]["11"].update(starts_nano_agent=9))
        fails("2,103 saved", lambda s: s["test4"]["exchanged"]["main"]["central"].update(saving=2103))
        fails("(correlation 0.92)", lambda s: s["correlations"].update({"2-5": "0.920000"}))

    def test_the_second_gaps_figure_fails_off_its_scale(self):
        real = build_figures.gap_rows
        with mock.patch.object(build_figures, "gap_rows", lambda: [(51.0, *real()[0][1:])]):
            with self.assertRaisesRegex(ValueError, "off the scale"):
                build_figures.draw("second-gaps", None, False)

    def test_the_setup_table_of_method_is_the_roster(self):
        page = public()["pages"]["docs/METHOD.md"]
        build_readme.require_setup_table(page, {})
        with self.assertRaisesRegex(ValueError, "17 setups"):
            build_readme.require_setup_table(page.replace("| Claude Haiku 4.5 | 87 |", "| Claude Haiku 4.5 | 86 |"), {})


class Pages(unittest.TestCase):
    def test_no_fold_and_no_table_outside_a_comment(self):
        for path, text in public()["pages"].items():
            self.assertNotIn("<details", text, path)
            self.assertIsNone(re.search(r"^\|", outside_comments(text), re.M), path)
            self.assertIsNone(re.search(r"^\|", outside_comments((build_readme.ROOT/path).read_text("utf-8"))
                                        .split("## Earlier analyses")[0], re.M), path)

    def test_every_relative_link_and_anchor_exists(self):
        def anchors(text):
            prose = re.sub(r"```.*?```", "", text, flags=re.S)
            return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#{1,6} (.+)$", prose, re.M)}

        pages = public()["pages"]
        for path, text in pages.items():
            links = re.findall(r"\]\(([^()\s]+)\)", text) + re.findall(r'(?:src|srcset)="([^"]+)"', text)
            for link in links:
                if link.startswith(("http:", "https:")):
                    continue
                target, _, anchor = link.partition("#")
                file = posixpath.normpath(posixpath.join(posixpath.dirname(path), target)) if target else path
                if file.startswith("docs/img/"):
                    self.assertIn(file[9:], public()["images"], f"{path}: {link}")
                    continue
                self.assertTrue(file in pages or (build_readme.ROOT/file).is_file(), f"{path}: {link}")
                if anchor:
                    page = pages[file] if file in pages else (build_readme.ROOT/file).read_text("utf-8")
                    self.assertIn(anchor, anchors(page), f"{path}: {link}")


class Outcome(unittest.TestCase):
    def test_outcome_sentence_wordings(self):
        def sentences(recommend, rule, spread=False):
            return build_chart.outcome_sentences(dict(central=dict(recommend=recommend, rule=rule),
                                                      spread_dependent=spread))

        self.assertTrue(sentences("9x1", 1)[0].startswith("With 18 runs, nine tasks run once"))
        self.assertTrue(sentences("3x3", 1)[0].startswith("With 18 runs, three tasks run three times"))
        self.assertIn("neither layout wins", sentences(None, 2)[0])
        self.assertIn("no layout clearly better", sentences(None, 3)[0])
        self.assertEqual(sentences("9x1", 1)[1], [])
        self.assertEqual(len(sentences("9x1", 2, True)[1]), 2)


class Readme(unittest.TestCase):
    files = dict(r=dict(a=[dict(rate="0.089094", other="0.010000")], status="cannot speak"))

    def fill(self, template):
        return build_readme.fill(template, False, dict(self.files))

    def test_slots(self):
        self.assertEqual(self.fill("{{ r/a/0/rate :: pct1 }}, {{ r/a/0/rate + r/a/0/other :: pct1 }}, {{ r/status :: text }}"),
                         "8.9%, 9.9%, cannot speak")

    def test_unknown_path_unfilled_slot_and_wrong_format_are_errors(self):
        with self.assertRaisesRegex(KeyError, "unknown path"):
            self.fill("{{ r/a/0/missing :: pct1 }}")
        for bad in ("{{ r/status }}", "{{r/status :: text}}", "{{ r/status :: pct1 }}"):
            with self.assertRaises(ValueError, msg=bad):
                self.fill(bad)

    def test_tasks_picture_counts_come_from_the_data(self):
        from replay import draws
        root = Path(__file__).resolve().parents[1]
        gains = {}
        for p in draws.roster(draws.task_table(root/"data"/"s2-rows-primary.jsonl.gz")):
            for i, task in enumerate(p.tasks):
                gains.setdefault(task, []).append(p.k1[i]/p.n1[i] - p.k0[i]/p.n0[i])
        mean = [sum(v)/len(v) for v in gains.values()]
        want = (sum(g >= 0.3 - 1e-9 for g in mean), sum(1e-9 < g < 0.3 - 1e-9 for g in mean),
                sum(g < -1e-9 for g in mean), sum(abs(g) <= 1e-9 for g in mean))
        alt = re.search(r'<img alt="Pass rates of the 89 tasks[^"]*"', (root/"README.md").read_text(encoding="utf-8"))[0]
        said = re.search(r"(\d+) gained 30 points or more, (\d+) gained less, (\d+) did worse and (\d+) did not change", alt)
        self.assertEqual(tuple(map(int, said.groups())), want)

    def test_missing_rule_numbers_come_from_the_data(self):
        from replay import draws
        root = Path(__file__).resolve().parents[1]
        rates = {}
        for p in draws.roster(draws.task_table(root/"data"/"s2-rows-primary.jsonl.gz")):
            for i, task in enumerate(p.tasks):
                rates.setdefault(task, []).append((p.k0[i]/p.n0[i], p.k1[i]/p.n1[i]))
        read = json.loads((root/"map"/"hidden-rules.json").read_text(encoding="utf-8"))
        groups = {True: [], False: []}
        for task, r in read.items():
            start, end = (sum(x)/len(x) for x in zip(*rates[task]))
            groups[r["A"]["hidden"] == r["B"]["hidden"] == "yes"].append((start, end))
        (n, gain, hit, hard), (m, other, hit2, hard2) = (
            (len(g), round(100*sum(e - s for s, e in g)/len(g)), sum(s < 0.1 and e >= 0.5 for s, e in g),
             sum(s < 0.1 for s, _ in g)) for g in (groups[True], groups[False]))
        main, more = ((root/f).read_text(encoding="utf-8") for f in ("README.md", "map/README.md"))
        self.assertIn(f"{gain} points on {n} tasks, against {other} points on the other {m}.", main)
        for said in (f"skills added {gain} points. On the other tasks they still added {other}.",
                     f"added {gain} points on average and {hit} of the {hard} hardest tasks reached 50%",
                     f"they added {other} points and {hit2} of {hard2} did.", f"| {n} | {gain} points (",
                     f"| {m} | {other} points (", f"| {hit} of {hard} |", f"| {hit2} of {hard2} |"):
            self.assertIn(said, more)

    def test_ready_made_price_and_upgrade_numbers_come_from_the_data(self):
        from replay import draws
        root = Path(__file__).resolve().parents[1]
        gains = {}
        for p in draws.roster(draws.task_table(root/"data"/"s2-rows-primary.jsonl.gz")):
            for i, task in enumerate(p.tasks):
                gains.setdefault(task, []).append(p.k1[i]/p.n1[i] - p.k0[i]/p.n0[i])
        read = json.loads((root/"map"/"hidden-rules.json").read_text(encoding="utf-8"))
        yes = {q: {t for t, r in read.items() if r["A"][q] == r["B"][q] == "yes"} for q in ("hidden", "solution")}
        seen = {t for t, r in read.items() if "yes" in (r[k][q] for k in "AB" for q in ("hidden", "solution"))}
        points = lambda tasks: round(100*sum(sum(gains[t])/len(gains[t]) for t in tasks)/len(tasks))
        ready, neither, both = yes["solution"], set(read) - seen, len(yes["solution"] & yes["hidden"])

        setups = json.loads((root/"map"/"vals-breakdown.json").read_text(encoding="utf-8"))["setups"]
        pairs = [(a, b) for a in setups for b in setups if b["without"]["cost"] > a["without"]["cost"]]
        won = sum(a["with"]["passed"] > b["without"]["passed"] for a, b in pairs)
        rise = {m["name"]: m["with"]["passed"] - m["without"]["passed"] for m in setups if m["program"] == "OpenHands"}
        lines = (("Claude Opus 4.8", "Claude Opus 5", "Claude Opus 5.6"), ("Claude Sonnet 4.6", "Claude Sonnet 5", "Claude Sonnet 5.6"),
                 ("DeepSeek V4 Flash 0731", "DeepSeek V4.1 Flash"), ("GPT 5.4 (xhigh)", "GPT 5.5"), ("GLM 5.2", "GLM 5.3"),
                 ("Gemini 3.5 Flash", "Gemini 3.7 Flash", "Gemini 3.8 Flash"), ("Grok 4.3", "Grok 4.5", "Grok 4.6"),
                 ("MiniMax-M3", "MiniMax-M4"), ("Muse Spark 1.1", "Muse Spark 1.2"))
        steps = [s for line in lines for s in zip(line, line[1:])]
        smaller = sum(rise[new] < rise[old] for old, new in steps)

        main, more = ((root/f).read_text(encoding="utf-8") for f in ("README.md", "map/README.md"))
        share = f"in {round(100*won/len(pairs))}% of {len(pairs)} pairs"
        upgrades = f"In {smaller} of {len(steps)} upgrades"
        for said in (f"added {points(ready)} points on {len(ready)} tasks, and {both} of those are among the {len(yes['hidden'])}.",
                     f"On {len(neither)} tasks with no missing rule and no ready-made answer, they added {points(neither)} points.",
                     share, upgrades):
            self.assertIn(said, main)
        for said in (f"| {len(ready)} | {points(ready)} points (", f"| {len(neither)} | {points(neither)} points (",
                     f"because {both} tasks have both", share, upgrades):
            self.assertIn(said, more)


if __name__ == "__main__":
    unittest.main()
