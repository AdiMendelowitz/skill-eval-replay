# /// script
# requires-python = ">=3.12"
# dependencies = ["jinja2==3.1.6", "numpy==2.5.5", "plotly==7.3.0", "scipy==1.18.1"]
# ///
"""Writes out/skills_map.html: every task and agent setup of the first dataset, with the patterns in them.

  uv run map/skills_map.py [folder of the study]
"""
import sys
sys.dont_write_bytecode = True
import json
import textwrap
from collections import defaultdict
from math import cos, pi, sin

import numpy as np

import page_kit as kit
from page_kit import BLUE, GREY, ORANGE, mean, whole

SEED, SIMULATIONS = 20261223, 4000
FAINT, PALE = "rgba(143,143,143,0.22)", "#9cc6f6"
# Graded on a detail that the skill states and the prompt leaves out: arXiv 2611.33943, table II.
STARRED = ("earthquake-plate-calculation", "protein-expression-analysis", "flood-risk-analysis")
KINDS = {"big": ("Large gain", "30 points or more", BLUE), "some": ("Some gain", "10 to 30 points", BLUE),
         "little": ("Little change", "under 10 points either way", GREY), "hard": ("Almost never solved", "under 10% both ways", GREY),
         "solved": ("Already solved", "75% or more both ways", GREY), "lower": ("Lower with skills", "10 points or more", ORANGE)}


# ---------------------------------------------------------------- small helpers
def label(setup):
    program, model, tag = setup.split("|")
    for maker in ("anthropic-", "openai-", "google-", "minimax-", "xai-", "glm-"):
        if model.startswith(maker):
            model = model[len(maker):]
            break
    for stamp in ("-20251001", "-20251101", "-20250929"):
        model = model.replace(stamp, "")
    return model, program


def star(task):
    return f"{task} *" if task in STARRED else task


def before(cell):
    return cell[0]/cell[1]


def after(cell):
    return cell[2]/cell[3]


def gain(cell):
    return after(cell)-before(cell)


def per_pass(side):
    """What the runs cost for each one that passed, from a pass rate in % and the cost of a run."""
    return 100*side[1]/side[0]


def cost_side(setup):
    """0 when skills make a run at least 5% cheaper, 2 when at least 5% more expensive, 1 in between."""
    ratio = setup["with"][1]/setup["without"][1]
    return 0 if ratio <= 0.95 else 2 if ratio >= 1.05 else 1


def wrapped(text, width=52):
    return "<br>".join(textwrap.wrap(text, width))


# ---------------------------------------------------------------- what the data say
def kind_of(low, high):
    if low < 0.1 and high < 0.1:
        return "hard"
    if low >= 0.75 and high >= 0.75:
        return "solved"
    lift = high-low
    return "big" if lift >= 0.3 else "some" if lift >= 0.1 else "lower" if lift <= -0.1 else "little"


def expected_gains(s2, rows, drop=()):
    """Each task's gain over all its runs and the range it would have if skills multiplied every task's odds of passing
    by the same number. All tasks together stay inside their ranges in 95% of simulated datasets."""
    A = s2.arrays({key: cell for key, cell in s2.cells(rows).items() if key[1] not in drop})
    count = len(A["tasks"])
    total = lambda values: np.bincount(A["ti"], values, count)
    tries_with, tries_without = total(A["n1"]), total(A["n0"])
    low_rate, high_rate = total(A["k0"])/tries_without, total(A["k1"])/tries_with
    lowest, cdf = s2.null_cdf(A, s2.mh_log_or(A["k1"], A["n1"], A["k0"], A["n0"]))
    passes, gen = A["k1"]+A["k0"], np.random.default_rng([SEED, 2])
    null = np.empty((SIMULATIONS, count))
    for m in range(SIMULATIONS):
        k1 = lowest+(cdf < gen.random(len(lowest))[:, None]).sum(axis=1)
        null[m] = total(k1)/tries_with-total(passes-k1)/tries_without
    middle, sd = null.mean(axis=0), null.std(axis=0)
    varies = sd > 1e-9
    reach = np.quantile((np.abs(null-middle)[:, varies]/sd[varies]).max(axis=1), 0.95)
    lift, low, high = high_rate-low_rate, middle-reach*sd, middle+reach*sd
    state = np.where(lift < low-1e-9, -1, np.where(lift > high+1e-9, 1, 0))
    return [dict(task=task, before=float(low_rate[i]), after=float(high_rate[i]), gain=float(lift[i]), low=max(-1.0, float(low[i])),
                 high=min(1.0, float(high[i])), middle=float(middle[i]), state=int(state[i]), runs=int(tries_with[i]+tries_without[i]))
            for i, task in enumerate(A["tasks"])]


