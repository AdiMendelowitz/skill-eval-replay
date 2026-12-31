"""Builds the five public pages and their pictures: README.md and docs/RESULTS.md from their templates, and the
pictures of docs/METHOD.md, docs/S2.md and docs/DEVIATIONS.md between their figure markers.

  uv run python -m scripts.build_readme [--public] [--check]

A slot is `{{ path :: format }}`: the path starts with a file name in expected/ without .json (or `data`, counted from
the data files, or `derived`, `second` and `counted`, worked out from the results files) and goes down by keys and list positions, separated
by "/". `a + b` adds two paths. A slot that starts with @ is a block the code writes. --public leaves out
docs/README.earlier.md; --check writes nothing and exits 1 when a page or picture differs from a fresh build.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

import argparse
import json
import re
from html import escape

from scripts import build_chart, build_figures, plan, second_dataset

ROOT = Path(__file__).resolve().parents[1]
SLOT = re.compile(r"\{\{ (.+?) \}\}")
TEMPLATES = {"README.md": "docs/README.tmpl.md", "docs/RESULTS.md": "docs/RESULTS.tmpl.md"}
HAND = ("docs/METHOD.md", "docs/S2.md", "docs/DEVIATIONS.md")
MARKED = re.compile(r"^<!-- figure (\S+) -->$(?:(?:(?!^<!-- figure ).)*?^<!-- /figure -->$)?", re.M | re.S)
TABLE = re.compile(r"(?:^\|.*\|[ \t]*\n)+", re.M)
COMMENTED = re.compile(r"^<!-- table (\d+)\n(.*?)\n-->$", re.M | re.S)


def derived():
    """Values of the sentences about setups, from the per-setup counts."""
    from scripts.replay_run import roster_mean
    core = load("replay-core")
    evals, rows = core["header"]["evals"], []
    counts = {key: [] for key in ("f3", "f9", "c3", "c9")}
    for setup in core["setups"]:
        for key, (scenario, cell, fields) in dict(
                f3=("B|central|0.00", "3x3", ("helps", "harms")), f9=("B|central|0.00", "9x1", ("helps", "harms")),
                c3=("D|central|0.20", "3x3", ("helps",)), c9=("D|central|0.20", "9x1", ("helps",))).items():
            counts[key].append(sum(setup["core"][f"{scenario}|{cell}"]["rules"]["skillcheck"][f] for f in fields))
        rows.append({k: v[-1] for k, v in counts.items()})
    means = {k: roster_mean(v, evals) for k, v in counts.items()}
    gap = (means["f3"][0] - means["f9"][0]) - (means["c3"][0] - means["c9"][0])
    half = sum(((m[2] - m[1])/2)**2 for m in means.values())**0.5
    noticed = [r["c3"]/evals for r in rows]
    return dict(setups=len(rows), fewer_false=sum(r["f9"] < r["f3"] for r in rows),
                covered=sum(r["f3"] - r["f9"] >= r["c3"] - r["c9"] for r in rows),
                noticed_low=min(noticed), noticed_high=max(noticed), saving_minus_loss=gap,
                gap_low=gap - half, gap_high=gap + half,
                openhands=sum(s["name"].startswith("openhands|") for s in core["setups"]),
                recorded_gain=sum(float(s["c"]["reference"]["mean"]) for s in core["setups"])/len(rows),
                widest_interval=max((m[2] - m[1])/2 for m in means.values()))


def counted():
    """Part H with every verdict counted once, where its results file averages over the pairs."""
    out = {}
    for name, rule in load("replay-H")["rules"].items():
        if isinstance(rule, str):                        # a rule that cannot speak at this size
            continue
        resolved, verdicts = rule["draws"] - rule["unresolved"], rule["agrees"] + rule["opposite"]
        need(verdicts == rule["helps"] + rule["harms"], "the counts of part H add up", (name, rule))
        out[name] = dict(verdict_rate=verdicts/resolved, wrong_sign_share=rule["opposite"]/verdicts)
    return out


def second_derived():
    """Values of the sentences about the second dataset that its results file doesn't hold as they are printed."""
    doc, core = load("second-dataset"), load("replay-core")
    evals, pairs = doc["header"]["evals"], doc["pairs"]
    central = doc["tests"]["4"]["spreads"]["central"]
    net = float(central["net_advantage_of_9x1"])
    half = 100*sum(((float(v[2]) - float(v[1]))/2)**2 for v in central["rates"].values())**0.5

    def share(n, cell, fields=("helps",)):
        return sum(pairs[str(n)]["R"][cell]["rules"]["skillcheck"][f] for f in fields)/evals

    groups = second_dataset.GROUPS
    medium = [abs(float(pairs[str(n)]["reference"])) for n in groups["medium"]]
    noticed = [share(n, "20x3") for n in groups["medium"]]
    close = {k: [share(n, c, ("helps", "harms")) for n in groups["close"]] for k, c in (("3", "3x3"), ("9", "9x1"))}
    checked = doc["checks"]["5"]
    flipped = [n for n, c in checked.items() if float(c["reference"])*float(pairs[n]["reference"]) <= 0]
    tasks = [s["tasks"] for s in core["setups"]]
    return dict(settings=len(doc["settings"]), tasks=second_dataset.TASKS, runs_each=second_dataset.RUNS,
                total_runs=len(doc["settings"])*second_dataset.TASKS*second_dataset.RUNS,
                net=net, net_low=net - half, net_high=net + half,
                medium_low=int(100*min(medium))/100, medium_high=max(medium), noticed_low=min(noticed), noticed_high=max(noticed),
                missed_in_10=round(10*(1 - sum(share(n, "9x1") for n in groups["medium"])/len(medium))),
                close_3_low=min(close["3"]), close_3_high=max(close["3"]), close_9_low=min(close["9"]),
                close_9_high=max(close["9"]), sign_total=len(checked), sign_kept=len(checked) - len(flipped),
                flipped=[abs(float(pairs[n]["reference"])) for n in flipped],
                share_low=40/max(tasks), share_high=40/min(tasks))


