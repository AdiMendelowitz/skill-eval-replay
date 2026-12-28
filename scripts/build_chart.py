"""The dark theme and the lettering of the figures, and the wording of the outcome sentence. Standard library only; the
letters are outlines from scripts/figure_glyphs.json (scripts/make_glyphs.py). scripts/build_figures.py draws.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

import json
import math
from html import escape

ROOT = Path(__file__).resolve().parents[1]
GLYPHS = json.loads((ROOT/"scripts"/"figure_glyphs.json").read_text(encoding="utf-8"))
TITLE = "How far can a small skill eval be trusted?"
# g ground, i ink, m muted text, k brass, h unlit rays, fa false and harms, co correct and helps, q no verdict, z stars
THEME = dict(g="#0f1110", i="#f1ead8", m="#c3bba4", k="#d2ae62", h="#3b3524", fa="#f49b78", co="#e4c67f", q="#8d8671",
             z="#a08c5a")
MASK = 0xFFFFFFFF


def outcome_sentences(headline):
    """The README wordings fixed before the results were opened: (outcome, sentences that follow it)."""
    central = headline["central"]
    recommend, rule = central["recommend"], central["rule"]
    outcome = {
        "9x1": "With 18 runs, nine tasks run once gave more trustworthy verdicts than three tasks run three times.",
        "3x3": "With 18 runs, three tasks run three times gave more trustworthy verdicts than nine tasks run once.",
    }.get(recommend) or {
        2: "With 18 runs, neither layout wins: one gives fewer false verdicts and the other finds more real gains.",
        3: "With 18 runs, the study found no layout clearly better by its own rule.",
    }[rule]
    follow = []
    if recommend and rule == 2:
        follow.append("It gives fewer false verdicts, but it also finds fewer real gains.")
    if headline["spread_dependent"]:
        follow.append("The answer changes with how much skills vary between tasks.")
    return outcome, follow


def rnd(seed):
    """A small seeded generator for the background stars, so that every build draws the same sky."""
    state = seed & MASK

    def draw():
        nonlocal state
        state = (((state ^ (state >> 15))*2246822519 & MASK) + 0x6D2B79F5) & MASK
        return state/4294967296
    return draw


def num(value):
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def pol(x, y, radius, angle):
    a = math.radians(angle)
    return round(x + radius*math.sin(a), 1), round(y - radius*math.cos(a), 1)


def closed(points):
    return "M" + "L".join(f"{num(x)} {num(y)}" for x, y in points) + "z"


class Figure:
    def __init__(self, theme=THEME):
        self.theme = theme
        self.body, self.words, self.glyphs = [], [], {}

    def rect(self, x, y, w, h, fill):
        self.body.append(f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" fill="{fill}"/>')

    def path(self, d, fill):
        self.body.append(f'<path d="{d}" fill="{fill}"/>')

    def text(self, x, y, words, size, colour, anchor="middle", weight=400):
        """Letters as outlines. `x` is the middle, the start or the end of the line, as in SVG text."""
        font = GLYPHS["weights"][str(weight)]
        scale = size/GLYPHS["units_per_em"]
        uses, at, before = [], 0, ""
        for char in words:
            advance, outline = font["glyphs"][char]
            at += font["kern"].get(before + char, 0)
            if outline:
                name = f"g{weight}-{ord(char)}"
                self.glyphs[name] = outline
                uses.append(f'<use href="#{name}" x="{at}"/>')
            at, before = at + advance, char
        x -= at*scale*dict(start=0, middle=0.5, end=1)[anchor]
        self.words.append(words)
        self.body.append(f'<g fill="{colour}" transform="translate({num(x)} {num(y)}) '
                         f'scale({scale:g} {-scale:g})">{"".join(uses)}</g>')

    def width(self, words, size, weight=400):
        """The length of a line of lettering."""
        font, at, before = GLYPHS["weights"][str(weight)], 0, ""
        for char in words:
            at, before = at + font["kern"].get(before + char, 0) + font["glyphs"][char][0], char
        return at*size/GLYPHS["units_per_em"]

    def svg(self, width, height, title):
        defs = "".join(f'<path id="{name}" d="{d}"/>' for name, d in sorted(self.glyphs.items()))
        body = "\n".join(self.body)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                f'viewBox="0 0 {width} {height}" role="img">\n<title>{escape(title)}</title>\n<defs>{defs}</defs>\n'
                f'<rect width="{width}" height="{height}" fill="{self.theme["g"]}"/>\n{body}\n</svg>\n')
