"""Draws the figures and table pictures in docs/img/. Standard library only; the lettering comes as outlines from
scripts/figure_glyphs.json. Results come from expected/ and data/, or from the filled pages where only a page holds
the number. scripts.build_readme writes the files:

  uv run python -m scripts.build_readme
"""
import sys
sys.dont_write_bytecode = True
import csv
import json
import math
import re
from pathlib import Path

from scripts import build_chart
from scripts.build_chart import TITLE, closed, num, pol, rnd

ROOT = Path(__file__).resolve().parents[1]
S = build_chart.THEME
CANNOT = "cannot speak"
RULES = (("skillcheck", "SkillCheck"), ("dotnet", "dotnet sign test"), ("vally", "vally-cli McNemar"),
         ("agent_skill_eval", "agent-skill-eval"), ("harness", "skill-eval-harness"),
         ("nvidia", "NVIDIA thresholds (adapted)"), ("any_difference", "Any positive difference"),
         ("paired_t", "Paired t test"), ("evalstats", "evalstats"))
LAY = (("3 x 3", "three tasks, each run three times"), ("9 x 1", "nine tasks, each run once"))


def need(condition, message):
    if not condition:
        raise ValueError(message)


def pc(value):
    return f"{value:.1f}%"


def pct(value):
    """A share from a results file, as the pages print it."""
    return f"{100*float(value):.1f}%"


def n1(value):
    return round(value, 1)


# ---------------------------------------------------------------- the numbers
def read(name):
    return json.loads((ROOT/"expected"/f"{name}.json").read_text(encoding="utf-8"))


def found(pattern, text, what):
    match = re.search(pattern, text)
    need(match, f"the page no longer says {what}")
    return match.groups()


class Data:
    """Every number the figures show. A figure's guard runs when it is drawn."""

    def __init__(self, pages):
        self.pages = pages
        core = self.core = read("replay-core")
        self.loo = read("leave-one-out")
        self.f = read("replay-F")
        self.i = read("replay-I")
        self.example = read("example-claims-check")
        self.s2 = [read(f"s2-result-{v}") for v in ("primary", "pooled")]
        self.registered = read("s2-registered-primary")
        self.evals = core["header"]["evals"]
        main = core["summary"]["main"]

        def rates(rule, cell):
            zero, lift = (main[f"{key}|{cell}"]["rules"][rule] for key in ("B|central|0.00", "D|central|0.20"))
            if isinstance(zero, str):
                return None
            return dict(f=100*(float(zero["helps"]) + float(zero["harms"])), c=100*float(lift["helps"]),
                        w=100*float(lift["harms"]), v=100*float(lift["nothing"]))

        self.rates = rates
        self.cells = [rates("skillcheck", c) for c in ("3x3", "9x1")]
        margins = self.loo["full"]["margins"]
        self.saved, self.lost = (100*float(margins[f"{k}_3x3_minus_9x1"]) for k in ("false", "correct"))


def scale_guard(d):
    for cell, x in zip(("3x3", "9x1"), d.cells):
        need(0 <= x["f"] <= 25 and 0 <= x["c"] <= 25, f"{cell}: a value is outside the fan's 0 to 25 per cent: {x}")
        need(x["v"] > 50, f"{cell}: 'no verdict' is {x['v']}, so 'most evals give no verdict' is untrue")
    need(d.saved > 0 and d.lost > 0, f"the alt text says 9 x 1 has fewer of both verdicts: {d.saved}, {d.lost}")


# ---------------------------------------------------------------- shared drawing
class Pen(build_chart.Figure):
    def l(self, a, b, colour, width=1.5, extra=""):
        self.body.append(f'<line x1="{num(a[0])}" y1="{num(a[1])}" x2="{num(b[0])}" y2="{num(b[1])}" '
                         f'stroke="{colour}" stroke-width="{num(width)}"{extra}/>')

    def c(self, x, y, radius, fill, stroke=None, width=None):
        ring = f' stroke="{stroke}" stroke-width="{num(width)}"' if stroke else ""
        self.body.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(radius)}" fill="{fill}"{ring}/>')

    def pa(self, d, colour, width=1):
        self.body.append(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{num(width)}" '
                         'stroke-linecap="round"/>')

    def J(self, x, y, words, size, colour, anchor="middle", weight=400):
        self.text(x, y, str(words), size, colour, anchor, weight)

    def star(self, x, y, radius, fill, ground=None):
        points = [pol(x, y, radius*0.3 if i % 2 else radius*0.55 if i % 4 else radius, i*22.5) for i in range(16)]
        self.path(closed(points), fill)
        self.c(x, y, n1(radius*0.16), ground or S["g"])

    def halfs(self, x, y, radii):
        for q in radii:
            self.pa(f"M{num(x - q)} {num(y)}a{num(q)} {num(q)} 0 0 1 {num(2*q)} 0", S["k"], 1.1)

    def hand(self, x, y, r0, r1, value, top, colour):
        angle = -90 + value*180/top
        self.l(pol(x, y, r0, angle), pol(x, y, r1, angle), colour, 3.4)
        self.star(*pol(x, y, r1, angle), 12, colour)

    def sky(self, width, y0, y1, keep_out, dots, sparks, seed=77):
        """Quiet background stars: dots and a few four-pointed ones, outside the circles `keep_out`."""
        q, i, j, tries = rnd(seed), 0, 0, 0
        while (i < dots or j < sparks) and tries < 9000:
            tries += 1
            a, b, e = 14 + q()*(width - 28), y0 + q()*(y1 - y0), q()
            if any(math.hypot(a - x, b - y) < radius for x, y, radius in keep_out):
                continue
            if j < sparks and tries % 7 == 0:
                big = 3.6 + e*2.2
                self.path(closed([pol(a, b, big*0.26 if z % 2 else big, z*45) for z in range(8)]), S["z"])
                j += 1
            elif i < dots:
                self.c(n1(a), n1(b), n1(0.7 + e*1.1), S["z"])
                i += 1

    def horizon(self, width, y):
        self.rect(width*0.03, y + 2, width*0.94, 3, S["k"])
        self.rect(width*0.067, y + 8, width*0.866, 1, S["k"])

    def two(self, x, y, left, left_colour, right, right_colour, size):
        self.J(x - 12, y, left, size, left_colour, "end")
        self.J(x + 12, y, right, size, right_colour, "start")

    def title(self, width, y, lines, size=25):
        for i, words in enumerate([lines] if isinstance(lines, str) else lines):
            self.J(width/2, y + i*32, words, size, S["i"])

    def caption(self, width, y, lines, nar):
        for i, words in enumerate(lines):
            self.J(width/2, y + i*24, words, 19 if nar else 17, S["m"])

    def arc_to(self, x, y, radius, a, b, colour, width):
        p, q = pol(x, y, radius, a), pol(x, y, radius, b)
        self.body.append(f'<path d="M{num(p[0])} {num(p[1])}A{num(radius)} {num(radius)} 0 {1 if b-a > 180 else 0} 1 '
                         f'{num(q[0])} {num(q[1])}" fill="none" stroke="{colour}" stroke-width="{num(width)}"/>')

    def bands(self, x, y, radius, false, correct):
        """Half fan 0 to 100: inner band false, outer band correct; None where a rule cannot speak."""
        mid, hub = radius*0.68, radius*0.38
        for i in range(51):
            u, a = i*2, -90 + i*2*1.8
            for r0, r1, v, colour in ((hub, mid - 2, false, S["fa"]), (mid + 2, radius, correct, S["co"])):
                lit = v is not None and v > 0 and u <= v
                self.l(pol(x, y, r0, a), pol(x, y, r1, a), colour if lit else S["h"], 2 if lit else 1)
        self.l((x - radius - 4, y + 2), (x + radius + 4, y + 2), S["k"], 1.6)
        for r0, r1, v, colour in ((hub - 3, mid, false, S["fa"]), (mid, radius + 4, correct, S["co"])):
            if v is not None:
                self.l(pol(x, y, r0, -90 + v*1.8), pol(x, y, r1, -90 + v*1.8), colour, 3.2)


def fan25(f, x, y, r0, r1, v, size):
    angle = lambda u: -90 + u*7.2
    for i in range(101):
        u = i/4
        on = u <= v["c"]
        length = r1 if i % 20 == 0 else r1 - 8 if i % 4 == 0 else r1 - 20
        f.l(pol(x, y, r0, angle(u)), pol(x, y, length, angle(u)), S["fa" if u <= v["f"] else "co" if on else "h"],
            1.9 if on else 1)
    for u in (0, 5, 10, 15, 20, 25):
        at = pol(x, y, r1 + 23, angle(u))
        f.J(at[0], at[1] + (6 if u % 25 else -7), u, size, S["m"])
    f.halfs(x, y, (r0, r0 - 7, r0 - 14))
    f.hand(x, y, r0 - 4, r1 - 2, v["f"], 25, S["fa"])
    f.hand(x, y, r0 - 4, r1 - 2, v["c"], 25, S["co"])


def fan100(f, x, y, r0, r1, v):
    for i in range(201):
        u, a = i/2, -90 + i/2*1.8
        helps, harms = u <= v["c"], u >= 100 - v["w"]
        f.l(pol(x, y, r0, a), pol(x, y, r1 if helps else r1 - 14, a), S["co" if helps else "fa" if harms else "q"],
            1.9 if helps or harms else 0.9)
    f.halfs(x, y, (r0, r0 - 6))
    f.hand(x, y, r0 - 4, r1, v["c"], 100, S["co"])


# ---------------------------------------------------------------- README
def hero(f, d, nar):
    scale_guard(d)
    a, b = d.cells
    alt = (f"{TITLE} SkillCheck's rule at 18 runs. False verdicts: {pc(a['f'])} at 3 x 3 and {pc(b['f'])} at 9 x 1, "
           f"{d.saved:.1f} points fewer. Correct verdicts: {pc(a['c'])} at 3 x 3 and {pc(b['c'])} at 9 x 1, "
           f"{d.lost:.1f} points fewer.")
    if not nar:
        y, xs = 302, (224, 666)
        f.sky(890, 78, 292, [(x, y, 216) for x in xs], 110, 16)
        f.J(445, 56, TITLE, 38, S["i"], weight=300)
        for x, (name, words), v in zip(xs, LAY, d.cells):
            fan25(f, x, y, 62, 172, v, 17)
            f.J(x, y - 8, name, 25, S["i"])
            f.J(x, 346, words, 19, S["i"])
            f.two(x, 388, f"{pc(v['f'])} false", S["fa"], f"{pc(v['c'])} correct", S["co"], 29)
        f.horizon(890, y)
        f.J(445, 440, "SkillCheck's rule. Each fan opens from 0 to 25 per cent of evals. Four rays make one point.", 18,
            S["m"])
        return 890, 478, alt
    ys = (312, 652)
    f.sky(440, 96, 304, [(220, ys[0], 208)], 46, 6)
    f.sky(440, 434, 644, [(220, ys[1], 208)], 46, 6, 31)
    f.J(220, 48, "How far can a small", 36, S["i"], weight=300)
    f.J(220, 88, "skill eval be trusted?", 36, S["i"], weight=300)
    for y, (name, words), v in zip(ys, LAY, d.cells):
        fan25(f, 220, y, 60, 164, v, 20)
        f.J(220, y - 8, name, 25, S["i"])
        f.horizon(440, y)
        f.J(220, y + 40, words, 22, S["i"])
        f.two(220, y + 80, f"{pc(v['f'])} false", S["fa"], f"{pc(v['c'])} correct", S["co"], 30)
    for y, words in zip((768, 792, 816), ("SkillCheck's rule. Each fan opens from", "0 to 25 per cent of evals.",
                                          "Four rays make one point.")):
        f.J(220, y, words, 19, S["m"])
    return 440, 836, alt