def low_spread_tie():
    """(saving, loss, evals) of nine tasks at the low spread, counted over the main settings."""
    doc = load("second-dataset")
    units = [doc["settings"][str(n)]["P"] for n in second_dataset.MAIN]

    def total(key, fields):
        return sum(u[key]["rules"]["skillcheck"][f] for u in units for f in fields)

    false, correct = ("helps", "harms"), ("helps",)
    return (total("B|low|0.00|3x3", false) - total("B|low|0.00|9x1", false),
            total("D|low|0.20|3x3", correct) - total("D|low|0.20|9x1", correct), len(units)*doc["header"]["evals"])


def require_second(files, deviations):
    """The wordings about the second dataset that no slot carries."""
    doc = resolve("second-dataset/tests", files) and files["second-dataset"]
    second = resolve("second/settings", files) and files["second"]
    tests, evals = doc["tests"], doc["header"]["evals"]
    spreads = tests["4"]["spreads"]
    stored = dict(tests, **{"4": dict(tests["4"], spreads={
        k: dict(v, net_advantage_of_9x1=float(v["net_advantage_of_9x1"])) for k, v in spreads.items()})})
    built = second_dataset.sentences(stored, float(doc["planted_spread_at_3x3"]))
    need(doc["sentences"] == built, "the sentences of the second dataset", built)

    verdict = {s: v["verdict"] for s, v in spreads.items()}
    shown = [f"{second[k]:.1f}" for k in ("net", "net_low", "net_high")]
    checks = [doc["checks"][c]["4"]["spreads"]["central"]["verdict"] for c in "1234"]
    weakest = (verdict["central"], shown, second["net_low"] < 0 < second["net_high"], checks)
    wanted = ("9x1", ["0.2", "-0.3", "0.8"], True, ["trade-off"]*3 + ["9x1"])
    need(weakest == wanted, "It is also the weakest of the four; all four findings met the mark; Three of the four repeat "
         "checks choose neither layout. They are the checks for the six setups labelled temperature 0, with whole runs", weakest)
    need([tests[n]["result"] for n in "1234"] == ["holds"]*4, "All four findings met the mark", tests)
    need(all(q["result"] == "holds" for n in "123" for q in tests[n]["quantities"].values()), "every 95% interval", tests)

    gaps = [round(100*second["noticed_low"]), round(100*second["noticed_high"]), second["missed_in_10"]]
    need(gaps == [38, 71, 9], "With 18 runs", gaps)

    saving, loss, drawn = low_spread_tie()
    need(verdict["low"] == "trade-off" and saving == loss == 1270 and drawn == 60000 and
         "1,270 in 60,000 evals" in deviations, "an exact tie", (verdict["low"], saving, loss, drawn))
    need(verdict["central"] == verdict["high"] == "9x1", "the rules would not have added", verdict)

    medium = doc["summary"]["R"]["medium"]["9x1"]
    rule, cut = float(medium["rules"]["skillcheck"]["helps"]), float(medium["above_cutoff"])
    null = doc["summary"]["P"]["B|central|0.00|9x1"]
    false = (float(null["above_cutoff"]), float(null["rules"]["skillcheck"]["helps"]))
    need(rule < cut < 0.5 and false[0] < false[1], "The rule misses gains too", (rule, cut, false))

    references = [abs(float(doc["pairs"][str(n)]["reference"])) for n in second_dataset.GROUPS["close"]]
    close = [f"{100*second[k]:.1f}" for k in ("close_3_low", "close_3_high", "close_9_low", "close_9_high")]
    need(max(references) < 0.01 and close == ["1.0", "8.8", "0.6", "4.8"], "Agents that hardly differ", close)
    flipped = second["flipped"]
    need((second["sign_kept"], second["sign_total"], len(flipped)) == (14, 15, 1) and flipped[0] < 0.01,
         "A check on the true gaps", (second["sign_kept"], second["sign_total"], flipped))
    require_swapped(files, deviations)
    sizes = resolve("more-sizes/sizes", files)
    need(all((r["setups"], r["left_out"]) == (17, 0) for r in sizes.values()), "Three more sizes", sizes)