def shares_of_variation(cells):
    """How much of the variation in gains is luck from few runs, the task and the setup."""
    lifts = [gain(c) for _, _, c in cells]
    average = mean(lifts)
    spread = mean((x-average)**2 for x in lifts)
    noise = lambda k, n: k/n*(1-k/n)/(n-1)
    luck = mean(noise(c[0], c[1])+noise(c[2], c[3]) for _, _, c in cells)/spread

    def common(key):
        groups = defaultdict(list)
        for cell in cells:
            groups[cell[key]].append(gain(cell[2])-average)
        pairs = sum(sum(v)**2-sum(x*x for x in v) for v in groups.values())
        return max(0.0, pairs/sum(len(v)*(len(v)-1) for v in groups.values())/spread)
    return luck, common(1), common(0)


def share_elsewhere(counts, tasks, top):
    """Half of the setups pick the tasks with the largest gains; the share of the gain those tasks supply in the other half."""
    gen, setups, shares = np.random.default_rng([SEED, 5]), list(counts), []
    for _ in range(400):
        mixed = [setups[i] for i in gen.permutation(len(setups))]
        pick, test = ({t: [gain(counts[s][t]) for s in part if t in counts[s]] for t in tasks} for part in (mixed[::2], mixed[1::2]))
        order = sorted((t for t in tasks if pick[t] and test[t]), key=lambda t: -mean(pick[t]))
        lifts = [mean(test[t]) for t in order]
        shares.append(sum(lifts[:top])/sum(lifts))
    return mean(shares)


# ---------------------------------------------------------------- drawing
def draw_landscape(rates, notes):
    fig = kit.figure(560, l=8, r=14)
    fig.add_scatter(x=[0, 100], y=[0, 100], mode="lines", line=dict(color=GREY, width=1.5), hoverinfo="skip", showlegend=False)
    points, stacked = {kind: [] for kind in KINDS}, defaultdict(int)
    for task, (low, high) in sorted(rates.items(), key=lambda x: abs(x[1][1]-x[1][0])):
        spot = f"{low:.2f} {high:.2f}"
        ring, turn = 2.3 if stacked[spot] else 0, (stacked[spot]-1)*pi/3          # tasks on the same spot sit around it
        stacked[spot] += 1
        words = f"<b>{star(task)}</b><br>{whole(low)}% without skills, {whole(high)}% with skills<br><br>{wrapped(notes[task]['text'])}"
        points[kind_of(low, high)].append((100*low+ring*cos(turn), 100*high+ring*sin(turn), words, task))
    for kind, (name, _, colour) in KINDS.items():
        x, y, words, tasks = (list(v) for v in zip(*points[kind]))
        fig.add_scatter(x=x, y=y, mode="markers", name=name, showlegend=False, hovertext=words, hoverinfo="text", customdata=tasks,
                        marker=dict(color=colour, size=13, opacity=0.6 if kind == "some" else 1, line=dict(color=ORANGE, width=[3 if t in STARRED else 0 for t in tasks])))
    for x, y, text in ((27, 66, "Skills help here"), (89, 71, "Already solved"), (33, -2, "Almost never solved")):
        fig.add_annotation(x=x, y=y, text=f"<b>{text}</b>", showarrow=False)
    axis = dict(range=[-4, 104], tickvals=[0, 25, 50, 75, 100], ticksuffix="%")
    fig.update_xaxes(**axis, title="Pass rate without skills")
    fig.update_yaxes(**axis, title="Pass rate with skills")
    return fig