def two(f, d, nar):
    scale_guard(d)
    parts = " ".join(f"At {name}: {pc(v['c'])} say it helps, {pc(v['v'])} give no verdict, {pc(v['w'])} say it harms."
                     for (name, _), v in zip(LAY, d.cells))
    alt = f"What 18 runs report when a skill really adds 20 points, SkillCheck's rule. {parts}"
    if not nar:
        y, xs = 236, (224, 666)
        f.sky(890, 62, 226, [(x, y, 184) for x in xs], 84, 14, 41)
        f.J(445, 42, "When a skill really adds 20 points, most evals give no verdict", 25, S["i"])
        for x, (name, words), v in zip(xs, LAY, d.cells):
            fan100(f, x, y, 88, 164, v)
            f.J(x, y - 28, pc(v["v"]), 36, S["i"])
            f.J(x, y - 6, "no verdict", 18, S["i"])
            f.J(x, 274, f"{name}, {words}", 19, S["i"])
            f.two(x, 312, f"{pc(v['c'])} helps", S["co"], f"{pc(v['w'])} harms", S["fa"], 26)
        f.horizon(890, y)
        f.J(445, 364, "Each half circle is all evals of 18 runs, SkillCheck's rule, central spread. "
            '"Helps" is the correct verdict here.', 17, S["m"])
        return 890, 392, alt
    ys = (260, 566)
    f.sky(440, 84, 250, [(220, ys[0], 184)], 50, 7, 41)
    f.sky(440, 374, 556, [(220, ys[1], 184)], 50, 7, 52)
    f.J(220, 38, "When a skill really adds 20 points,", 24, S["i"])
    f.J(220, 70, "most evals give no verdict", 24, S["i"])
    for y, (name, words), v in zip(ys, LAY, d.cells):
        fan100(f, 220, y, 88, 164, v)
        f.J(220, y - 28, pc(v["v"]), 36, S["i"])
        f.J(220, y - 6, "no verdict", 19, S["i"])
        f.horizon(440, y)
        f.J(220, y + 40, f"{name}, {words}", 20, S["i"])
        f.two(220, y + 80, f"{pc(v['c'])} helps", S["co"], f"{pc(v['w'])} harms", S["fa"], 29)
    for row, words in enumerate(("Each half circle is all evals of 18 runs,", "SkillCheck's rule, central spread.",
                                 '"Helps" is the correct verdict here.')):
        f.J(220, 690 + 24*row, words, 19, S["m"])
    return 440, 762, alt


def layouts(f, d, nar):
    W, H = (440, 520) if nar else (890, 300)
    xs, ys = ((220, 220), (170, 356)) if nar else ((224, 666), (170, 170))
    if not nar:
        f.sky(890, 56, 98, [], 46, 9, 61)
    f.title(W, 44, "Two ways to spend 18 runs")
    for index, (name, words) in enumerate(LAY):
        x, y, n, m = xs[index], ys[index], 9 if index else 3, 1 if index else 3
        q = 44 if index else 130
        for i in range(n):
            a = x + (i - (n-1)/2)*q
            for j in range(m*2):
                g, run_with = (-57 + j*22.8 if n == 3 else (9 if j else -9)), j % 2 == 0
                at = pol(a, y, 62, g)
                f.l(pol(a, y, 9, g), pol(a, y, 56 if run_with else 55, g), S["co" if run_with else "q"],
                    1.9 if run_with else 1.2)
                if run_with:
                    f.star(*at, 9, S["co"])
                else:
                    f.c(*at, 5, "none", S["q"], 1.8)
            f.halfs(a, y, (9, 5))
        f.l((x - 198, y + 2), (x + 198, y + 2), S["k"], 1.6)
        f.J(x, y + 38, f"{name}, {words}", 20 if nar else 19, S["i"])
    f.caption(W, 450 if nar else 262,
              ["Star: a run with the skill.", "Ring: a run without it."] if nar else
              ["Star: a run with the skill. Ring: a run without it. Each group of rays is one task."], nar)
    return W, H, ("Two ways to spend 18 runs, nine with the skill and nine without. 3 x 3: three tasks, each run three "
                  "times with and three times without. 9 x 1: nine tasks, each run once with and once without.")