def require_swapped(files, deviations):
    """The wordings about the two folders that are probably swapped."""
    swapped = resolve("swapped-folders/test4", files) and files["swapped-folders"]
    four, points, names = swapped["test4"], swapped["planted"], swapped["names"]
    central = {f"{v} {g}": four[v][g]["central"] for v in four for g in four[v]}
    verdicts = {k: c["verdict"] for k, c in central.items()}
    need(verdicts == {"registered main": "9x1", "registered temperature_0": "trade-off",
                      "exchanged main": "trade-off", "exchanged temperature_0": "9x1"},
         "The main comparison also chooses neither if we exchange two source folders", verdicts)
    for version, tests in points.items():
        under = all(float(v) < 0.5 for v in tests["1"].values())
        over = all(float(v) > 0 for n in "23" for v in tests[n].values())
        need(under and over, "the first three findings still meet their marks", (version, tests))
    want = {"2": dict(reports=10, r2egym=10, temp_0=10, starts_nano_agent=0),
            "11": dict(reports=10, r2egym=0, temp_0=0, starts_nano_agent=10),
            **{str(n): dict(reports=10, label_temperature=10) for n in (4, 5, 6, 10, 12)}}
    need(names == want, "Two folders are probably swapped", names)
    r = {k: f"{float(v):.2f}" for k, v in swapped["correlations"].items()}
    said = {k: (f"{c['saving']:,}", f"{c['loss']:,}") for k, c in central.items()}
    (a, b), (c, d) = said["registered main"], said["exchanged main"]
    (e, f), (g, h) = said["registered temperature_0"], said["exchanged temperature_0"]
    for typed in (f"from {a} saved and {b} lost (nine tasks) to {c} saved and {d} lost (neither layout)",
                  f"from {e} and {f} (neither) to {g} and {h} (nine tasks)",
                  f"(correlation {r['2-5']}) more closely than nano-agent with DeepSWE ({r['2-8']})",
                  f"({r['11-5']} and {r['11-8']})"):
        need(typed in deviations, typed, "expected/swapped-folders.json says it, docs/DEVIATIONS.md does not")