def draw_bars(rows):
    """Bars from 0% to 100% with their name above; a part without a colour stays empty."""
    fig = kit.figure(46*len(rows)+8, l=0, r=0, t=0, b=4)
    for k in range(max(len(parts) for _, _, parts in rows)+1):
        widths, colours = [], []
        for _, _, parts in rows:
            rest = 1-sum(max(0, value) for value, _ in parts)
            value, colour = parts[k] if k < len(parts) else (rest if k == len(parts) else 0, None)
            widths.append(100*max(0, value))
            colours.append(colour or FAINT)
        fig.add_bar(y=list(range(len(rows))), x=widths, orientation="h", width=0.22, marker=dict(color=colours, line=dict(width=0)),
                    hovertext=[f"{text}: {value}" for text, value, _ in rows], hoverinfo="text", showlegend=False)
    for k, (text, value, _) in enumerate(rows):
        fig.add_annotation(xref="paper", x=0, y=k, yshift=18, xanchor="left", text=text, showarrow=False)
        fig.add_annotation(xref="paper", x=1, y=k, yshift=18, xanchor="right", text=f"<b>{value}</b>", showarrow=False)
    fig.update_layout(barmode="stack")
    fig.update_xaxes(visible=False, range=[0, 100])
    fig.update_yaxes(visible=False, range=[len(rows)-0.7, -0.7])
    return fig


def draw_agents(rows):
    """For each setup one line for the large-gain tasks and one for the little-change tasks, from without skills to with skills."""
    fig = kit.figure(44*len(rows)+70, l=8, r=14, t=36, b=34)
    for place, (name, colour) in enumerate((("Large-gain tasks", BLUE), ("Little-change tasks", GREY))):
        height = [k+(0.17 if place else -0.17) for k in range(len(rows))]
        start, end = ([100*lines[place][i] for _, *lines in rows] for i in (0, 1))
        words = [f"<b>{' in '.join(label(setup))}</b><br>{name}: {whole(lines[place][0])}% without skills, {whole(lines[place][1])}% with skills" for setup, *lines in rows]
        fig.add_scatter(x=[x for pair in zip(start, end) for x in (*pair, None)], y=[y for h in height for y in (h, h, None)], mode="lines",
                        line=dict(color=colour, width=3), hoverinfo="skip", showlegend=False)
        fig.add_scatter(x=start, y=height, mode="markers", marker=dict(color=colour, size=10, symbol="circle-open", line=dict(width=2)),
                        hovertext=words, hoverinfo="text", showlegend=False)
        fig.add_scatter(x=end, y=height, mode="markers", marker=dict(color=colour, size=11), hovertext=words, hoverinfo="text", name=name)
    fig.update_layout(legend=dict(itemclick=False, itemdoubleclick=False))
    fig.update_xaxes(range=[-3, 103], tickvals=[0, 25, 50, 75, 100], ticksuffix="%")
    fig.update_yaxes(range=[len(rows)-0.4, -0.6], showgrid=False, tickvals=list(range(len(rows))), tickfont=dict(size=13),
                     ticktext=["<br>".join(label(setup)) for setup, *_ in rows])
    return fig


def draw_levels(names, outcomes):
    """One bar per level of difficulty, split into what happened to its pairs of a task and a setup."""
    fig = kit.figure(62*len(names)+88, l=0, r=0, t=84, b=4)
    for outcome, colour, shares in outcomes:
        fig.add_bar(y=list(range(len(names))), x=[100*x for x in shares], orientation="h", width=0.42, name=outcome, marker=dict(color=colour, line=dict(width=0)),
                    text=[f"{whole(x)}%" if x >= 0.08 else "" for x in shares], textposition="inside", insidetextanchor="middle", insidetextfont=dict(color="#111111"), textangle=0,
                    hovertext=[f"<b>{name}</b><br>{outcome}: {whole(x)}%" for name, x in zip(names, shares)], hoverinfo="text")
    for k, name in enumerate(names):
        fig.add_annotation(xref="paper", x=0, y=k, yshift=24, xanchor="left", text=name, showarrow=False)
    fig.update_layout(barmode="stack", legend=dict(itemclick=False, itemdoubleclick=False))
    fig.update_xaxes(visible=False, range=[0, 100])
    fig.update_yaxes(visible=False, range=[len(names)-0.7, -0.7])
    return fig


