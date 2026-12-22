"""Data roster, seeds and the draws of parts A to D and J (docs/PREREG.md sections 2, 3 and 5)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import s2_reanalysis as s2

SEED = 20261222
PART = dict(A=1, B=2, C=3, D=4, E=5, F=6, G=7, H=8, I=9, J=10, planning=11)
TASKS = (3, 5, 6, 9, 10, 18, 20)
TRIALS = (1, 2, 3)
CELLS = [(t, k) for t in TASKS for k in TRIALS]           # numbered from 1 in sorted order
SPREAD = dict(low=1, central=2, high=3, none=4)
LIFT = {0.0: 1, 0.10: 2, 0.20: 3}
MIN_TASKS, MIN_TRIALS = 40, 3


def rng(part, setup=0, cell=0, spread=0, lift=0):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([SEED, PART[part], setup, cell, spread, lift])))


def cell_number(tasks, k):
    return CELLS.index((tasks, k))+1


def task_table(path):
    """setup -> task -> (successes without, trials without, successes with, trials with), tasks with both arms."""
    rows, _ = s2.load_rows(path)
    table = {}
    for (setup, task), v in sorted(s2.cells(rows).items()):
        table.setdefault(setup, {})[task] = (*v["no-skills"], *v["with-skills"])
    return table


class Pool:
    """One setup's eligible tasks as integer arrays."""
    def __init__(self, number, name, tasks):
        self.number, self.name, self.tasks = number, name, sorted(tasks)
        self.k0, self.n0, self.k1, self.n1 = (np.array([tasks[t][i] for t in self.tasks]) for i in range(4))

    def subset(self, keep):
        return Pool(self.number, self.name,
                    {t: (self.k0[i], self.n0[i], self.k1[i], self.n1[i]) for i, t in enumerate(self.tasks) if keep[i]})

    def __len__(self):
        return len(self.tasks)

    @property
    def p(self):
        return (self.k0+self.k1)/(self.n0+self.n1)


def roster(table, min_tasks=MIN_TASKS, min_trials=MIN_TRIALS):
    """Setups with at least min_tasks tasks that have min_trials or more usable trials in both arms."""
    out = []
    for name in sorted(table):
        keep = {t: v for t, v in table[name].items() if v[1] >= min_trials and v[3] >= min_trials}
        if len(keep) >= min_tasks:
            out.append(Pool(len(out)+1, name, keep))
    return out


def halves(pool, gen):
    order = gen.permutation(len(pool))
    first = np.zeros(len(pool), bool)
    first[order[:len(pool)//2]] = True
    return pool.subset(first), pool.subset(~first)


# ---------------------------------------------------------------- draws
def draw_tasks(gen, evals, n_tasks, T):
    """(evals, T) task indices without replacement, in draw order."""
    return np.argsort(gen.random((evals, n_tasks)), axis=1)[:, :T]


def draw_trials(gen, successes, trials, m):
    """successes, trials: (evals, T). m ordered draws without replacement from each pool, as (evals, T, m) of 0/1."""
    size = int(trials.max())
    keys = gen.random(successes.shape+(size,))
    keys[np.arange(size) >= trials[..., None]] = 2.0
    order = np.argsort(keys, axis=-1)[..., :m]
    return (order < successes[..., None]).astype(np.int8)


def reachable(p, lift):
    return float(np.mean(1-p)) >= lift


def effects(gen, evals, p, spread, lift):
    """(evals, tasks): Normal(lift, spread), clipped to [-p, 1-p], shifted by one constant and clipped again so that
    each eval's mean over the pool is lift within 1e-9."""
    e = np.clip(gen.normal(lift, spread, (evals, len(p))), -p, 1-p)
    low, high = np.full(evals, -2.0), np.full(evals, 2.0)
    for _ in range(50):
        mid = (low+high)/2
        below = np.clip(e+mid[:, None], -p, 1-p).mean(axis=1) < lift
        low, high = np.where(below, mid, low), np.where(below, high, mid)
    return np.clip(e+((low+high)/2)[:, None], -p, 1-p)


def flip(gen, w, e, p):
    """Plant the effects in the with-skills trials. e, p: (evals, T)."""
    u = gen.random(w.shape)
    up = np.where(e > 0, e/np.where(p < 1, 1-p, 1.0), 0.0)[..., None]
    down = np.where(e < 0, -e/np.where(p > 0, p, 1.0), 0.0)[..., None]
    return np.where(w == 1, u >= down, u < up).astype(np.int8)


def placebo(gen, pool, evals, T, k, spread=None, lift=0.0):
    """Part A, and with a spread parts B and D. Returns w, wo, the drawn tasks and the effects over the pool."""
    tasks = draw_tasks(gen, evals, len(pool), T)
    e = None if spread is None else effects(gen, evals, pool.p, spread, lift)
    x = draw_trials(gen, (pool.k0+pool.k1)[tasks], (pool.n0+pool.n1)[tasks], 2*k)
    w, wo = x[..., :k], x[..., k:]
    if e is not None:
        w = flip(gen, w, np.take_along_axis(e, tasks, axis=1), pool.p[tasks])
    return w, wo, tasks, e


def aa(gen, pool, evals, T):
    """Part A check: one no-skills trial against another, without shuffling."""
    tasks = draw_tasks(gen, evals, len(pool), T)
    x = draw_trials(gen, pool.k0[tasks], pool.n0[tasks], 2)
    return x[..., :1], x[..., 1:]


def real(gen, pool, evals, T, k):
    tasks = draw_tasks(gen, evals, len(pool), T)
    w = draw_trials(gen, pool.k1[tasks], pool.n1[tasks], k)
    wo = draw_trials(gen, pool.k0[tasks], pool.n0[tasks], k)
    return w, wo, tasks