def load(name):
    if name == "second":
        return second_derived()
    if name == "data":
        return data_counts()
    if name == "derived":
        return derived()
    if name == "counted":
        return counted()
    path = ROOT/"expected"/f"{name}.json"
    if not path.is_file():
        raise KeyError(f"no results file {name}.json")
    return json.loads(path.read_text(encoding="utf-8"))


def data_counts():
    """Counts that no results file holds."""
    from replay import draws
    from scripts.replay_run import DATA
    study = draws.roster(draws.task_table(DATA))
    return dict(trials_study_setups=sum(int((p.n0 + p.n1).sum()) for p in study),
                example_runs=len(json.loads((ROOT/"data"/"example-claims-check"/"runs.json").read_text("utf-8"))))


def resolve(path, files):
    name, *keys = path.split("/")
    if name not in files:
        files[name] = load(name)
    value = files[name]
    for key in keys:
        try:
            value = value[int(key)] if isinstance(value, list) else value[key]
        except (KeyError, IndexError, ValueError, TypeError):
            raise KeyError(f"unknown path {path}: no {key!r}") from None
    return value


def layout(value):
    return "neither" if value is None else value.replace("x", " x ")


def render(value, fmt):
    kind, _, field = fmt.partition(":")
    if kind == "pct1":
        return f"{100*float(value):.1f}%"
    if kind == "per100":
        return f"{100*float(value):.0f}"
    if kind == "paren" and isinstance(value, str) and value.startswith("match: "):
        return f"match ({value[7:]})"
    if kind in ("pp0", "pp1"):
        return f"{100*float(value):.{kind[2]}f}"
    if kind in ("num0", "num1", "num2", "num3"):
        return f"{float(value):.{kind[3]}f}"
    if kind == "int":
        return f"{int(value):,}"
    if kind == "text" and isinstance(value, str):
        return value
    if kind == "yesno" and isinstance(value, bool):
        return "yes" if value else "no"
    if kind == "layout":
        return layout(value)
    if kind == "count":
        return str(len(value))
    if kind == "count_true":
        return str(sum(bool(x[field]) for x in value))
    if kind == "count_negative":
        return str(sum(float(x[field]) < 0 for x in value))
    if kind == "count_equal":
        name, _, wanted = field.partition("=")
        return str(sum(x[name] == wanted for x in value))
    if kind in ("min", "max"):
        return str((min if kind == "min" else max)(x[field] for x in value))
    raise ValueError(f"cannot format {str(value)[:40]!r} as {fmt}")