def draw_costs(setups):
    """One line per setup from its pass rate and cost per run without skills to those with skills; costs on a log scale."""
    fig = kit.figure(520, l=8, r=14, t=36, b=8)
    looks = (("Cheaper by 5% or more", BLUE), ("Within 5%", GREY), ("More expensive by 5% or more", ORANGE))
    for side, (name, colour) in enumerate(looks):
        chosen = [m for m in setups if cost_side(m) == side]
        words = [f"<b>{m['name']}, {m['program']}</b><br>Pass rate {m['without'][0]:.0f}% to {m['with'][0]:.0f}%<br>Cost per run ${m['without'][1]:.2f} to ${m['with'][1]:.2f}"
                 f"<br>Cost per passed task ${per_pass(m['without']):.2f} to ${per_pass(m['with']):.2f}" for m in chosen]
        fig.add_scatter(x=[x for m in chosen for x in (m["without"][0], m["with"][0], None)], y=[y for m in chosen for y in (m["without"][1], m["with"][1], None)],
                        mode="lines", line=dict(color=colour, width=2), hoverinfo="skip", showlegend=False)
        fig.add_scatter(x=[m["without"][0] for m in chosen], y=[m["without"][1] for m in chosen], mode="markers", hovertext=words, hoverinfo="text",
                        marker=dict(color=colour, size=7, symbol="circle-open", line=dict(width=1.5)), showlegend=False)
        fig.add_scatter(x=[m["with"][0] for m in chosen], y=[m["with"][1] for m in chosen], mode="markers", hovertext=words, hoverinfo="text",
                        marker=dict(color=colour, size=10), name=name)
    fig.update_layout(legend=dict(itemclick=False, itemdoubleclick=False))
    fig.update_xaxes(range=[5, 75], tickvals=[10, 30, 50, 70], ticksuffix="%", title="Pass rate")
    fig.update_yaxes(type="log", tickvals=[0.1, 0.3, 1, 3], ticktext=["$0.10", "$0.30", "$1", "$3"], title="Cost per run")
    return fig


