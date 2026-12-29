"""What both interactive pages share: the study's data, colours, figure defaults and the writing of a page."""
import csv
import gzip
import hashlib
import json
import sys
from math import comb
from pathlib import Path

import jinja2
import plotly.graph_objects as go
import plotly.io as pio
from plotly.offline import get_plotlyjs

HERE = Path(__file__).resolve().parent
OUT = HERE/"out"
BLUE, ORANGE, GREY = "#338ced", "#e76624", "#8f8f8f"       # readable on the light and on the dark page
FONT = '"Segoe UI", system-ui, -apple-system, Roboto, sans-serif'
MD5 = {"s2-rows-primary.jsonl.gz": "25414de611eb222ca1ab5934b23981ac", "second-dataset.json.gz": "394b83d0c7a6e9aadc3bad5b8b6be3f5"}


def repository():
    """The study's folder: the first argument, or the folder above this one."""
    return Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parent


def data_file(repo, name):
    path = repo/"data"/name
    if hashlib.md5(path.read_bytes()).hexdigest() != MD5[name]:
        sys.exit(f"{path} is not the file these pages were written for")
    return path


def study_code(repo):
    """The study's own module for its data; it brings the statistics of the first analysis along as .s2."""
    sys.path[:0] = [str(repo), str(repo/"tools")]
    from replay import draws
    return draws


def skill_counts(repo):
    """Setup -> task -> (passes without, tries without, passes with, tries with), the study's 17 setups and their tasks."""
    draws = study_code(repo)
    pools = draws.roster(draws.task_table(data_file(repo, "s2-rows-primary.jsonl.gz")))
    return {pool.name: {task: tuple(int(getattr(pool, field)[i]) for field in ("k0", "n0", "k1", "n1"))
                        for i, task in enumerate(pool.tasks)} for pool in pools}


def rule_rates(repo):
    """(scenario, cell, rule) -> shares of tests that say helps and harms, from the study's main analysis."""
    with open(repo/"expected"/"replay-core.csv", encoding="utf-8", newline="") as lines:
        rows = csv.DictReader(line for line in lines if not line.startswith("#"))
        return {(r["scenario"], r["cell"], r["rule"]): (float(r["helps"]), float(r["harms"]))
                for r in rows if r["analysis"] == "main" and r["status"] == "ok"}


def repeated_runs(repo):
    """Setting number -> passes out of ten runs for each of the 500 tasks."""
    document = json.loads(gzip.decompress(data_file(repo, "second-dataset.json.gz").read_bytes()))
    return {int(n): [sum(mark == "1" for mark in runs) for runs in setting["resolved"]]
            for n, setting in document["settings"].items()}


def tries(passes, k=5, runs=10):
    """Shares of tasks solved in every one and in at least one of k tries drawn from the recorded runs."""
    every = sum(comb(c, k) for c in passes)/comb(runs, k)/len(passes)
    some = 1-sum(comb(runs-c, k) for c in passes)/comb(runs, k)/len(passes)
    return every, some


def mean(values):
    values = list(values)
    return sum(values)/len(values)


def whole(share):
    """A share as a whole percentage, halves rounded up."""
    return int(100*share+0.5)


def figure(height, **margin):
    fig = go.Figure()
    fig.update_layout(
        template="none", height=height, margin=dict(l=8, r=8, t=8, b=8) | margin, dragmode=False, hovermode="closest",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family=FONT, size=14, color=GREY),
        hoverlabel=dict(bgcolor="#222222", bordercolor="#555555", font=dict(family=FONT, size=14, color="#f5f5f5"), align="left"),
        legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom", itemsizing="constant", traceorder="normal"))
    fig.update_xaxes(fixedrange=True, zeroline=False, showline=False, automargin=True)
    fig.update_yaxes(fixedrange=True, zeroline=False, showline=False, automargin=True)
    return fig


def as_json(value):
    """JSON that can stand inside a script tag; figures are written out in full."""
    text = json.dumps(value, separators=(",", ":"), ensure_ascii=False, default=lambda fig: json.loads(pio.to_json(fig)))
    return text.replace("<", "\\u003c")


def check(claims):
    """Prints every claim the page makes and stops before writing when one is no longer true."""
    for text, ok in claims.items():
        print("PASS" if ok else "FAIL", text)
    if not all(claims.values()):
        sys.exit("page not written")


def write_page(name, figures, **words):
    """Fills <name>.template.html and puts one copy of plotly.js beside the pages."""
    config = {"displayModeBar": False, "responsive": True}
    parts = {key: fig.to_html(full_html=False, include_plotlyjs=False, config=config, div_id=key) for key, fig in figures.items()}
    environment = jinja2.Environment(loader=jinja2.FileSystemLoader(HERE), undefined=jinja2.StrictUndefined, autoescape=False,
                                     keep_trailing_newline=True)
    page = environment.get_template(f"{name}.template.html").render(figures=parts, **words)
    OUT.mkdir(exist_ok=True)
    (OUT/"plotly.min.js").write_text(get_plotlyjs(), encoding="utf-8", newline="\n")
    (OUT/f"{name}.html").write_text(page, encoding="utf-8", newline="\n")
    print("page written to", OUT/f"{name}.html")