def block(words, files, public):
    """The slots that start with @."""
    name, *args = words.split()
    core = resolve("replay-core", files)
    if name == "@require_narrow":                        # the sentences after this slot fit only this outcome
        central = core["summary"]["headline"]["main"]["central"]
        if (central["recommend"], central["rule"]) != ("9x1", 2):
            raise ValueError(f"the first screen fits only 9x1 under rule 2, not {central}")
        return ""
    if name == "@require_robust":
        headline = core["summary"]["headline"]
        found = {f"main {s}": headline["main"][s]["recommend"] for s in ("low", "central", "high")}
        found.update({v: headline[v]["central"]["recommend"] for v in ("exact_three_trials", "one_setup_per_model")})
        differ = {k: v for k, v in found.items() if v != "9x1"}
        if differ:
            raise ValueError(f"the first screen says every check gives 9x1, but: {differ}")
        return ""
    if name in ("@audit_check", "@audit_note"):
        headline = resolve("without-audit-tasks", files)["headline"]
        central = headline["central"]
        same = len({headline[s]["recommend"] for s in ("low", "central", "high")}) == 1
        if name == "@audit_note":
            if central["recommend"] != "9x1":
                return " Without three tasks that an audit questioned, it doesn't hold."
            return "" if same else " Without three tasks that an audit questioned, it depends on how much effects vary."
        rate = {k: f"{100*float(v[0]):.1f}%" for k, v in central["rates"].items()}
        recommend = "neither layout" if central["recommend"] is None else layout(central["recommend"])
        last = ("The same holds when effects vary less or more between tasks." if same else
                "The recommendation changes when effects vary less or more between tasks.")
        return ("- Without the three tasks that an audit questioned ([limits](#limits)), the main comparison recommends "
                f"{recommend}. False verdicts are {rate['false 3x3']} at 3 x 3 and {rate['false 9x1']} at 9 x 1, and "
                f"correct ones {rate['correct 3x3']} and {rate['correct 9x1']}. {last} The spread of the effects was "
                "estimated again without the three tasks, so this check changes two things at once.")
    if name == "@outcome":
        outcome, follow = build_chart.outcome_sentences(core["summary"]["headline"]["main"])
        return " ".join([outcome, *follow])
    if name == "@plan":
        return plan.render(plan.plan(core, int(args[0]), float(args[1]))).rstrip("\n")
    if name == "@j_verdict":
        beaten = [rule for rule, beats in core["summary"]["part_j"]["beats"].items() if beats is True]
        if not beaten:
            return "Our rule beats none of the existing rules under the published comparison."
        return f"Our rule beats these existing rules under the published comparison: {', '.join(beaten)}."
    if name == "@public_flag":
        return " --public" if public else ""
    if name == "@licence":
        return "\n- Licences: `LICENSE` for the code and `NOTICE.md` for what came from others" if public else ""
    if name == "@earlier":
        return "" if public else "\n" + (ROOT/"docs"/"README.earlier.md").read_text(encoding="utf-8").rstrip("\n") + "\n"
    raise KeyError(f"unknown block {words}")


def fill(template, public, files=None):
    files = {} if files is None else files

    def one(match):
        words = match[1]
        if words.startswith("@"):
            return block(words, files, public)
        path, separator, fmt = words.partition(" :: ")
        if not separator:
            raise ValueError(f"slot without a format: {words}")
        parts = [resolve(p, files) for p in path.split(" + ")]
        return render(sum(float(x) for x in parts) if len(parts) > 1 else parts[0], fmt)

    out = SLOT.sub(one, template)
    if "{{" in out or " }}" in out:    # LaTeX closes braces without a space
        raise ValueError("unfilled slot in the template")
    return out


def need(condition, sentence, value):
    if not condition:
        raise ValueError(f"the sentence {sentence!r} is untrue: {value}")