# ---------------------------------------------------------------- the four patterns below the first graph
def patterns(counts, cells, costs, claims):
    """The page's four patterns: words, what their graphs draw and the squares each one rests on. Adds what the words claim to claims."""
    setups, tasks = list(counts), sorted({task for _, task, _ in cells})
    by_task = {task: [c for _, t, c in cells if t == task] for task in tasks}
    name = lambda setup: " \u00b7 ".join(label(setup))
    rates = lambda found: (mean(map(before, found)), mean(map(after, found)))

    # the skill or the agent: the other setups decide a task's group, so a pair never helps to choose its own
    wide = [s for s in setups if len(counts[s]) >= 80]
    both = sorted(set.intersection(*(set(counts[s]) for s in wide)))
    agents = []
    for s in sorted(wide, key=lambda s: mean(before(counts[s][t]) for t in both)):
        groups = defaultdict(list)
        for t in both:
            groups[kind_of(*rates([counts[x][t] for x in setups if x != s and t in counts[x]]))].append(counts[s][t])
        agents.append((s, rates(groups["big"]), rates(groups["little"])))
    worst, best = min(big[1] for _, big, _ in agents), max(big[0] for _, big, _ in agents)
    rise = lambda place: mean(row[place][1]-row[place][0] for row in agents)
    overall = [mean(gain(counts[s][t]) for t in both) for s in wide]
    claims |= {"agents: every setup gained on the shared tasks": min(overall) > 0,
               "agents: on large-gain tasks the worst setup with skills is far above the best without": worst > best+0.2,
               "agents: the gain on little-change tasks is far smaller": rise(1) > 4*rise(2)}

    # what no change means: the other setups decide how hard a task is
    limits = (("Never solved by the others", -1, 0), ("Solved up to 10% of the time", 0, 0.1), ("Solved 10% to 25% of the time", 0.1, 0.25), ("Solved 25% to 50% of the time", 0.25, 0.5), ("Solved more than 50% of the time", 0.5, 1))
    levels = {text: [] for text, _, _ in limits}
    for t, row in by_task.items():
        for i, c in enumerate(row):
            if len(row) > 1:
                ease = mean(before(o) for j, o in enumerate(row) if j != i)
                levels[next(text for text, low, high in limits if low < ease <= high)].append(c)
    tests = (("Gained", BLUE, lambda c: gain(c) > 1e-9), ("No change, some or all passed", PALE, lambda c: abs(gain(c)) < 1e-9 and c[0] > 0),
             ("No change, all failed", GREY, lambda c: abs(gain(c)) < 1e-9 and c[0] == 0), ("Lost", ORANGE, lambda c: gain(c) < -1e-9))
    outcomes = [(text, colour, [mean(map(test, found)) for found in levels.values()]) for text, colour, test in tests]
    gained, passed, failed, _ = (shares for _, _, shares in outcomes)
    solved = mean(c[0] == c[1] and c[2] == c[3] for c in list(levels.values())[-1])
    claims |= {"levels: on the hardest tasks most pairs failed every run both ways": failed[0] > 0.5,
               "levels: on the easiest tasks no change mostly means runs that passed": passed[-1] > 5*failed[-1],
               "levels: at least a quarter of the pairs gained at every level": min(gained) > 0.25}

    # does a gain or a loss come back, and how much is luck
    lifts = [gain(c) for _, _, c in cells]
    others = [(gain(a), gain(b)) for row in by_task.values() for i, a in enumerate(row) for j, b in enumerate(row) if i != j]
    again, lost = mean(b > 1e-9 for a, b in others if a > 0.66), mean(b < -1e-9 for a, b in others if a < -0.33)
    any_gain, any_loss = mean(x > 1e-9 for x in lifts), mean(x < -1e-9 for x in lifts)
    luck, _, _ = shares_of_variation(cells)
    claims |= {"repeat: large gains mostly come back and losses mostly don't": again > 0.5 > 0.3 > lost,
               "repeat: at least a quarter of the variation is luck": luck > 0.25}

    sides = [sum(cost_side(m) == side for m in costs) for side in range(3)]
    cheaper = sum(per_pass(m["with"]) < per_pass(m["without"]) for m in costs)
    claims |= {"cost: every setup passed more often with skills": all(m["with"][0] > m["without"][0] for m in costs),
               "cost: runs got cheaper in far more setups than they got more expensive": sides[0] > 2*sides[2],
               "cost: the cost per passed task fell in nearly all setups": cheaper > 0.9*len(costs)}

    one = lambda text, share, colour: (text, f"{whole(share)}%", [(share, colour)])
    every = lambda test: [[t, name(s)] for s, t, c in cells if test(gain(c))]
    return [
        dict(id="agents", short="Skill or agent", group="Behind the gains", title="On large-gain tasks the skill matters more than the agent",
             text="Each line runs from the pass rate without skills (hollow) to the pass rate with skills (filled). The agents run from weakest to strongest without skills.",
             end=f"On large-gain tasks the worst agent with skills passes {whole(worst)}% and the best agent without them only {whole(best)}%. "
                 f"On little-change tasks skills add {whole(rise(2))} points on average, against {whole(rise(1))}. Try a skill before you pay for a stronger agent.",
             care=f"These are the {len(wide)} setups with 80 tasks or more, on the same {len(both)} tasks. All of them gained overall. "
                  "The other setups decide which group a task is in, so no agent helps to choose its own large-gain tasks.",
             figure=draw_agents(agents), tasks=[t for t in both if kind_of(*rates(by_task[t])) == "big"], setups=[name(s) for s in wide]),
        dict(id="levels", short="No change", group="Behind the gains", title="\u201cNo change\u201d means too hard or already solved",
             end=f"On the hardest tasks {whole(failed[0])}% of pairs failed every run, so a skill had no visible effect. On the easiest {whole(solved)}% passed every run both ways, so nothing was left to gain. "
                 "Test a skill on tasks that your agent solves some of the time.",
             care=f"A pair is one task in one agent setup, {sum(map(len, levels.values())):,} in all. Difficulty is how often the other setups solve the task without skills.",
             figure=draw_levels(list(levels), outcomes), squares=every(lambda x: abs(x) < 1e-9), set=dict(colour="with")),
        dict(id="repeat", short="Gain or luck", group="Behind the gains", title="Most losses don't come back with another agent",
             end=f"After a large gain another setup gains {whole(again)}% of the time. After a loss another setup loses only {whole(lost)}% of the time, against {whole(any_loss)}% for any setup. "
                 f"About {whole(luck)}% of all differences are luck from few runs, so run a loss again before you blame the skill.",
             care="A large gain is 67 points or more and a loss here is 33 points or more. The share of luck is an estimate.",
             figure=draw_bars([one("Another setup gains after a large gain", again, BLUE), one("Any setup gains", any_gain, GREY),
                               one("Another setup loses after a loss", lost, ORANGE), one("Any setup loses", any_loss, GREY)]),
             squares=every(lambda x: x > 0.66 or x < -0.33)),
        dict(id="cost", short="Cost", group="What it costs", title="Skills usually buy more passes for the same money or less",
             text="Each line is one setup, from without skills (hollow) to with skills (filled). Further right means more passes and lower means cheaper runs.",
             end=f"All {len(costs)} setups passed more often with skills. A run cost less in {sides[0]}, about the same in {sides[1]} and more in {sides[2]}. "
                 f"Judge a skill by the cost per passed task, which fell in {cheaper} setups.",
             care='These are separate runs by <a href="https://www.vals.ai/benchmarks/skillsbench">Vals AI</a> (page updated 21 December 2026, CC BY 4.0), mostly on newer models than the '
                  "rest of this page. The cost of writing and maintaining a skill is left out. Small differences may be luck. "
                  "Each cost step is about three times the one below.",
             figure=draw_costs(costs))]


