"""One function per verdict rule of docs/PREREG.md section 4, and the three candidates of part J.

A rule takes w and wo, arrays of shape (evals, tasks, trials) holding 1 for a passed trial with and without skills,
and returns one code per eval. Rows are ordered by task draw, then trial. Verdicts are decided in integer arithmetic
or by a table built from a scalar port, so that two machines agree.
"""
import itertools
import math
import random
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache

import numpy as np
from scipy import stats

HELPS, HARMS, NOTHING, NO_GAIN = 1, -1, 0, 2


def _verdict(helps, harms):
    return np.where(helps, HELPS, np.where(harms, HARMS, NOTHING)).astype(np.int8)


def _successes(w, wo):
    """Per task successes with minus successes without, (evals, tasks), in units of 1/k."""
    return w.sum(axis=2, dtype=np.int64) - wo.sum(axis=2, dtype=np.int64)


# ---------------------------------------------------------------- SkillCheck d237183d, score.ts and hash.ts
SKILLCHECK_SEED = 1337
SKILLCHECK_ITERATIONS = 1000
HALF_CENT = 0.005      # a double x has toFixed(2) above "0.00" exactly when x >= the double 0.005


def lcg_indices(n, iterations, seed):
    """The generator of hash.ts in exact integers: floor(state / 2**32 * n), one row per resample."""
    state, flat = seed & 0xFFFFFFFF, []
    for _ in range(iterations*n):
        state = (state*1664525+1013904223) & 0xFFFFFFFF
        flat.append((state*n) >> 32)
    return np.array(flat).reshape(iterations, n)


def index_counts(index, n):
    """(resamples, n): how often each observation is drawn in each resample."""
    out = np.zeros((len(index), n), np.float32)
    np.add.at(out, (np.arange(len(index))[:, None], index), 1.0)
    return out


@lru_cache(maxsize=None)
def _skillcheck_matrix(n, iterations, seed):
    return index_counts(lcg_indices(n, iterations, seed), n)