def require_sentences(files):
    """The wordings of the pages that no slot carries. Each fails the build when the results no longer bear it out."""
    core, loo = resolve("replay-core", files), resolve("leave-one-out", files)
    main, real = core["summary"]["main"], core["summary"]["real_labels"]
    extra = resolve("derived/setups", files) and files["derived"]

    def rate(cell, scenario="D|central|0.20", rule="skillcheck", fields=("helps",)):
        row = main[f"{scenario}|{cell}"]["rules"][rule]
        return None if isinstance(row, str) else 100*sum(float(row[f]) for f in fields)

    def false(cell, scenario="B|central|0.00", rule="skillcheck"):
        return rate(cell, scenario, rule, ("helps", "harms"))

    correct = [rate("3x3"), rate("9x1")]
    need(all(17 <= c <= 23 for c in correct), "only about 1 eval in 5 notices", correct)
    need(all(c < 50 for c in correct), "most small evals miss a real gain", correct)
    keys = [k for k, _ in build_figures.RULES]
    mute = [k for k in keys if rate("3x3", rule=k) is None]
    need(len(keys) == 9 and len(mute) == 4, "four of these nine rules can never give a verdict on three tasks", mute)
    speaking = [k for k in keys if k not in mute]
    for values, a, b in (([false("3x3", rule=k) for k in speaking], false("3x3"), false("9x1")),
                         ([rate("3x3", rule=k) for k in speaking], *correct)):
        need(max(values) - min(values) > abs(a - b), "the rule matters more than the layout", values)
    at18, at60 = rate("3x3"), rate("10x3")
    need(at60 > 2*at18, "more than doubles the chance", (at18, at60))
    need(at60 < 50, "more than half of the evals still miss it", at60)
    need(at60 - at18 > abs(correct[1] - correct[0]), "more runs help more than a better layout", (at18, at60, correct))
    small = rate("20x3", "D|central|0.10")
    need(small < 30, "120 runs notice a 10-point gain less than 3 times in 10", small)
    need(extra["fewer_false"] == extra["setups"], "fewer false verdicts in all 17 agent setups", extra["fewer_false"])
    need(extra["covered"] < extra["setups"], "the saving covered the loss in only 12", extra["covered"])
    flips = 100*float(real["9x1"]["rules"]["skillcheck"]["flip_rate"])
    need(17 <= flips <= 23, "SkillCheck's answer changes about 1 time in 5", flips)
    need(0.18 <= extra["recorded_gain"] <= 0.22, "recorded gains average about 20 points (skills gain 20 points on average)", extra["recorded_gain"])
    placebo = [false("3x3", "A"), false("9x1", "A")]
    need(all(3.5 <= v <= 4.5 for v in placebo), "a false verdict in about 4 evals of 100 (4 evals in 100)", placebo)
    need(abs(placebo[0] - placebo[1]) < 1, "the two layouts are level", placebo)
    for name in ("setups", "models"):
        need(not loo[name]["differ"], "the recommendation stayed the same when any one was left out", loo[name]["differ"])
    disagreed = sum(r["spread_dependent"] for name in ("setups", "models") for r in loo[name]["runs"])
    need(disagreed == 2, "two side checks disagreed", disagreed)
    matches = [resolve(f"replay-{p}/result", files) for p in "FGI"]
    need(all(m.startswith("match: ") for m in matches), "all three match", matches)
    batches = resolve("replay-H/result", files)
    need(batches == "match: input md5 as PREREG, 392 skill and setup pairs", "the right data file", batches)
    few = [resolve(f"replay-H/rules/{r}|5/pairs_with_a_verdict", files) for r in ("paired_t", "dotnet")]
    need(few == [41, 15], "only 41 and 15 of the 392 pairs", few)
    harmed = [t["task"] for part in core["summary"]["part_e"].values() for t in part["tasks"] if t["harm"]]
    need(not harmed, "we did not find significant harm", harmed)
    need(100*extra["widest_interval"] <= 0.2, "at most 0.2 points either way", 100*extra["widest_interval"])
    need(extra["openhands"] == 7, "Seven of the 17 setups here use OpenHands", extra["openhands"])


def require_setup_table(page, files):
    """METHOD section 9 against the roster of the run."""
    setups = resolve("replay-core", files)["setups"]
    rows = [build_figures.cells_of(l) for l in page.split("## 9. The 17 setups")[1].split("\n") if l.startswith("|")][2:]
    tools = {"claude-code": "Claude Code", "codex": "Codex", "gemini-cli": "Gemini CLI", "openhands": "OpenHands"}
    want = [(tools[s["name"].split("|")[0]], str(s["tasks"])) for s in setups]
    have = [(r[0], r[2]) for r in rows]
    need(want == have, "the 17 setups and their task counts", [x for x in zip(have, want) if x[0] != x[1]] or len(have))


def picture(name, alt, folder):
    file = build_figures.ALIASES.get(name, name)
    width = ' width="740"' if folder == "docs/img/" else ""          # the main README only: a little smaller
    return (f"<!-- figure {name} -->\n<picture>\n"
            f'  <source media="(max-width: 768px)" srcset="{folder}{file}-phone-dark.svg">\n'
            f'  <img alt="{escape(alt)}"{width} src="{folder}{file}-dark.svg">\n</picture>\n<!-- /figure -->')