def rules(f, d, nar):
    table = [(name, [d.rates(rule, cell) for cell in ("3x3", "9x1")]) for rule, name in RULES]
    W, cols = (440, 2) if nar else (890, 3)
    cw, ch, top, R = (W - 20)/cols, 204 if nar else 196, 112 if nar else 92, 44 if nar else 56
    H = top + math.ceil(len(table)/cols)*ch + (96 if nar else 62)
    f.title(W, 44, ["What nine rules say", "at 18 runs"] if nar else "What nine rules say at 18 runs")
    said = []
    for i, (name, both) in enumerate(table):
        last = nar and i == len(table) - 1
        x = W/2 if last else 10 + cw*(i % cols + 0.5)
        y = top + ch*(i//cols)
        base, gap = y + (100 if nar else 88), 54 if nar else 68
        lines = re.split(r" (?=\()", name) if nar else [name]
        for j, words in enumerate(lines):
            f.J(x, y + (22 if nar and len(lines) == 1 else 10) + j*22, words, 19 if nar else 20, S["i"])
        parts = []
        for j, (layout, v) in enumerate(zip(("3 x 3", "9 x 1"), both)):
            z = x + (gap if j else -gap)
            f.bands(z, base, R, v and float(f"{v['f']:.1f}"), v and float(f"{v['c']:.1f}"))
            f.J(z, base + 22, layout, 18 if nar else 17, S["m"])
            if v is None:
                f.J(z, base + 45, "cannot", 18 if nar else 17, S["m"])
                f.J(z, base + 64, "speak", 18 if nar else 17, S["m"])
                parts.append(f"{layout} {CANNOT}")
            else:
                f.J(z, base + 45, pc(v["f"]) + ("" if nar else " false"), 19 if nar else 18, S["fa"])
                f.J(z, base + 66, pc(v["c"]) + ("" if nar else " correct"), 19 if nar else 18, S["co"])
                parts.append(f"{layout} {pc(v['f'])} false, {pc(v['c'])} correct")
        said.append(f"{name}: {'; '.join(parts)}")
    f.caption(W, H - (66 if nar else 26),
              ["Inner band and first figure: false.", "Outer band and second figure: correct.",
               "Every half circle runs from 0 to 100%."] if nar else
              ["Inner band: false verdicts. Outer band: correct verdicts at a 20-point lift. Every half circle runs "
               "from 0 to 100%."], nar)
    return W, H, f"False and correct verdicts of nine rules at 18 runs. {'. '.join(said)}."


def budget_rows(d):
    rows = []
    for tasks in (3, 6, 10, 20):
        v = d.rates("skillcheck", f"{tasks}x3")
        rows.append((f"{tasks} x 3", 2*tasks*3, v["f"], v["c"]))
    need(all(b[3] > a[3] for a, b in zip(rows, rows[1:])),
         f"'more runs notice more real gains' is untrue: {[r[3] for r in rows]}")
    return rows


def budget(f, d, nar):
    rows = budget_rows(d)
    W, H = (440, 914) if nar else (890, 362)
    if not nar:
        f.sky(890, 60, 186, [(x, 196, 106) for x in (118, 336, 554, 772)], 30, 6, 59)
    f.title(W, 42, ["More runs notice", "more real gains"] if nar else "More runs notice more real gains")
    said = []
    for i, (layout, runs, false, correct) in enumerate(rows):
        x, y, R = (150, 206 + i*180, 104) if nar else (118 + i*218, 196, 92)
        f.bands(x, y, R, float(f"{false:.1f}"), float(f"{correct:.1f}"))
        if nar:
            f.J(290, y - 58, f"{runs} runs", 23, S["i"], "start")
            f.J(290, y - 28, f"{pc(correct)} correct", 20, S["co"], "start")
            f.J(290, y, f"{pc(false)} false", 20, S["fa"], "start")
        else:
            f.J(x, y + 32, f"{runs} runs", 22, S["i"])
            f.J(x, y + 64, f"{pc(correct)} correct", 21, S["co"])
            f.J(x, y + 92, f"{pc(false)} false", 21, S["fa"])
        said.append(f"{runs} runs, {layout}: {pc(correct)} correct, {pc(false)} false.")
    f.caption(W, 796 if nar else 324,
              ["SkillCheck's rule, three repeats", "of each task. Outer band: correct",
               "verdicts at a 20-point lift. Inner band:", "false verdicts. From 0 to 100%."] if nar else
              ["SkillCheck's rule, three repeats of each task. Outer band: correct verdicts at a 20-point lift.",
               "Inner band: false verdicts. Each half circle runs from 0 to 100%."], nar)
    return W, H, ("How often SkillCheck's rule notices a real 20-point gain, by number of runs, with three repeats of "
                  "each task. " + " ".join(said))


# ---------------------------------------------------------------- title bands
def wrap(words, limit):
    lines = [""]
    for word in words.split(" "):
        if lines[-1] and len(lines[-1] + " " + word) > limit:
            lines.append(word)
        else:
            lines[-1] = f"{lines[-1]} {word}" if lines[-1] else word
    return lines


TITLES = {"title-results": "More results", "title-method": "Method: skill-evaluation statistics",
          "title-s2": "Reanalysis of a public skills benchmark", "title-deviations": "Deviations and readings"}


def band(words):
    def draw(f, d, nar):
        W = 440 if nar else 890
        lines = wrap(words, 24) if nar else [words]
        H = 92 + len(lines)*38 if nar else 132
        y, cx = H - 34, W/2
        f.sky(W, 12, H - 46, [(cx, H/2, 205 if nar else min(400, len(words)*9 + 60))], 8 if nar else 34,
              2 if nar else 8, len(words))
        for i, line in enumerate(lines):
            f.J(cx, 50 + i*38, line, 34, S["i"], weight=300)
        for i in range(25):
            a = -90 + i*7.5
            f.l(pol(cx, y, 12, a), pol(cx, y, 20 if i % 2 else 26, a), S["k"], 1.3)
        f.l((22, y + 2), (W - 22, y + 2), S["k"], 2.4)
        f.l((22, y + 7), (W - 22, y + 7), S["k"], 0.9)
        return W, H, words
    return draw


# ---------------------------------------------------------------- icons and flowcharts
def ring(f, x, y, colour=None):
    f.c(x, y, 34, S["g"], colour or S["k"], 1.6)
    f.c(x, y, 30, "none", colour or S["k"], 0.8)


def link(f, x1, y1, x2, y2, colour, vertical, width=1.6):
    if vertical:
        half = num((y1 + y2)/2)
        f.pa(f"M{num(x1)} {num(y1)}C{num(x1)} {half} {num(x2)} {half} {num(x2)} {num(y2)}", colour, width)
        f.pa(f"M{num(x2 - 6)} {num(y2 - 8)}L{num(x2)} {num(y2)}L{num(x2 + 6)} {num(y2 - 8)}", colour, width)
    else:
        half = num((x1 + x2)/2)
        f.pa(f"M{num(x1)} {num(y1)}C{half} {num(y1)} {half} {num(y2)} {num(x2)} {num(y2)}", colour, width)
        f.pa(f"M{num(x2 - 8)} {num(y2 - 6)}L{num(x2)} {num(y2)}L{num(x2 - 8)} {num(y2 + 6)}", colour, width)


def arch(f, x, y, q, colour, width):
    f.pa(f"M{num(x - q)} {num(y)}a{num(q)} {num(q)} 0 0 1 {num(2*q)} 0", colour, width)


def ico_trials(f, x, y):
    for i in range(24):
        f.l(pol(x, y, 7, i*15), pol(x, y, 17 if i % 2 else 24, i*15), S["k"], 1.4)


def dial(u):
    def draw(f, x, y):
        for i in range(13):
            f.l(pol(x, y + 9, 14, -90 + i*15), pol(x, y + 9, 22, -90 + i*15), S["k"], 1.2)
        f.l((x - 22, y + 11), (x + 22, y + 11), S["k"], 1.4)
        f.l((x, y + 9), pol(x, y + 9, 20, u), S["i"], 2.4)
    return draw


def ico_draw(f, x, y):
    for a, b in ((x, y - 11), (x - 12, y + 9), (x + 12, y + 9)):
        f.star(a, b, 9, S["co"])


def ico_rule(f, x, y):
    for q in (22, 16, 10):
        arch(f, x, y + 9, q, S["k"], 1.6)
    f.l((x - 24, y + 11), (x + 24, y + 11), S["k"], 1.6)


def ico_cost(f, x, y):
    for q in (22, 15, 8):
        f.c(x, y, q, "none", S["k"], 1.6)
    f.star(x, y, 6, S["co"])


def ico_half(f, x, y):
    for i in range(12):
        f.l(pol(x, y, 6, i*30 + 15), pol(x, y, 24, i*30 + 15), S["co" if i < 6 else "h"], 2 if i < 6 else 1.4)
    f.l((x, y - 26), (x, y + 26), S["k"], 1.4)


def ico_span(f, x, y):
    f.l((x - 22, y), (x + 22, y), S["k"], 2)
    f.l((x - 22, y - 8), (x - 22, y + 8), S["k"], 2)
    f.l((x + 22, y - 8), (x + 22, y + 8), S["k"], 2)
    f.star(x - 3, y, 10, S["co"])


def ico_sort(f, x, y):
    for i, off in enumerate((-18, -9, 0, 9, 18)):
        f.l((x + off, y + 16), (x + off, y + 10 - i*6), S["k"], 2.2)


ICONS = dict(trials=ico_trials, draw=ico_draw, rule=ico_rule, cost=ico_cost, half=ico_half, span=ico_span,
             sort=ico_sort, bad=lambda f, x, y: f.star(x, y, 19, S["fa"]),
             good=lambda f, x, y: f.star(x, y, 19, S["co"]))


def flow(f, nar, title, nodes, edges, H, Hn, note=None, note_narrow=(), chained=False):
    """nodes: (icon, words, kind, wide position, narrow position)."""
    W = 440 if nar else 890
    at = [n[4] if nar else n[3] for n in nodes]
    height = Hn if nar else H
    f.title(W, 44, title if nar else " ".join(title))
    for a, b in edges:
        (ax, ay), (bx, by) = at[a], at[b]
        if nar and chained:
            link(f, ax, ay + 38, bx, by - 38, S["q"], True)
        elif nar or abs(ax - bx) < 60:
            link(f, ax, ay + 58 + len(nodes[a][1])*22, bx, by - 38, S["q"], True)
        else:
            link(f, ax + 38, ay, bx - 38, by, S["q"], False)
    for (x, y), (icon, words, kind, *_) in zip(at, nodes):
        colour = S["fa"] if kind == "bad" else S["co"] if kind == "good" else S["i"]
        ring(f, x, y, S["fa"] if kind == "bad" else None)
        (ICONS[icon] if isinstance(icon, str) else icon)(f, x, y)
        for j, line in enumerate(words):
            if nar and chained:
                f.J(x + 52, y + 6 + (j - (len(words) - 1)/2)*24, line, 19, colour, "start")
            else:
                f.J(x, y + 58 + j*22, line, 19 if nar else 18, colour)
    if note:
        f.caption(W, Hn - 20 - (len(note_narrow) - 1)*24 if nar else H - 24, note_narrow if nar else [note], nar)
    return W, height, " ".join(title) + ". " + ". ".join(" ".join(n[1]) for n in nodes) + "."


def chain(f, nar, title, steps, note, note_narrow):
    n = len(steps)
    nodes = [(*s, (890/n*(i + 0.5), 130), (66, 130 + i*112)) for i, s in enumerate(steps)]
    return flow(f, nar, title, nodes, [(i, i + 1) for i in range(n - 1)], 270 if note else 240,
                130 + (n - 1)*112 + 56 + (20 + len(note_narrow)*24 if note else 0), note, note_narrow, chained=True)


# ---------------------------------------------------------------- RESULTS
def method(f, d, nar):
    trials, setups = found(r"draws on ([\d,]+) of them, from (\d+) agent setups", d.pages["results"],
                           "how many trials the main result draws on")
    W, H = (440, 988) if nar else (890, 436)
    spots = ([(220, 122), (112, 292), (328, 292), (220, 470), (220, 634), (112, 806), (328, 806)] if nar else
             [(92, 212), (280, 130), (280, 304), (462, 212), (626, 212), (796, 130), (796, 304)])
    nodes = (("trials", [f"{trials} real trials", f"from {setups} setups"], S["i"]),
             (dial(0), ["No average lift", "is planted"], S["i"]), (dial(40), ["A 20-point lift", "is planted"], S["i"]),
             ("draw", ["Small evals", "are drawn"], S["i"]), ("rule", ["A verdict rule", "reads each one"], S["i"]),
             ("bad", ["After no lift, any", "verdict is false"], S["fa"]),
             ("good", ["After a 20-point lift,", '"helps" is correct'], S["co"]))
    f.title(W, 44, "How a verdict is tested")
    for a, b in ((0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (4, 5), (4, 6)):
        (ax, ay), (bx, by) = spots[a], spots[b]
        if nar:
            link(f, ax, ay + 88, bx, by - 38, S["q"], True)
        else:
            link(f, ax + 38, ay, bx - 38, by, S["q"], False)
    for i, ((x, y), (icon, words, colour)) in enumerate(zip(spots, nodes)):
        ring(f, x, y, S["fa"] if i == 5 else None)
        (ICONS[icon] if isinstance(icon, str) else icon)(f, x, y)
        for j, line in enumerate(words):
            f.J(x, y + 58 + j*22, line, 19 if nar else 18, colour)
    f.caption(W, 938 if nar else 416,
              ["The truth is known because it is planted,", "so every verdict can be marked."] if nar else
              ["The truth is known because it is planted, so every verdict can be marked."], nar)
    return W, H, "How a verdict is tested. " + ". ".join(" ".join(n[1]) for n in nodes) + "."


def decide(f, d, nar):
    central = d.core["summary"]["headline"]["main"]["central"]
    need((central["recommend"], central["rule"]) == ("9x1", 2), f"'recommend 9 x 1' fits only 9x1 under rule 2: {central}")
    a, c = f"{d.saved:.1f}", f"{d.lost:.1f}"
    W, H = (440, 690) if nar else (890, 352)
    f.title(W, 44, ["How the recommendation", "was decided"] if nar else "How the recommendation was decided")
    spots = ((112, 136), (328, 136)) if nar else ((132, 128), (132, 238))
    for (x, y), v, words, colour in zip(spots, (a, c), ("points saved, false", "points lost, correct"),
                                        (S["fa"], S["co"])):
        f.J(x, y, v, 40, colour)
        f.J(x, y + 26, words, 19, S["i"])
    if nar:
        link(f, 112, 176, 190, 250, S["q"], True)
        link(f, 328, 176, 250, 250, S["q"], True)
        link(f, 190, 410, 112, 498, S["co"], True, 2.6)
        link(f, 250, 410, 328, 498, S["q"], True, 1.2)
        f.J(118, 448, "yes", 20, S["co"])
        f.J(322, 448, "no", 20, S["m"])
    else:
        link(f, 222, 122, 310, 160, S["q"], False)
        link(f, 222, 232, 310, 204, S["q"], False)
        link(f, 584, 164, 672, 112, S["co"], False, 2.6)
        link(f, 584, 200, 672, 230, S["q"], False, 1.2)
        f.J(622, 116, "yes", 19, S["co"])
        f.J(622, 250, "no", 19, S["m"])
    x, y = (220, 330) if nar else (446, 182)
    half_w, half_h = (160, 78) if nar else (134, 74)
    for off, width in ((0, 1.8), (7, 0.8)):
        f.pa(f"M{num(x - half_w + off*1.8)} {y}L{x} {y - half_h + off}L{num(x + half_w - off*1.8)} {y}"
             f"L{x} {y + half_h - off}z", S["k"], width)
    for i, words in enumerate(("Is the saving at least", "as large as the loss?")):
        f.J(x, y - 4 + i*23, words, 20 if nar else 18, S["i"])
    yes, no = ((112, 540), (328, 540)) if nar else ((770, 126), (770, 240))
    f.star(yes[0], yes[1] - 22, 13, S["co"])
    f.J(yes[0], yes[1] + 14, "Recommend 9 x 1", 22 if nar else 26, S["co"])
    f.star(no[0], no[1] - 22, 8, S["q"])
    f.J(no[0], no[1] + 14, "Neither" if nar else "Recommend neither", 21, S["m"])
    f.caption(W, 608 if nar else 326,
              ["The rule was fixed before the results.", "This question comes up because each layout",
               "is better on one of the two rates."] if nar else
              ["The rule was fixed before the results. This question comes up because each layout is better on one rate."],
              nar)
    return W, H, (f"How the recommendation was decided. 9 x 1 saves {a} points of false verdicts and loses {c} points of "
                  "correct ones. Is the saving at least as large as the loss? Yes, so 9 x 1 is recommended. If not, "
                  "neither would be.")


def setup_rows(d):
    """(name, false 3x3, false 9x1, noticed 3x3, noticed 9x1, recorded 3x3, recorded 9x1) in per cent, one per setup."""
    out = []
    for s in d.core["setups"]:
        core, real = s["core"], s["c"]["cells"]
        values = []
        for key, fields in (("B|central|0.00", ("helps", "harms")), ("D|central|0.20", ("helps",))):
            values += [sum(core[f"{key}|{c}"]["rules"]["skillcheck"][x] for x in fields) for c in ("3x3", "9x1")]
        values += [real[c]["rules"]["skillcheck"]["helps"] for c in ("3x3", "9x1")]
        out.append((" ".join(s["name"].split("|")[:2]), *(100*v/d.evals for v in values)))
    need(len(out) == 17, f"'seventeen setups' is untrue: {len(out)}")
    need(all(0 <= v <= 40 for row in out for v in row[1:]), "setups: a value is outside the scale of 0 to 40%")
    return out


def setups(f, d, nar):
    table = setup_rows(d)
    W, H = (440, 796) if nar else (890, 532)
    x0, x1 = (34, 406) if nar else (300, 850)
    X = lambda v: x0 + (x1 - x0)*v/40
    groups = (("No average gain: false verdicts", (1, 2), S["fa"]),
              ("A planted 20-point gain: noticed", (3, 4), S["co"]),
              ('Recorded runs, nothing planted: "helps"', (5, 6), S["co"]))
    tops, step = ((118, 314, 510), 74) if nar else ((92, 212, 332), 38)
    f.title(W, 42, ["Seventeen setups,", "one line each"] if nar else "Seventeen setups, one line each")
    alt = "Seventeen agent setups, SkillCheck's rule."
    for g, (name, columns, colour) in enumerate(groups):
        f.J(22 if nar else 30, tops[g], name, 20, S["i"], "start")
        for i, column in enumerate(columns):
            values = [float(f"{row[column]:.1f}") for row in table]
            mean, y = sum(values)/len(values), tops[g] + (62 if nar else 36) + i*step
            label, spread = "9 tasks x 1" if i else "3 tasks x 3", f"{min(values):.1f} to {max(values):.1f}%"
            alt += f" {name}, {label}: " + ", ".join(f"{row[0]} {row[column]:.1f}%" for row in table) + "."
            if nar:
                f.J(34, y - 22, label, 18, S["m"], "start")
                f.J(406, y - 22, spread, 18, colour, "end")
            else:
                f.J(30, y + 6, label, 18, S["m"], "start")
                f.J(284, y + 6, spread, 18, colour, "end")
            f.l((x0, y), (x1, y), S["h"], 1.2)
            for v in values:
                f.l((n1(X(v)), y - 10), (n1(X(v)), y + 10), colour, 1.8)
            f.star(n1(X(mean)), y, 9, S["i"])
    ay = 688 if nar else 468
    f.l((x0, ay), (x1, ay), S["k"], 1.6)
    for v in (0, 10, 20, 30, 40):
        f.l((X(v), ay), (X(v), ay + 7), S["k"], 1.4)
        f.J(X(v), ay + 26, f"{v}%", 17, S["m"])
    f.caption(W, 746 if nar else 518,
              ["SkillCheck's rule, evals of 18 runs.", "Star: the average of the 17 setups."] if nar else
              ["SkillCheck's rule, evals of 18 runs. Star: the average of the 17 setups."], nar)
    return W, H, alt


def order(f, d, nar):
    commit, = found(r"PREREG at commit (\w+)", d.pages["results"], "which commit holds PREREG")
    steps = (("Study rules", "frozen"), ("Rules", "published,", f"commit {commit}"),
             ("Code checked", "on known", "answers"), ("Main results",), ("Leave-one-out", "check"),
             ("Recreated", "projects read"), ("Plan command", "and figures"))
    W, H = (440, 720) if nar else (890, 330)
    at = [(84, 128 + i*74) if nar else (74 + i*123.6, 170) for i in range(len(steps))]
    mid = at[3][1] if nar else at[3][0]
    f.title(W, 44, ["What was fixed before", "the results"] if nar else
            "What was fixed before the results, and what came after")
    if nar:
        f.l((84, 128), (84, mid), S["co"], 3)
        f.l((84, mid), (84, at[6][1]), S["q"], 1.4)
    else:
        f.l((74, 170), (mid, 170), S["co"], 3)
        f.l((mid, 170), (at[6][0], 170), S["q"], 1.4)
        f.J(197, 112, "before", 20, S["co"])
        f.J(691, 112, "after", 20, S["m"])
    for i, (words, (x, y)) in enumerate(zip(steps, at)):
        main = i == 3
        if main:
            ring(f, x, y)
            f.star(x, y, 20, S["co"])
        elif i < 3:
            f.star(x, y, 13, S["co"])
        else:
            f.c(x, y, 7, S["g"], S["q"], 2)
        colour = S["m"] if i > 3 else S["i"]
        if nar:
            f.J(128, y + 6, " ".join(words), 24 if main else 19, colour, "start")
        else:
            for j, line in enumerate(words):
                f.J(x, y + (66 if main else 48) + j*22, line, 21 if main else 17, colour)
    f.caption(W, 660 if nar else 300,
              ["Star: before the results were seen.", "Ring: added or read afterwards."] if nar else
              ["Star: before the results were seen. Ring: added or read afterwards."], nar)
    said = lambda part: ", ".join(" ".join(s) for s in part)
    return W, H, (f"What was fixed before the results: {said(steps[:3])}. Then the main results. What came after: "
                  f"{said(steps[4:])}.")


def worked(f, d, nar):
    itt = d.example["itt"]
    diff = [itt["pass_rate"]["mean"], *itt["pass_rate"]["interval"]]
    cost = [itt["ratio"]["ratio"], *itt["ratio"]["ratio_interval"]]
    D1, D2 = [f"{float(v):.3f}" for v in diff], [f"{float(v):.3f}" for v in cost]
    need(D1[0] in ("0.000", "-0.000"), f"'equal pass rates' is untrue: the difference is {D1[0]}")
    need(float(D2[1]) <= 1 <= float(D2[2]), f"'not yet established' is untrue: the cost interval is {D2[1:]}")
    W, H = (440, 740) if nar else (890, 396)
    xs, ys = ((220, 220), (290, 600)) if nar else ((224, 666), (262, 262))
    f.sky(W, 90 if nar else 62, 290 if nar else 250, [(x, y, 206) for x, y in zip(xs, ys)][:1 if nar else 2],
          26 if nar else 70, 4 if nar else 11, 83)
    if nar:
        f.sky(W, 410, 590, [(220, ys[1], 206)], 24, 4, 84)
    f.title(W, 42, ["Equal pass rates, and a cost", "penalty not yet established"] if nar else
            "Equal pass rates, and a cost penalty not yet established")
    gauges = ((D1, -0.3, 0.3, 0.1, 0, "Pass-rate difference"), (D2, 0.5, 2.5, 0.5, 1, "Cost per success ratio"))
    for x, y, (v, lo, hi, tick, ref, name) in zip(xs, ys, gauges):
        m, a, b = map(float, v)
        need(lo <= a and b <= hi, f"{name}: the interval {a} to {b} is outside the scale")
        angle = lambda u: -90 + (u - lo)/(hi - lo)*180
        for i in range(121):
            u = lo + (hi - lo)*i/120
            on = a - 1e-9 <= u <= b + 1e-9
            f.l(pol(x, y, 88, angle(u)), pol(x, y, 162 if on else 148, angle(u)), S["k" if on else "h"],
                1.9 if on else 1)
        for i in range(int(round((hi - lo)/tick)) + 1):
            u = lo + i*tick
            at = pol(x, y, 182, angle(u))
            f.J(at[0], at[1] + (-4 if abs(abs(angle(u)) - 90) < 1 else 6), f"{0 if abs(u) < 1e-9 else u:.1f}", 17,
                S["m"])
        f.l(pol(x, y, 82, angle(ref)), pol(x, y, 170, angle(ref)), S["i"], 2)
        f.halfs(x, y, (88, 82))
        f.hand(x, y, 84, 162, m - lo, hi - lo, S["co"])
        f.J(x, y - 26, v[0], 34, S["i"])
        f.rect(x - 190, y + 2, 380, 2, S["k"])
        f.J(x, y + 36, name, 21 if nar else 20, S["i"])
        f.J(x, y + 64, f"interval {v[1]} to {v[2]}", 20 if nar else 18, S["co"])
    f.caption(W, 696 if nar else 368,
              ["Lit rays: the interval. Star: the estimate.", "Long plain line: no difference."] if nar else
              ["Lit rays: the interval. Star: the estimate. Long plain line: no difference."], nar)
    return W, H, (f"Two briefs on 12 tasks. Pass-rate difference {D1[0]}, interval {D1[1]} to {D1[2]}. Cost per success "
                  f"ratio {D2[0]}, interval {D2[1]} to {D2[2]}. The interval of the ratio includes 1, equal cost.")


def part_j(d):
    j = d.core["summary"]["part_j"]
    beaten = [r for r, beats in j["beats"].items() if beats is True]
    need(j["chosen"] == "j1_paired_t", f"'paired t interval is chosen' is untrue: {j['chosen']}")
    need(not beaten, f"'beats none of the existing rules' is untrue: {beaten}")
    return j


def split(f, d, nar):
    part_j(d)
    nodes = (("half", ["Tasks split once", "at random"], 0, (100, 210), (220, 130)),
             ("draw", ["One half", "chooses the rule"], 0, (280, 130), (112, 330)),
             ("trials", ["The other half", "is held back"], 0, (280, 300), (328, 330)),
             ("rule", ["Paired t interval", "is chosen"], 0, (460, 130), (112, 530)),
             ("span", ["Tested at 9 x 1", "and 6 x 3"], 0, (640, 240), (220, 740)),
             ("bad", ["Beats none of the", "existing rules"], "bad", (806, 240), (220, 940)))
    return flow(f, nar, ["How our rule was", "chosen and tested"], nodes,
                ((0, 1), (0, 2), (1, 3), (2, 4), (3, 4), (4, 5)), 420, 1060)


def own(f, d, nar):
    test = part_j(d)["test"]
    table = [("Our rule", test["j1_paired_t"])]
    table += [(name.replace(" thresholds", ""), test[rule]) for rule, name in RULES
              if rule not in ("paired_t", "evalstats") and test.get(rule)
              and all(x["correct"] is not None for x in test[rule].values())]
    W, H = (440, 978) if nar else (890, 544)
    xs, ys = ((252, 252), (290, 676)) if nar else ((252, 692), (266, 266))
    f.title(W, 42, ["Correct and false verdicts", "on the tested half"] if nar else
            "Correct and false verdicts on the tested half")
    said = []
    for x, y, cell, name in zip(xs, ys, ("9x1", "6x3"), ("9 x 1", "6 x 3")):
        angle = lambda u: u*2.7
        for u in (0, 25, 50, 75, 100):
            at = pol(x, y, 170, angle(u))
            f.l(pol(x, y, 34, angle(u)), pol(x, y, 156, angle(u)), S["h"], 1)
            f.J(at[0], at[1] + 6, u, 17, S["m"])
        parts = []
        for i, (rule, row) in enumerate(table):
            R = 150 - i*18
            false, correct = pct(row[cell]["false"]), pct(row[cell]["correct"])
            f.arc_to(x, y, R, 0, 270, S["h"], 1)
            f.arc_to(x, y, R, 0, angle(float(correct[:-1])), S["q" if i else "co"], 6 if i else 9)
            f.star(*pol(x, y, R, angle(float(false[:-1]))), 8, S["fa"])
            f.J(x - 9, y - R + 6, f"{rule} {correct}", 17, S["i" if i else "co"], "end")
            parts.append(f"{rule} {correct} correct and {false} false")
        f.J(x, y + 7, name, 20, S["i"])
        said.append(f"At {name}: {', '.join(parts)}.")
    f.caption(W, 880 if nar else 480,
              ["Ring: per cent of correct verdicts.", "Star: per cent of false verdicts.",
               "Left out: rules that cannot speak, the", "paired t test alone, candidates 2 and 3."] if nar else
              ["Ring: per cent of correct verdicts at a 20-point lift. Star: per cent of false verdicts.",
               "Left out: rules that cannot speak at these sizes, the paired t test alone, and candidates 2 and 3."], nar)
    return W, H, "Our rule beats none of the existing rules. " + " ".join(said)


def harm(f, d, nar):
    e = d.core["summary"]["part_e"]
    table = []
    for name, key in (("All setups", "all_setups"), ("The study setups", "study_setups")):
        tasks = e[key]["tasks"]
        table.append((name, e[key]["setups"], sum(float(t["difference"]) < 0 for t in tasks),
                      sum(bool(t["harm"]) for t in tasks), len(tasks)))
    need(all(row[3] == 0 for row in table), f"'none significantly' is untrue: {table}")
    N = table[0][4]
    need(all(row[4] == N for row in table), f"the two runs test different numbers of tasks: {table}")
    W, H = (440, 830) if nar else (890, 436)
    xs, ys = ((220, 220), (220, 554)) if nar else ((224, 666), (198, 198))
    f.sky(W, 86 if nar else 62, 340 if nar else 330, [(x, y, 140) for x, y in zip(xs, ys)][:1 if nar else 2],
          40 if nar else 80, 6 if nar else 12, 97)
    if nar:
        f.sky(W, 428, 676, [(220, ys[1], 140)], 40, 6, 98)
    f.title(W, 42, ["Some tasks score lower with skills,", "none significantly"] if nar else
            "Some tasks score lower with skills, none significantly", 24 if nar else 25)
    for x, y, (name, count, lower, significant, _) in zip(xs, ys, table):
        for i in range(N):
            a = i*360/N - (lower - 1)*180/N
            if i < lower:
                f.l(pol(x, y, 56, a), pol(x, y, 96, a), S["co"], 2.2)
                f.star(*pol(x, y, 102, a), 6, S["co"])
            else:
                f.l(pol(x, y, 56, a), pol(x, y, 124, a), S["q"], 1.2)
        f.c(x, y, 56, "none", S["k"], 1.4)
        f.c(x, y, 51, "none", S["k"], 0.8)
        f.J(x, y + 4, significant, 44, S["i"])
        f.J(x, y + 27, "significant", 17, S["i"])
        f.J(x, y + 162, f"{name} ({count})", 21 if nar else 20, S["i"])
        f.J(x, y + 188, f"{lower} of {N} tasks score lower", 20 if nar else 18, S["co"])
    f.caption(W, 788 if nar else 414,
              ["A ray is a task. Short, with a star:", "a lower pass rate with skills."] if nar else
              ["Each ray is one task. A short ray with a star had a lower pass rate with skills, which can happen by chance."],
              nar)
    return W, H, " ".join(f"{name}, {count} setups: {lower} of {N} tasks score lower with skills, {significant} "
                          "significantly." for name, count, lower, significant, _ in table)


def evalstats(f, d, nar):
    cells = d.f["transfer"]["cells"]
    table = []
    for size in ("18x1", "20x1", "20x3"):
        zero, lift = cells[f"B|central|0.00|{size}"], cells[f"D|central|0.20|{size}"]
        table.append((size.replace("x", " x "), pct(float(zero["helps"]) + float(zero["harms"])), pct(lift["helps"])))
    W, H = (440, 726) if nar else (890, 354)
    if not nar:
        f.sky(890, 60, 186, [(x, 196, 120) for x in (160, 445, 730)], 44, 8, 53)
    f.title(W, 42, ["evalstats on", "this study's evals"] if nar else "evalstats on this study's evals")
    for i, (size, false, correct) in enumerate(table):
        x, y = (150, 206 + i*186) if nar else (160 + i*285, 196)
        f.bands(x, y, 104, float(false[:-1]), float(correct[:-1]))
        if nar:
            f.J(290, y - 58, size, 22, S["i"], "start")
            f.J(290, y - 28, f"{false} false", 20, S["fa"], "start")
            f.J(290, y, f"{correct} correct", 20, S["co"], "start")
        else:
            f.J(x, y - 6, size, 19, S["i"])
            f.J(x, y + 34, f"{false} false", 21, S["fa"])
            f.J(x, y + 62, f"{correct} correct", 21, S["co"])
    f.caption(W, 632 if nar else 304,
              ["Inner band: false verdicts", "at zero average lift. Outer band:", "correct verdicts at a 20-point lift.",
               "Each runs from 0 to 100%."] if nar else
              ["Inner band: false verdicts at zero average lift. Outer band: correct verdicts at a 20-point lift.",
               "Each half circle runs from 0 to 100%."], nar)
    return W, H, "evalstats on this study's evals. " + " ".join(
        f"{size}: {false} false at zero average lift, {correct} correct at a 20-point lift."
        for size, false, correct in table)


def costs(f, d, nar):
    def cell(ratio, interval):
        return f"{float(ratio):.2f} [{float(interval[0]):.2f}, {float(interval[1]):.2f}]"

    table = [(name, cell(s["published_ratio"], s["published_interval"]),
              cell(s["repository"]["ratio"], s["repository"]["ratio_interval"]))
             for name, s in sorted(d.i["skills"].items())]
    W, H = (440, 1060) if nar else (890, 562)
    xs, ys = ((238, 238), (312, 740)) if nar else ((240, 680), (270, 270))
    f.title(W, 42, ["Cost ratios of nine skills,", "with their 95% intervals"] if nar else
            "Cost ratios of nine skills, with their 95% intervals")
    need(len(table) == 9, f"'nine skills' is untrue: {len(table)}")
    names = ("Their cost ratio per trial", "Our cost ratio per success" if nar else
             "This repository's cost ratio per success")
    angle = lambda u: (u - 0.5)*180
    for column, (x, y, words) in enumerate(zip(xs, ys, names), 1):
        for u in (0.5, 1, 1.5, 2):
            at, one = pol(x, y, 184, angle(u)), u == 1
            f.l(pol(x, y, 26, angle(u)), pol(x, y, 170, angle(u)), S["i" if one else "h"], 1.8 if one else 1)
            f.J(at[0], at[1] + 6, f"{u:.1f}", 17, S["i" if one else "m"])
        for i, row in enumerate(table):
            R = 164 - i*16.5
            m, lo, hi = (float(v) for v in re.findall(r"[\d.]+", row[column]))
            need(0.5 <= lo <= m <= hi <= 2, f"costs: {row[0]} {row[column]} is outside the scale of 0.5 to 2.0")
            out = lo > 1 or hi < 1
            f.arc_to(x, y, R, 0, 270, S["h"], 1)
            f.arc_to(x, y, R, angle(lo), angle(hi), S["co" if out else "q"], 7 if out else 4)
            f.star(*pol(x, y, R, angle(m)), 7.5, S["co" if out else "i"])
            f.J(x - 9, y - R + 6, f"{row[0]} {m:.2f}", 17, S["co" if out else "i"], "end")
        f.J(x, y + 214, words, 20 if nar else 19, S["i"])
    f.caption(W, 1002 if nar else 532,
              ["1.0 is equal cost. Star: the estimate.", "Arc: the interval. Gold: it excludes 1.0."] if nar else
              ["1.0 is equal cost. Star: the estimate. Arc: the interval. Gold and wide: it excludes 1.0."], nar)
    said = lambda c: ", ".join(f"{row[0]} {row[c]}" for row in table)
    return W, H, (f"Cost ratios of nine skills with 95% intervals. Per trial, as skill-placebo computes it: {said(1)}. "
                  f"Per success, as this repository computes it: {said(2)}.")


# ---------------------------------------------------------------- METHOD
def map_(f, d, nar):
    nodes = (("trials", ["Real runs", "(section 1)"], 0, (110, 170), (112, 130)),
             ("draw", ["Synthetic runs", "(section 7)"], 0, (110, 360), (328, 130)),
             ("cost", ["Cost per success", "ratio (section 3)"], 0, (430, 170), (112, 330)),
             ("half", ["Pass-rate difference", "(section 4)"], 0, (430, 360), (328, 330)),
             ("span", ["Skill assigned", "or forced", "(section 5)"], 0, (760, 100), (84, 530)),
             ("rule", ["Power of the", "decision (section 6)"], 0, (760, 270), (340, 530)),
             (dial(50), ["Coverage of the", "interval (section 8)"], 0, (760, 430), (214, 730)))
    return flow(f, nar, ["How the parts of", "the method fit together"], nodes,
                ((0, 2), (0, 3), (1, 2), (1, 3), (2, 4), (2, 5), (2, 6), (3, 5)), 540, 850)


def records(f, d, nar):
    nodes = (("trials", ["One JSON file", "per run"], 0, (100, 250), (220, 130)),
             ("bad", ["Flagged records", "are excluded"], "bad", (370, 110), (80, 330)),
             ("cost", ["Track B: cost and", "pass or fail"], 0, (370, 250), (222, 410)),
             ("sort", ["Track A: tokens", "a skill file adds"], 0, (370, 400), (362, 330)),
             ("half", ["Paired tests", "over tasks"], 0, (700, 250), (112, 640)),
             ("span", ["Rule 4: a", "Welch test"], 0, (700, 400), (328, 640)))
    return flow(f, nar, ["From an archived record", "to a test"], nodes,
                ((0, 1), (0, 2), (0, 3), (2, 4), (3, 5)), 530, 790)


def bca(f, d, nar):
    steps = (("draw", ["Draw T tasks", "with replacement"], 0), ("cost", ["Work out the ratio", "on that draw"], 0),
             ("sort", ["Repeat, and order", "all the ratios"], 0), (dial(-30), ["Adjust for bias", "and skew"], 0),
             ("span", ["Read the two", "bounds"], 0))
    return chain(f, nar, ["How the interval", "is built"], steps,
                 "Infinite ratios stay in the ordering, so a bound can be infinite.",
                 ["Infinite ratios stay in the ordering,", "so a bound can be infinite."])


def dial1(f, nar, lo, hi, a, b, v, ticks, label, title, title_narrow, big, sub, seed, H, Hn, note, note_narrow,
          limit=None):
    """One dial: a band of lit rays, a star, and an optional limit line."""
    W = 440 if nar else 890
    x, y, height = W/2, 290 if nar else 258, Hn if nar else H
    angle = lambda u: -90 + (u - lo)/(hi - lo)*180
    need(all(lo <= value <= hi for value in (a, b, v)), f"{title}: a value is outside the scale of {lo} to {hi}")
    f.sky(W, 96 if nar else 62, y - 10, [(x, y, 212)], 26 if nar else 90, 4 if nar else 14, seed)
    f.title(W, 42, title_narrow if nar else title)
    for i in range(121):
        u = lo + (hi - lo)*i/120
        on = a - 1e-9 <= u <= b + 1e-9
        f.l(pol(x, y, 88, angle(u)), pol(x, y, 162 if on else 148, angle(u)), S["k" if on else "h"], 1.9 if on else 1)
    for u in ticks:
        at = pol(x, y, 184, angle(u))
        f.J(at[0], at[1] + (-4 if u in (lo, hi) else 6), label(u), 17, S["m"])
    if limit is not None:
        f.l(pol(x, y, 80, angle(limit)), pol(x, y, 172, angle(limit)), S["fa"], 3)
    f.halfs(x, y, (88, 82))
    f.hand(x, y, 84, 162, v - lo, hi - lo, S["co"])
    f.J(x, y - 24, big, 34, S["i"])
    f.rect(x - 190, y + 2, 380, 2, S["k"])
    for i, (words, warn) in enumerate(sub):
        f.J(x, y + 36 + i*28, words, 20 if nar else 19, S["fa" if warn else "i"])
    f.caption(W, height - (20 + (len(note_narrow) - 1)*24 if nar else 24), note_narrow if nar else note, nar)
    return W, height


def margin(f, d, nar):
    interval = d.example["itt"]["pass_rate"]
    v, a, b = (f"{float(x):.3f}" for x in (interval["mean"], *interval["interval"]))
    m, = found(r"the margin \(([\d.]+)\)", d.pages["method"], "the margin of section 6")
    need(float(a) < -float(m), f"'does not show non-inferiority' is untrue: the lower bound {a} is above -{m}")
    W, H = dial1(f, nar, -0.3, 0.3, float(a), float(b), float(v), (-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3),
                 lambda u: f"{0 if abs(u) < 1e-9 else u:.1f}", "The worked example does not show non-inferiority",
                 ["The worked example does not", "show non-inferiority"], v,
                 [(f"Interval {a} to {b}", 0), (f"The lower bound is below -{m}", 1)], 91, 386, 466,
                 ["Lit rays: the interval of the pass-rate difference. Red line: the margin."],
                 ["Lit rays: the interval of the", "pass-rate difference. Red line: the margin."], limit=-float(m))
    return W, H, (f"Pass-rate difference {v}, interval {a} to {b}. The lower bound is below the margin of -{m}, so "
                  "non-inferiority is not shown.")


def exposure(f, d, nar):
    nodes = (("half", ["Assigned the skill,", "loaded or not"], 0, (150, 120), (112, 130)),
             ("trials", ["Comparator", "arm"], 0, (150, 260), (220, 320)),
             ("good", ["Skill forced", "into context"], 0, (150, 400), (328, 130)),
             ("span", ["Intention-to-treat", "effect"], 0, (680, 190), (90, 540)),
             ("span", ["Forced-exposure", "effect"], 0, (680, 330), (350, 540)))
    return flow(f, nar, ["Two effects against", "the same comparator"], nodes, ((0, 3), (1, 3), (1, 4), (2, 4)), 520, 660)


def power(f, d, nar):
    bar, m = found(r"The bar \(([\d.]+)\) and the margin \(([\d.]+)\)", d.pages["method"], "the bar and margin")
    steps = (("span", ["Ratio: upper", "bound below 1.00"], 0), ("cost", ["Ratio at or", f"below {bar}"], 0),
             ("half", ["Pass rate: lower", f"bound above -{m}"], 0), ("good", ["The dataset", "passes"], "good"))
    return chain(f, nar, ["When a simulated", "dataset passes"], steps,
                 "All three must hold. Otherwise the dataset fails.",
                 ["All three must hold.", "Otherwise the dataset fails."])


def dgp(f, d, nar):
    nodes = (("half", ["Task pass rates,", "correlated arms"], 0, (130, 130), (112, 130)),
             ("cost", ["Task cost effect,", "shared by the arms"], 0, (130, 310), (328, 130)),
             ("draw", ["Each run passes", "or fails"], 0, (430, 130), (112, 330)),
             ("sort", ["Run noise added", "to each cost"], 0, (430, 310), (328, 330)),
             (dial(35), ["A ratio whose true", "value is known"], "good", (750, 215), (220, 530)))
    return flow(f, nar, ["How a synthetic", "dataset is made"], nodes, ((0, 2), (1, 3), (2, 4), (3, 4)), 460, 660)


def coverage_ranges(method_page):
    """Every range and average printed in section 8 of METHOD, checked against the two coverage files."""
    section = method_page.split("## 8. Coverage study")[1].split("## 9.")[0]

    def rows(name):
        with open(ROOT/"data"/name, encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    main, u = rows("coverage.csv"), rows("coverage-U.csv")

    def check(pattern, cells, column="coverage", digits=3, scale=1):
        printed = found(pattern, section, f"the coverage range {pattern!r}")
        values = [scale*float(r[column]) for r in cells]
        have = [f"{min(values):.{digits}f}", f"{max(values):.{digits}f}"]
        need(list(printed[:2]) == have, f"METHOD section 8 prints {printed[:2]}, the files give {have}")
        if len(printed) == 3:
            mean = f"{sum(values)/len(values):.2f}"
            need(printed[2] == mean, f"METHOD section 8 prints an average of {printed[2]}, the files give {mean}")
        return printed[:2]

    mid = [r for r in main if r["p"] in ("0.5", "0.95")]
    at = lambda cells, T: [r for r in cells if r["T"] == str(T)]
    thin = [r for r in at(main, 12) if r["p"] == "0.05"]
    a = check(r"T = 87: ([\d.]+) to ([\d.]+) in every cell", at(main, 87))
    b = check(r"T = 12 with pass rates of 0\.5 or 0\.95: ([\d.]+) to ([\d.]+), about ([\d.]+) on average", at(mid, 12))
    check(r"Grid U: ([\d.]+) to ([\d.]+) at T = 87", at(u, 87))
    check(r"and ([\d.]+) to ([\d.]+) at T = 12, about ([\d.]+) on average", at(u, 12))
    check(r"coverage is ([\d.]+) to ([\d.]+), because", thin)
    for n in ("3", "5", "10"):
        check(rf"\| {n} \| ([\d.]+) to ([\d.]+) per cent", [r for r in thin if r["n"] == n], "undefined_fraction", 1, 100)
    return a, b


def coverage(f, d, nar):
    a, b = coverage_ranges(d.pages["method"])
    W, H = (440, 800) if nar else (890, 404)
    xs, ys = ((220, 220), (300, 600)) if nar else ((224, 666), (250, 250))
    angle = lambda u: -90 + (u - 0.85)/0.15*180
    f.title(W, 42, ["How often the 95 per cent", "interval holds the true ratio"] if nar else
            "How often the 95 per cent interval holds the true ratio")
    for x, y, (lo, hi), words in zip(xs, ys, (b, a), ("12 tasks", "87 tasks")):
        need(0.85 <= float(lo) <= float(hi) <= 1, f"coverage: {lo} to {hi} is outside the scale of 0.85 to 1.00")
        for i in range(121):
            u = 0.85 + i*0.00125
            on = float(lo) - 1e-9 <= u <= float(hi) + 1e-9
            f.l(pol(x, y, 84, angle(u)), pol(x, y, 160 if on else 146, angle(u)), S["co" if on else "h"],
                2 if on else 1)
        for u in (0.85, 0.9, 0.95, 1):
            at = pol(x, y, 186, angle(u))
            f.J(at[0], at[1] + (-6 if u in (0.85, 1) else 6), f"{u:.2f}", 17, S["m"])
        f.l(pol(x, y, 78, angle(0.95)), pol(x, y, 170, angle(0.95)), S["i"], 2.2)
        f.halfs(x, y, (84, 78))
        f.rect(x - 190, y + 2, 380, 2, S["k"])
        f.J(x, y - 14, words, 24, S["i"])
        f.J(x, y + 40, f"{lo} to {hi}", 26, S["co"])
    f.caption(W, 690 if nar else 340,
              ["Lit rays: measured coverage.", "Long line: the nominal 0.95.", "Left out at 12 tasks: a pass rate",
               "of 0.05, where many intervals", "are undefined."] if nar else
              ["Lit rays: measured coverage across the cells. Long line: the nominal 0.95.",
               "Left out at 12 tasks: a pass rate of 0.05, where many intervals are undefined."], nar)
    return W, H, ("Measured coverage of the nominal 95 per cent interval of the cost ratio. 12 tasks, pass rates of 0.5 "
                  f"or 0.95: {' to '.join(b)}. 87 tasks: {' to '.join(a)}.")


# ---------------------------------------------------------------- S2
def s2_row(page, name):
    for line in page.split("\n"):
        if line.startswith(f"| {name}"):
            return re.sub(r"^\| ?| ?\|$", "", line).split(" | ")[1:]
    raise ValueError(f"the S2 page has no table row {name!r}")


def s2_numbers(d):
    """The result table of docs/S2.md must say what the result files say, and the figures' words must hold."""
    page = d.pages["s2"]
    for column, r in enumerate(d.s2):
        neg, rep = r["negatives"], r["reproduction"]
        want = {"trials kept": f"{r['rows']:,}",
                "observed negative": str(neg["observed"]),
                "conditional null": f"{neg['null_mean']:.2f}, {neg['null_95th']:.0f}",
                "paper-subset negative": str(rep["negative_tasks"])}
        for name, value in want.items():
            have = s2_row(page, name)[column]
            need(have == value, f"S2 table, {name}: {have!r} is not {value!r} of the result file")
        need(s2_row(page, "cells, setups")[column].startswith(f"{r['cells']:,}, "), "S2 table: the cell count differs")
        need(neg["observed"] > neg["null_95th"], f"'more than one shared effect' is untrue: {neg}")
        need(neg["p_is_floor"], f"'no simulated dataset reached the observed count' is untrue: {neg}")
        need(rep["band"][0] <= rep["negative_tasks"] <= rep["band"][1], f"'reproduces' is untrue: {rep}")
    reg = d.registered["negatives"]
    need(s2_row(page, "registered null")[0] == f"{reg['null_mean']:.3f}, {reg['null_95th']:.0f}",
         "S2 table: the registered null differs from expected/s2-registered-primary.json")
    need(reg["observed"] > reg["null_95th"] and reg["p_is_floor"], f"the registered null was reached: {reg}")


def negatives(f, d, nar):
    s2_numbers(d)
    observed = [r["negatives"]["observed"] for r in d.s2]
    null = [(f"{r['negatives']['null_mean']:.2f}", f"{r['negatives']['null_95th']:.0f}") for r in d.s2]
    W, H = (440, 800) if nar else (890, 404)
    xs, ys = ((220, 220), (300, 620)) if nar else ((224, 666), (250, 250))
    angle = lambda u: -90 + u*9
    f.title(W, 42, ["More tasks score lower", "than one shared effect produces"] if nar else
            "More tasks score lower with skills than one shared effect produces")
    for x, y, ob, (mean, p95), name in zip(xs, ys, observed, null, ("Primary analysis", "Pooled analysis")):
        need(0 <= float(p95) <= ob <= 20, f"negatives: {ob} observed is outside the scale of 0 to 20")
        for i in range(81):
            u = i/4
            shared, seen = u <= float(p95), u <= ob
            length = 162 if i % 20 == 0 else 156 if i % 4 == 0 else 146
            f.l(pol(x, y, 84, angle(u)), pol(x, y, length, angle(u)), S["q" if shared else "co" if seen else "h"],
                1.9 if seen else 1)
        for u in (0, 5, 10, 15, 20):
            at = pol(x, y, 182, angle(u))
            f.J(at[0], at[1] + (6 if u % 20 else -6), u, 17, S["m"])
        f.halfs(x, y, (84, 78))
        f.hand(x, y, 80, 160, ob, 20, S["co"])
        f.rect(x - 190, y + 2, 380, 2, S["k"])
        f.J(x, y - 34, ob, 38, S["i"])
        f.J(x, y - 10, "observed", 18, S["i"])
        f.J(x, y + 36, name, 21 if nar else 20, S["i"])
        f.J(x, y + 64, f"{mean} expected on average", 20 if nar else 18, S["m"])
    f.caption(W, 722 if nar else 350,
              ["Grey rays: up to the 95th percentile", "under a shared effect. Star: observed.",
               "Which of them are real stays open."] if nar else
              ["Grey rays: up to the 95th percentile of the conditional null. Star: tasks observed.",
               "The test does not show which of these tasks are really harmed."], nar)
    return W, H, "Tasks that score lower with skills. " + ". ".join(
        f"{name}: {ob} observed, {mean} expected on average under one shared effect, 95th percentile {p95}"
        for name, ob, (mean, p95) in zip(("Primary analysis", "Pooled analysis"), observed, null)) + "."


def cells(f, d, nar):
    s2_numbers(d)
    r = d.s2[0]
    tasks = s2_row(d.pages["s2"], "cells, setups")[0].split(", ")[-1]
    steps = (("trials", [f"{r['rows']:,} trials", "after exclusions"], 0),
             ("half", [f"{r['cells']:,} cells of one", "setup and one task"], 0),
             ("sort", [f"{tasks} tasks, pooled", "over their cells"], 0),
             ("bad", [f"{r['negatives']['observed']} tasks score", "lower with skills"], "bad"))
    return chain(f, nar, ["From trials to", "negative tasks"], steps,
                 "Primary analysis, where a setup includes its batch.",
                 ["Primary analysis, where a setup", "includes its batch."])


def nulls(f, d, nar):
    s2_numbers(d)
    a = f"{d.registered['negatives']['null_mean']:.3f}"
    b = f"{d.s2[0]['negatives']['null_mean']:.2f}"
    o = d.s2[0]["negatives"]["observed"]
    nodes = (("trials", ["Every cell keeps", "its trial counts"], 0, (110, 200), (220, 130)),
             ("draw", ["Registered: draw", "from pass rates"], 0, (370, 130), (112, 330)),
             ("draw", ["Conditional: keep", "total successes too"], 0, (370, 300), (328, 330)),
             (dial(-80), [f"{a} negative tasks", "on average"], 0, (620, 130), (112, 530)),
             (dial(-70), [f"{b} negative tasks", "on average"], 0, (620, 300), (328, 530)),
             ("good", [f"{o} observed"], "good", (810, 215), (220, 730)))
    return flow(f, nar, ["Two ways to simulate", "one shared effect"], nodes,
                ((0, 1), (0, 2), (1, 3), (2, 4), (3, 5), (4, 5)), 480, 890,
                "Primary analysis. No simulated dataset reached the observed count under either null.",
                ["Primary analysis. No simulated", "dataset reached the observed count."])


def band_(f, d, nar):
    s2_numbers(d)
    rep = d.s2[0]["reproduction"]
    p, (a, b), v = rep["paper_value"], rep["band"], rep["negative_tasks"]
    W, H = dial1(f, nar, 10, 22, a, b, v, (10, 13, 16, 19, 22), str, f"The paper's count of {p} tasks reproduces",
                 [f"The paper's count of {p}", "tasks reproduces"], v, [("negative tasks found", 0)], 57, 362, 420,
                 [f"Lit rays: the band of {a} to {b} that counts as reproduced. Star: this analysis."],
                 [f"Lit rays: the band of {a} to {b}.", "Star: this analysis."])
    return W, H, (f"{v} negative tasks found in the paper subset, inside the band of {a} to {b} around the {p} that the "
                  "paper reports.")


# ---------------------------------------------------------------- DEVIATIONS
def runs(f, d, nar):
    nodes = (("trials", ["Windows, run 1"], 0, (170, 120), (80, 130)),
             ("trials", ["Windows, run 2,", "from scratch"], 0, (170, 250), (220, 210)),
             ("trials", ["Ubuntu"], 0, (170, 390), (362, 130)),
             ("good", ["The same files,", "byte for byte"], "good", (660, 250), (220, 500)))
    return flow(f, nar, ["Three runs,", "identical result files"], nodes, ((0, 3), (1, 3), (2, 3)), 500, 660)


def placebo(f, d, nar):
    pairs = d.i["placebo_pairs"]
    N = pairs["comparisons"]
    Q = ((pairs["cost_ratio_interval_excludes_1"], ["Cost ratio", "interval excludes 1"]),
         (pairs["pass_difference_interval_excludes_0"], ["Pass difference", "interval excludes 0"]),
         (pairs["rules_on_pass_or_fail"]["skillcheck"]["helps"], ["SkillCheck's rule", 'says "helps"']))
    need(all(0 <= v <= N for v, _ in Q) and any(v for v, _ in Q), f"placebo: {Q} does not fit {N} comparisons")
    W, H = (440, 800) if nar else (890, 356)
    if not nar:
        f.sky(890, 60, 190, [(x, 196, 122) for x in (160, 445, 730)], 40, 8, 29)
    f.title(W, 42, ["Placebo against placebo", "still gives verdicts"] if nar else
            "Placebo against placebo still gives verdicts")
    for i, (v, words) in enumerate(Q):
        x, y = (130, 200 + i*200) if nar else (160 + i*285, 192)
        for j in range(N):
            a, on = -81 + j*162/(N - 1), j < v
            f.l(pol(x, y, 34, a), pol(x, y, 88 if on else 80, a), S["fa" if on else "q"], 2.6 if on else 1.3)
            if on:
                f.star(*pol(x, y, 96, a), 9, S["fa"])
        f.halfs(x, y, (34, 28))
        f.l((x - 108, y + 2), (x + 108, y + 2), S["k"], 1.6)
        if nar:
            f.J(256, y - 52, f"{v} of {N}", 28, S["fa"], "start")
            for j, line in enumerate(words):
                f.J(256, y - 20 + j*24, line.replace("interval excludes", "excludes"), 19, S["i"], "start")
        else:
            f.J(x, y + 38, f"{v} of {N}", 28, S["fa"])
            for j, line in enumerate(words):
                f.J(x, y + 66 + j*23, line, 18, S["i"])
    f.caption(W, 690 if nar else 328,
              ["Each ray is one comparison", "of two placebo arms. Red rays", "found a difference."] if nar else
              ["Each ray is one comparison of two placebo arms. Red rays found a difference."], nar)
    return W, H, f"Placebo against placebo, {N} comparisons. " + ". ".join(
        f"{' '.join(words)} in {v}" for v, words in Q) + "."


def gap_rows():
    """One row per pair of pairs 1 to 15, by the size of its gap: (gap in points, share of "helps" at 18, 30, 60 and
    120 runs in per cent), rounded as they are printed."""
    doc = read("second-dataset")
    evals, pairs = doc["header"]["evals"], [doc["pairs"][str(n)] for n in range(1, 16)]
    return [tuple(float(f"{v:.1f}") for v in (100*float(p["reference"]), *(
        100*p["R"][c]["rules"]["skillcheck"]["helps"]/evals for c in ("9x1", "5x3", "10x3", "20x3"))))
        for p in sorted(pairs, key=lambda p: float(p["reference"]))]


def second_gaps(f, d, nar):
    rows = gap_rows()
    need(all(0 <= r[0] <= 50 and all(0 <= v <= 100 for v in r[1:]) for r in rows), "second-gaps: off the scale")
    W, H = (440, 700) if nar else (890, 560)
    x0, x1, y0, y1 = (62, 416, 500, 120) if nar else (84, 690, 436, 92)
    X = lambda v: n1(x0 + (x1 - x0)*v/50)
    Y = lambda v: n1(y0 - (y0 - y1)*v/100)
    f.title(W, 42, ["How often a real gap", "is noticed"] if nar else
            "How often a real gap between two agents is noticed")
    for v in (0, 25, 50, 75, 100):
        f.l((x0, Y(v)), (x1, Y(v)), S["h" if v else "k"], 1 if v else 1.6)
        f.J(x0 - 10, Y(v) + 6, f"{v}%", 17, S["m"], "end")
    for v in (0, 10, 20, 30, 40, 50):
        f.l((X(v), y0), (X(v), y0 + 7), S["k"], 1.4)
        f.J(X(v), y0 + 27, v, 17, S["m"])
    sizes = ((120, "20 x 3", 4, S["i"]), (60, "10 x 3", 3, S["co"]), (30, "5 x 3", 2, S["k"]), (18, "9 x 1", 1, S["fa"]))
    for _, _, column, colour in sizes:
        f.pa("M" + "L".join(f"{num(X(r[0]))} {num(Y(r[column]))}" for r in rows), colour, 1.1)
        for r in rows:
            f.star(X(r[0]), Y(r[column]), 7 if nar else 8, colour)
    for i, (runs, lay, _, colour) in enumerate(sizes):
        x, y = ((236 if i % 2 else 40), 578 + (i//2)*30) if nar else (724, 150 + i*62)
        f.star(x, y - 6, 9, colour)
        f.J(x + 18, y, f"{runs} runs" + (f", {lay}" if nar else ""), 18 if nar else 20, S["i"], "start")
        if not nar:
            f.J(x + 18, y + 22, lay, 17, S["m"], "start")
    f.J((x0 + x1)/2, y0 + 52, "Real gap between two agents, in points", 18 if nar else 17, S["m"])
    f.caption(W, 652 if nar else 530,
              ["SkillCheck's rule. One star for each of", "15 pairs of agents at each size."] if nar else
              ["SkillCheck's rule. One star for each of 15 pairs of agents at each number of runs."], nar)
    said = " ".join(f"Gap {r[0]:.1f} points: 18 runs {r[1]:g}%, 30 runs {r[2]:g}%, 60 runs {r[3]:g}%, "
                    f"120 runs {r[4]:g}%." for r in rows)
    return W, H, f"How often SkillCheck's rule notices a real gap between two agents, by the size of the gap. {said}"


# ---------------------------------------------------------------- tables
def cells_of(line):
    return re.sub(r"^\| ?| ?\|$", "", line).split(" | ")


def rows_of(source):
    lines = source.replace("`", "").strip().split("\n")
    return cells_of(lines[0]), [cells_of(line) for line in lines[2:]], lines[2:]


def said_rows(head, body):
    return ". ".join(", ".join(f"{head[i]}: {v}" if i else v for i, v in enumerate(row)) for row in body) + "."


def frame(f, y, width):
    f.l((22, y), (width - 22, y), S["k"], 2.4)
    f.l((22, y + 5), (width - 22, y + 5), S["k"], 0.9)


def wide_table(f, source, nar):
    """Tables with long cells: every cell wraps, and on a phone the row name sits on its own lines above the values."""
    head, body, _ = rows_of(source)
    W, V, size, LH = (440 if nar else 890), len(head) - 1, 19 if nar else 18, 22
    x0 = 22 if nar else 360
    cw = (W - 22 - x0)/V
    X = lambda i: x0 + cw*(i + 0.5)
    limit, name_limit = int((cw - 12)//(size*0.5)), 40 if nar else 34

    def put(lines, x, y, colour, anchor, z=size):
        for i, words in enumerate(lines):
            f.J(x, y + i*LH, words, z, colour, anchor)

    y = 26
    frame(f, y, W)
    y += 30
    headings = [wrap(v, limit) for v in head[1:]]
    f.J(30, y, head[0], 16, S["m"], "start")
    if nar:
        y += 24
    for i, lines in enumerate(headings):
        put(lines, X(i), y, S["m"], "middle", 16)
    y += (max(map(len, headings)) - 1)*LH + 14
    f.l((22, y), (W - 22, y), S["k"], 1)
    for index, row in enumerate(body):
        names, values = wrap(row[0], name_limit), [wrap(v, limit) for v in row[1:]]
        tall = max(map(len, values))
        y += 30
        put(names, 30, y, S["i"], "start")
        if nar:
            y += len(names)*LH + 4
        for i, lines in enumerate(values):
            put(lines, X(i), y, S["co"], "middle")
        y += ((tall if nar else max(tall, len(names))) - 1)*LH + 14
        if index < len(body) - 1:
            f.l((22, y), (W - 22, y), S["h"], 1.2)
    f.l((22, y + 2), (W - 22, y + 2), S["k"], 1.6)
    return W, math.floor(y + 24 + 0.5), said_rows(head, body).replace("<=", "at most")


def table(f, source, nar):
    head, body, lines = rows_of(source)

    def long_cell(line):
        values = re.sub(r" \|$", "", line).split(" | ")[1:]
        return any(len(v) > (36 if not nar or len(values) > 2 else 13 if len(values) == 1 else 22) for v in values)

    if any(map(long_cell, lines)):
        return wide_table(f, source, nar)
    W, V, size = (440 if nar else 890), len(head) - 1, 19 if nar else 18
    groups = []
    for row in body:
        if groups and groups[-1][0][0] == row[0]:
            groups[-1].append(row)
        else:
            groups.append([row])

    def colour(j):
        return S["fa"] if re.search("false|wrong sign", head[j], re.I) else \
            S["co"] if re.search("correct|right:", head[j], re.I) else S["i"]

    def value(v, x, y, tone):
        if v.startswith("left out: "):
            f.J(x, y - 13, "left out:", 17, S["m"])
            f.J(x, y + 5, v[10:], 17, S["m"])
            return
        interval = re.match(r"(\S+) (\[.+\])$", v)
        if interval:                        # the estimate, then its interval smaller and muted, centred together
            a, b = interval[1] + " ", interval[2]
            left = x - (f.width(a, size) + f.width(b, size - 2))/2
            f.J(left, y, a, size, tone, "start")
            f.J(left + f.width(a, size), y, b, size - 2, S["m"], "start")
            f.words[-2:] = [v]
            return
        f.J(x, y, v, size, S["m"] if v in (CANNOT, "-") else tone)

    def put_cells(row, columns, X, y):
        i = 0
        while i < len(columns):
            end = i
            while end + 1 < len(columns) and row[columns[i]] == CANNOT and row[columns[end + 1]] == CANNOT:
                end += 1
            value(row[columns[i]], (X(i) + X(end))/2, y, colour(columns[i]))
            i = end + 1

    every = list(range(1, V + 1))
    if nar and V > 5:
        chunks = [[1, 2, 3, 4], [5, 6]] if V == 6 else [[1, 2, 3], [4, 5, 6], [7]]
    else:
        chunks = [every]
    y = 0
    for columns in chunks:
        if nar:
            name_w = 278 if len(columns) == 1 else 0
            x0 = name_w + 20 if name_w else 22
        else:
            name_w = min(300, max(len(head[0])*8.4, *(len(row[0])*9.2 for row in body)) + 20)
            x0 = 34 + name_w
        cw = (W - 22 - x0)/len(columns)
        X = lambda i: x0 + cw*(i + 0.5)
        headings = [wrap(head[j], max(7, int((cw - 6)//8.3))) for j in columns]
        first = wrap(head[0], 40 if nar else int(name_w//8.3))
        tall = max(*(len(h) for h in headings), 1 if nar else len(first))
        y += 26
        frame(f, y, W)
        y += 24
        if not nar or name_w:
            for i, words in enumerate(first):
                f.J(30, y + (tall - len(first) + i)*19 + 6, words, 16, S["m"], "start")
        else:
            f.J(30, y + 6, head[0], 16, S["m"], "start")
            y += 22
        for i, lines_ in enumerate(headings):
            for z, words in enumerate(lines_):
                f.J(X(i), y + (tall - len(lines_) + z)*19 + 6, words, 16, S["m"])
        y += tall*19 + 4
        f.l((22, y), (W - 22, y), S["k"], 1)
        for group in groups:
            if nar and not name_w:
                y += 30
                f.J(30, y, group[0][0], size, S["i"], "start")
                for row in group:
                    y += 27
                    put_cells(row, columns, X, y)
                y += 13
            else:
                for i, row in enumerate(group):
                    y += 27 if i else 31
                    if not i:
                        if nar and len(row[0]) > 31:
                            for z, words in enumerate(wrap(row[0], 31)):
                                f.J(30, y + z*21, words, size, S["i"], "start")
                        else:
                            f.J(30, y, row[0], size, S["i"], "start")
                    put_cells(row, columns, X, y)
                if nar and len(group[0][0]) > 31:
                    y += 20
                y += 12
            if group is not groups[-1]:
                f.l((22, y), (W - 22, y), S["h"], 1.2)
        f.l((22, y + 2), (W - 22, y + 2), S["k"], 1.6)
    return W, math.floor(y + 24 + 0.5), said_rows(head, body)


# ---------------------------------------------------------------- all figures
FIGURES = {"fans": hero, "verdict-mix": two, "rules": rules, "budget": budget, "layouts": layouts,
           "method": method, "decide": decide, "setups": setups, "order": order, "worked": worked, "split": split,
           "own": own, "harm": harm, "evalstats": evalstats, "placebo": placebo, "costs": costs, "map": map_,
           "records": records, "bca": bca, "margin": margin, "exposure": exposure, "power": power, "dgp": dgp,
           "coverage": coverage, "second-gaps": second_gaps, "negatives": negatives, "cells": cells, "nulls": nulls, "band": band_, "runs": runs,
           **{name: band(words) for name, words in TITLES.items()}}
ALIASES = dict(hero="fans", two="verdict-mix")          # the page markers that keep the earlier file names


def draw(name, data, narrow, source=None):
    """(SVG, alt text, the pen). `source` is the Markdown of a table picture."""
    pen = Pen(S)
    if source is None:
        width, height, alt = FIGURES[ALIASES.get(name, name)](pen, data, narrow)
    else:
        width, height, alt = table(pen, source, narrow)
    return pen.svg(width, height, alt), alt, pen