def to_fixed2(x):
    """JavaScript Number(x.toFixed(2)): half away from zero on the exact binary value."""
    return float(Decimal(float(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def bounds_pp(totals, n):
    """2.5% and 97.5% quantiles of the resample means in percentage points, before rounding. totals: (resamples, evals)."""
    size = totals.shape[0]
    at = [(size-1)*q for q in (0.025, 0.975)]
    order = sorted({f(i) for i in at for f in (math.floor, math.ceil)})
    part = np.partition(totals, order, axis=0).astype(np.float64)
    out = []
    for i in at:
        lower, upper = math.floor(i), math.ceil(i)
        weight = i-lower
        out.append((part[lower]/n*(1-weight)+part[upper]/n*weight)*100)
    return out


def skillcheck_bounds(w, wo, seed=None, matrix=None):
    d = (w.astype(np.float32)-wo).reshape(len(w), -1)
    n = d.shape[1]
    if matrix is None:
        matrix = _skillcheck_matrix(n, SKILLCHECK_ITERATIONS, SKILLCHECK_SEED if seed is None else seed)
    return bounds_pp(matrix @ d.T, n)


def skillcheck(w, wo, seed=None):
    lo, hi = skillcheck_bounds(w, wo, seed)
    return _verdict(lo >= HALF_CENT, hi <= -HALF_CENT)


# ---------------------------------------------------------------- dotnet/skills 33c0c744, eng/vally-adapter/adapt.mjs
DOTNET_ALPHA = 0.05


def _log_factorial(n):
    total = 0.0
    for i in range(2, n+1):
        total += math.log(i)
    return total


def _log_choose(n, k):
    return _log_factorial(n)-_log_factorial(k)-_log_factorial(n-k)


def sign_test_p(wins, losses):
    """signTestPValue: one-sided exact binomial tail P(X >= wins)."""
    n = wins+losses
    if n == 0:
        return 1.0
    tail = 0.0
    for k in range(wins, n+1):
        tail += math.exp(_log_choose(n, k)+n*math.log(0.5))
    return min(1.0, tail)


@lru_cache(maxsize=None)
def _dotnet_table(tasks, alpha):
    return np.array([[w+l <= tasks and sign_test_p(w, l) <= alpha and w > l for l in range(tasks+1)]
                     for w in range(tasks+1)])


def dotnet(w, wo):
    """One vote per task from its trial majority, ties dropped. Says helps only."""
    vote = np.sign(np.sign(w.astype(np.int8)-wo).sum(axis=2))
    helps = _dotnet_table(w.shape[1], DOTNET_ALPHA)[(vote > 0).sum(axis=1), (vote < 0).sum(axis=1)]
    return _verdict(helps, np.zeros(len(w), bool))


# ---------------------------------------------------------------- vally-cli 0.23.0, compare-stats.js
VALLY_ALPHA = 0.05
EXACT_MAX_DISCORDANT = 25


def _erfc(x):
    z = abs(x)
    t = 1/(1+0.3275911*z)
    poly = t*(0.254829592+t*(-0.284496736+t*(1.421413741+t*(-1.453152027+t*1.061405429))))
    erf = 1-poly*math.exp(-z*z)
    return 1-(erf if x >= 0 else -erf)


def mcnemar_p(baseline_only, treatment_only):
    """None with no discordant pair."""
    n = baseline_only+treatment_only
    if n == 0:
        return None
    if n <= EXACT_MAX_DISCORDANT:
        tail = 0.0
        for i in range(min(baseline_only, treatment_only)+1):
            tail += math.exp(_log_choose(n, i)+n*math.log(0.5))
        return max(0.0, min(1.0, 2*tail))
    corrected = max(0, abs(baseline_only-treatment_only)-1)
    return max(0.0, min(1.0, _erfc(math.sqrt(corrected*corrected/n/2))))


@lru_cache(maxsize=None)
def _vally_table(pairs, alpha):
    def code(b, t):
        p = mcnemar_p(b, t) if b+t <= pairs else None
        if p is None or not p < alpha or b == t:
            return NOTHING
        return HELPS if t > b else HARMS
    return np.array([[code(b, t) for t in range(pairs+1)] for b in range(pairs+1)], np.int8)


def vally(w, wo):
    b = ((wo == 1) & (w == 0)).sum(axis=(1, 2))
    t = ((w == 1) & (wo == 0)).sum(axis=(1, 2))
    return _vally_table(w.shape[1]*w.shape[2], VALLY_ALPHA)[b, t]


# ---------------------------------------------------------------- agent-skill-eval c64a3842, analysis.py and runner.py
AGENT_SEED = 7
AGENT_ITERATIONS = 2000
AGENT_MIN_CASES = 20


@lru_cache(maxsize=None)
def _agent_matrix(tasks, iterations, seed):
    rng = random.Random(seed)
    index = np.array([[rng.randrange(tasks) for _ in range(tasks)] for _ in range(iterations)])
    return index_counts(index, tasks).astype(np.float64)


def agent_delta(k_with, k_without, k):
    """runner.py rounds each arm's pass rate and then the difference to 4 decimals."""
    return round(round(k_with/k, 4)-round(k_without/k, 4), 4)


def agent_bounds(w, wo):
    """The two order statistics of _bootstrap_delta, as exact sums of the doubles in units of 2**-54."""
    tasks, k = w.shape[1], w.shape[2]
    table = np.array([[int(agent_delta(a, b, k)*2**54) for b in range(k+1)] for a in range(k+1)], np.int64)
    units = table[w.sum(axis=2, dtype=np.int64), wo.sum(axis=2, dtype=np.int64)]
    matrix = _agent_matrix(tasks, AGENT_ITERATIONS, AGENT_SEED)
    total = ((matrix @ (units >> 27).T.astype(np.float64)).astype(np.int64) << 27) \
        + (matrix @ (units & (2**27-1)).T.astype(np.float64)).astype(np.int64)
    low, high = int(0.025*(AGENT_ITERATIONS-1)), int(0.975*(AGENT_ITERATIONS-1))
    total = np.partition(total, [low, high], axis=0)
    return total[low]/2**54/tasks, total[high]/2**54/tasks


def agent_skill_eval(w, wo):
    if w.shape[1] < AGENT_MIN_CASES:
        return np.zeros(len(w), np.int8)
    low, high = agent_bounds(w, wo)
    return _verdict(low > 0, high < 0)


# ---------------------------------------------------------------- skill-eval-harness 64bc5b2, effect_estimates.py
FLIP_ALPHA = 0.05


@lru_cache(maxsize=None)
def sign_flip_p(sizes, total):
    """Share of the sign patterns of the absolute differences whose |sum| reaches |total|, in exact integers."""
    ways = {0: 1}
    for size in sizes:
        new = {}
        for s, c in ways.items():
            for v in (s-size, s+size):
                new[v] = new.get(v, 0)+c
        ways = new
    return sum(c for s, c in ways.items() if abs(s) >= abs(total))/2**len(sizes)


def harness(w, wo):
    t = _successes(w, wo)
    out = np.zeros(len(t), np.int8)
    rows = np.sort(np.abs(t), axis=1)
    keys = np.concatenate([rows, t.sum(axis=1, keepdims=True)], axis=1)
    unique, back = np.unique(keys, axis=0, return_inverse=True)
    code = np.array([0 if sign_flip_p(tuple(int(v) for v in u[:-1] if v), int(u[-1])) > FLIP_ALPHA
                     else int(np.sign(u[-1])) for u in unique], np.int8)
    out[:] = code[back.ravel()]
    return out


# ---------------------------------------------------------------- NVIDIA SkillEvaluator 54511aa, constants.py
NVIDIA_PASS = (5, 100)       # TIER3_LIFT_PASS_THRESHOLD = 0.05
NVIDIA_FAIL = (-10, 100)     # TIER3_LIFT_FAIL_THRESHOLD = -0.10


def nvidia(w, wo):
    total = _successes(w, wo).sum(axis=1)
    n = w.shape[1]*w.shape[2]
    return _verdict(total*NVIDIA_PASS[1] >= NVIDIA_PASS[0]*n, total*NVIDIA_FAIL[1] <= NVIDIA_FAIL[0]*n)


def any_difference(w, wo):
    total = _successes(w, wo).sum(axis=1)
    return _verdict(total > 0, total < 0)


# ---------------------------------------------------------------- paired t, passrate_diff of tools/skill_eval_stats.py, at 6612e34 (then tools/evalstats.py)
def t_bounds(w, wo, level=0.95):
    """lo, hi, defined. Zero spread of the task differences is tested on the integers."""
    t = _successes(w, wo)
    tasks, k = t.shape[1], w.shape[2]
    total, squares = t.sum(axis=1), (t*t).sum(axis=1)
    spread = tasks*squares-total*total
    mean = total/(tasks*k)
    se = np.sqrt(spread/(tasks*(tasks-1)))/k/math.sqrt(tasks)
    half = stats.t.ppf(1-(1-level)/2, tasks-1)*se
    return mean-half, mean+half, spread > 0


def paired_t(w, wo):
    lo, hi, defined = t_bounds(w, wo)
    return _verdict(defined & (lo > 0), defined & (hi < 0))


# ---------------------------------------------------------------- evalstats bf7beee9: the reading of its interval
def read_interval(ci_low, ci_high):
    ci_low, ci_high = np.asarray(ci_low, float), np.asarray(ci_high, float)
    return _verdict(ci_low > 0, ci_high < 0)


# ---------------------------------------------------------------- part J candidates
J_ALPHA = 0.05
NO_GAIN_BAR = 0.10
NO_GAIN_LEVEL = 0.90


@lru_cache(maxsize=None)
def _two_sided_sign_table(tasks, alpha):
    def code(w, l):
        if w+l > tasks or w == l or min(1.0, 2*sign_test_p(max(w, l), min(w, l))) > alpha:
            return NOTHING
        return HELPS if w > l else HARMS
    return np.array([[code(w, l) for l in range(tasks+1)] for w in range(tasks+1)], np.int8)


def sign_two_sided(w, wo):
    t = _successes(w, wo)
    return _two_sided_sign_table(t.shape[1], J_ALPHA)[(t > 0).sum(axis=1), (t < 0).sum(axis=1)]


def _with_no_gain(code, w, wo):
    _, hi, defined = t_bounds(w, wo, NO_GAIN_LEVEL)
    return np.where((code == NOTHING) & defined & (hi < NO_GAIN_BAR), NO_GAIN, code).astype(np.int8)


def j_paired_t(w, wo):
    return _with_no_gain(paired_t(w, wo), w, wo)


def j_sign_flip(w, wo):
    return _with_no_gain(harness(w, wo), w, wo)


def j_sign_test(w, wo):
    return _with_no_gain(sign_two_sided(w, wo), w, wo)


RULES = {"skillcheck": skillcheck, "dotnet": dotnet, "vally": vally, "agent_skill_eval": agent_skill_eval,
         "harness": harness, "nvidia": nvidia, "any_difference": any_difference, "paired_t": paired_t}
J_CANDIDATES = {"j1_paired_t": j_paired_t, "j2_sign_flip": j_sign_flip, "j3_sign_test": j_sign_test}


# ---------------------------------------------------------------- "cannot speak"
def records_from_differences(diffs, k):
    """(records, tasks) integer differences -> w, wo trial arrays with those task differences."""
    trial = np.arange(k)[None, None, :]
    return (trial < np.clip(diffs, 0, None)[:, :, None]).astype(np.int8), \
        (trial < np.clip(-diffs, 0, None)[:, :, None]).astype(np.int8)


@lru_cache(maxsize=None)
def can_speak(name, tasks, k):
    """Whether any record of this size gets helps or harms. A paired t needs some spread, so for it every multiset
    of task differences is tried; for the other rules the two one-sided records are the best possible."""
    rule = {**RULES, **J_CANDIDATES}[name]
    if name in ("paired_t", "j1_paired_t"):
        records = itertools.combinations_with_replacement(range(-k, k+1), tasks)
    else:
        records = [(k,)*tasks, (-k,)*tasks]
    records = iter(records)
    while True:
        chunk = list(itertools.islice(records, 20000))
        if not chunk:
            return False
        code = rule(*records_from_differences(np.array(chunk), k))
        if np.isin(code, (HELPS, HARMS)).any():
            return True


# ---------------------------------------------------------------- meanWithCi of compare-stats.js, the July 2026 dotnet gate
T95 = (12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
       2.201, 2.179, 2.16, 2.145, 2.131, 2.12, 2.11, 2.101, 2.093, 2.086)


def _critical95(df):
    if df <= len(T95):
        return T95[df-1]
    z = 1.959963984540054
    z2 = z*z
    g1 = z*(z2+1)/4
    g2 = z*(5*z2*z2+16*z2+3)/96
    g3 = z*(3*z2*z2*z2+19*z2*z2+17*z2-15)/384
    return z+g1/df+g2/(df*df)+g3/(df*df*df)


def mean_with_ci(values):
    """(mean, ci low, ci high)."""
    n = len(values)
    mean = 0.0
    for v in values:                       # plain left-to-right addition, as reduce() does
        mean += v
    mean /= n
    if n < 2:
        return mean, mean, mean
    spread = 0.0
    for v in values:
        spread += (v-mean)**2
    margin = _critical95(n-1)*(math.sqrt(spread/(n-1))/math.sqrt(n))
    return mean, mean-margin, mean+margin