def templated(path, public, files):
    """A filled template, with each title as an <h1> around its picture and each table marked for its picture.
    Returns the page and {picture name: Markdown of its table}."""
    text = fill((ROOT/TEMPLATES[path]).read_text(encoding="utf-8"), public, files)
    text = re.sub(r"^# .+\n\n(<!-- figure title-\S+ -->)$", r"<h1>\n\1\n</h1>", text, flags=re.M)
    sources = {}
    if path != "README.md":
        page = Path(path).stem.lower()

        def mark(match):
            name = f"table-{page}-{len(sources) + 1}"
            sources[name] = match[0]
            return f"<!-- figure {name} -->\n"

        head, earlier = text, ""
        if not public:                           # the earlier text keeps its own tables
            earlier = block("@earlier", files, public)
            head = text[:len(text) - len(earlier) - 1] if earlier else text
        text = TABLE.sub(mark, head) + (earlier + "\n" if earlier else "")
    return text, sources


def build(public):
    """({page path: text}, {image file name: SVG})."""
    files, pages, sources = {}, {}, {}
    require_sentences(files)
    for path in TEMPLATES:
        pages[path], tables = templated(path, public, files)
        sources.update(tables)
    for path in HAND:
        pages[path] = (ROOT/path).read_text(encoding="utf-8")
        page = Path(path).stem.lower()
        for number, source in COMMENTED.findall(pages[path]):
            sources[f"table-{page}-{number}"] = source
    require_second(files, pages["docs/DEVIATIONS.md"])
    require_setup_table(pages["docs/METHOD.md"], files)
    data = build_figures.Data({Path(p).stem.lower(): text for p, text in pages.items()})
    images = {}
    for path, text in pages.items():
        folder = "docs/img/" if path == "README.md" else "img/"

        def one(match):
            name = match[1]
            alt = None
            for narrow in (False, True):
                svg, alt, _ = build_figures.draw(name, data, narrow, sources.get(name))
                file = build_figures.ALIASES.get(name, name)
                images[f"{file}-{'phone-' if narrow else ''}dark.svg"] = svg
            return picture(name, alt, folder)

        pages[path] = MARKED.sub(one, text)
    return pages, images


def stale(pages, images):
    """One line for each page or picture that differs from a fresh build."""
    out = []
    for name, built in [*pages.items(), *((f"docs/img/{n}", t) for n, t in images.items())]:
        path = ROOT/name
        old = path.read_bytes().decode("utf-8") if path.is_file() else ""
        if old != built:
            differ = [i for i, (x, y) in enumerate(zip(old.split("\n"), built.split("\n")), 1) if x != y]
            out.append(f"{name} differs from a fresh build, from line {differ[0] if differ else 'end'}")
    out += [f"docs/img/{p.name} is no picture of a fresh build" for p in sorted((ROOT/"docs"/"img").glob("*"))
            if p.name not in images]
    return out


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--public", action="store_true")
    p.add_argument("--check", action="store_true")
    a = p.parse_args(argv)
    if not a.public and not (ROOT/"docs"/"README.earlier.md").is_file():
        print("STOP: docs/README.earlier.md is not in this copy; add --public")
        return 1
    pages, images = build(a.public)
    if a.check:
        bad = stale(pages, images)
        print("\n".join(f"FAIL {line}" for line in bad) if bad else
              f"PASS {len(pages)} pages and {len(images)} pictures match a fresh build")
        return 1 if bad else 0
    (ROOT/"docs"/"img").mkdir(parents=True, exist_ok=True)
    for name, content in [*pages.items(), *((f"docs/img/{n}", t) for n, t in images.items())]:
        (ROOT/name).write_text(content, encoding="utf-8", newline="\n")
    print(f"wrote {len(pages)} pages and {len(images)} pictures")
    return 0


if __name__ == "__main__":
    sys.exit(main())