def main():
    repo = kit.repository()
    s2 = kit.study_code(repo).s2
    counts = kit.skill_counts(repo)
    notes = json.loads((kit.HERE/"task-notes.json").read_text(encoding="utf-8"))
    costs = json.loads((kit.HERE/"vals-costs.json").read_text(encoding="utf-8"))["setups"]
    cells = [(setup, task, cell) for setup, row in counts.items() for task, cell in row.items()]
    tasks = sorted({task for _, task, _ in cells})
    rates = {t: (mean(before(row[t]) for row in counts.values() if t in row), mean(after(row[t]) for row in counts.values() if t in row)) for t in tasks}
    total = sum(high-low for low, high in rates.values())
    kinds = [dict(id="kind-"+kind, name=name, rule=rule, colour=colour, faint=kind == "some", tasks=[t for t in tasks if kind_of(*rates[t]) == kind])
             for kind, (name, rule, colour) in KINDS.items()]
    for kind in kinds:
        share = sum(rates[t][1]-rates[t][0] for t in kind["tasks"])/total
        kind["share"] = ("\u2212" if share < -0.005 else "")+f"{whole(abs(share))}%"

    rows, _ = s2.load_rows(repo/"data"/"s2-rows-primary.jsonl.gz")
    expected = {"all": expected_gains(s2, rows), "without": expected_gains(s2, rows, STARRED)}
    outside = {key: [sum(r["state"] == side for r in found) for side in (1, -1)] for key, found in expected.items()}

    steady = share_elsewhere(counts, tasks, len(kinds[0]["tasks"]))

    claims = {
        "89 tasks in 17 setups": (len(tasks), len(counts)) == (89, 17),
        "an explanation for every task": sorted(notes) == tasks,
        "a minority of tasks supplies most of the gain": len(kinds[0]["tasks"]) < 0.25*len(tasks) and int(kinds[0]["share"][:-1]) > 60,
        "tasks picked by half of the setups supply most of the gain in the other half": steady > 0.5,
        "every group of tasks has members": all(kind["tasks"] for kind in kinds),
        "tasks above and below their expected range as in the study's graphs": outside == {"all": [17, 9], "without": [16, 7]}}
    found = patterns(counts, cells, costs, claims)
    kit.check(claims)

    order = sorted(counts, key=lambda s: (label(s)[1], -mean(map(gain, counts[s].values()))))
    looks = {p["id"]: dict(title=p["title"], tasks=p.get("tasks"), setups=p.get("setups"), squares=p.get("squares"), set=p.get("set", {})) for p in found}
    looks |= {k["id"]: dict(title=f"{k['name']}, {k['rule']}", tasks=k["tasks"], setups=None, squares=None, set={}) for k in kinds}
    data = dict(
        tasks=[dict(name=t, shown=star(t), starred=t in STARRED, text=notes[t]["text"], field=notes[t].get("field") or "", kind=kind_of(*rates[t])) for t in tasks],
        setups=[dict(name=" \u00b7 ".join(label(s)), model=label(s)[0], short=label(s)[0].removeprefix("claude-").removesuffix("-preview"), program=label(s)[1])
                for s in order],
        counts=[[counts[s].get(t) for s in order] for t in tasks], looks=looks, expected=expected,
        kinds={kind: f"{name}, {rule}" for kind, (name, rule, _) in KINDS.items()})
    kit.write_page(
        "skills_map", dict(landscape=draw_landscape(rates, notes)) | {p["id"]: p["figure"] for p in found},
        data=kit.as_json(data), kinds=kinds, patterns=found, tasks=len(tasks), setups=len(counts), gain=whole(total/len(tasks)), steady=whole(steady),
        plain=whole(mean(rates[t][1]-rates[t][0] for t in tasks if t not in STARRED)),
        programs=sorted({label(s)[1] for s in counts}), more=outside["all"][0], less=outside["all"][1])


if __name__ == "__main__":
    main()
