"""Turns the lettering font of the README figures into outlines: scripts/figure_glyphs.json.

  uv run --no-project --with fonttools==4.69.1 --with uharfbuzz==0.57.0 python -m scripts.make_glyphs

Source: ofl/josefinsans in github.com/google/fonts, at the commit below, fetched into out/third_party/josefin/
(the font and OFL.txt). The outlines are a derivative of that font and are under the SIL Open Font Licence 1.1.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

import hashlib
import io
import json

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT/"out"/"third_party"/"josefin"
FONT = FOLDER/"JosefinSans[wght].ttf"
COMMIT = "0fd277cf519ed2c02e63e4e19220f4cf6103df51"
SHA256 = "9255abdb5f393bc51e101abbd07a716a977fd3e15472b1b84b260f426a342bfd"
WEIGHTS = (300, 400)
CHARS = [chr(i) for i in range(32, 127)]
FEATURES = dict(kern=True, liga=False, lnum=True)     # lining figures, as in the reference


def weight_data(raw, weight):
    """(units per em, character -> [advance, outline], pair -> kerning) of one weight."""
    font = instancer.instantiateVariableFont(TTFont(io.BytesIO(raw)), dict(wght=weight))
    buffer = io.BytesIO()
    font.save(buffer)
    shaper = hb.Font(hb.Face(buffer.getvalue()))
    shapes, names = font.getGlyphSet(), font.getGlyphOrder()

    def shape(words):
        line = hb.Buffer()
        line.add_str(words)
        line.guess_segment_properties()
        hb.shape(shaper, line, FEATURES)
        return line.glyph_infos, line.glyph_positions

    glyphs = {}
    for char in CHARS:
        (info,), (position,) = shape(char)
        if info.codepoint == 0:
            raise ValueError(f"the font has no glyph for {char!r}")
        pen = SVGPathPen(shapes)
        shapes[names[info.codepoint]].draw(pen)
        glyphs[char] = [position.x_advance, pen.getCommands()]
    kern = {}
    for a in CHARS:
        for b in CHARS:
            adjust = shape(a + b)[1][0].x_advance - glyphs[a][0]
            if adjust:
                kern[a + b] = adjust
    return font["head"].unitsPerEm, glyphs, kern


def main():
    raw = FONT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError(f"{FONT.name}: not the file of commit {COMMIT}")
    weights = {}
    for weight in WEIGHTS:
        em, glyphs, kern = weight_data(raw, weight)
        weights[str(weight)] = dict(glyphs=glyphs, kern=kern)
    out = dict(source="Josefin Sans, ofl/josefinsans in github.com/google/fonts", commit=COMMIT, sha256=SHA256,
               licence="SIL Open Font License 1.1", units_per_em=em, weights=weights)
    path = ROOT/"scripts"/"figure_glyphs.json"
    path.write_text(json.dumps(out, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(path, path.stat().st_size, {w: len(v["kern"]) for w, v in weights.items()})


if __name__ == "__main__":
    main()
