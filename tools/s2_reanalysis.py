"""Reanalysis of a skills benchmark: do skills lower the pass rate on more tasks than one shared effect explains?

numpy and scipy only. Rows are one trial each (see docs/S2.md):
{"setup": str, "condition": "no-skills"|"with-skills"|other, "task": str, "source": str,
 "reward": float|null, "error": str|null, "verifier_error": str|null}

  python tools/s2_reanalysis.py analyse --rows data/s2-rows-primary.jsonl.gz --seed 20261122 [--B 1999 --M 19999] [--out result.json]
  python tools/s2_reanalysis.py simulate --out rows.jsonl --seed 1 [--tasks 87 --setups 30 --trials 5 --heterogeneity 0.0]
"""
import sys
sys.dont_write_bytecode = True
import argparse
import gzip
import importlib.util
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

ARMS = ("no-skills", "with-skills")
ALPHA = 0.05
PAPER_NEGATIVES = 16
REPRO_BAND = (13, 19)          # reproduction criterion: 16 plus or minus 3 negative tasks
PAPER_SOURCE = "paper-v1"      # setups whose source tag contains this form the paper subset
MIN_MEDIAN_TRIALS = 3          # below this the analysis is descriptive only
SUCCESS_REWARD = 1.0           # success means reward >= 1.0


# ---------------------------------------------------------------- data
def read_lines(path):
    path = Path(path)
    text = gzip.open(path, "rt", encoding="utf-8").read() if path.suffix == ".gz" else path.read_text(encoding="utf-8")
    return text.splitlines()


def load_rows(path):
    rows = [json.loads(l) for l in read_lines(path) if l.strip()]
    kept, excluded = [], 0
    for r in rows:
        if r["condition"] not in ARMS:
            continue
        if r.get("verifier_error") is not None or r.get("reward") is None:
            excluded += 1                       # infrastructure failure: excluded and counted
            continue
        kept.append(r)
    return kept, excluded


def cells(rows):
    """(setup, task) -> arm -> [successes, trials], over cells with both arms present."""
    c = defaultdict(lambda: {a: [0, 0] for a in ARMS})
    for r in rows:
        x = c[(r["setup"], r["task"])][r["condition"]]
        x[0] += 1 if (r.get("error") is None and r["reward"] >= SUCCESS_REWARD) else 0
        x[1] += 1
    return {k: v for k, v in c.items() if v[ARMS[0]][1] > 0 and v[ARMS[1]][1] > 0}


def arrays(cs):
    keys = sorted(cs)
    tasks = sorted({t for _, t in keys})
    tix = {t: i for i, t in enumerate(tasks)}
    k1 = np.array([cs[k][ARMS[1]][0] for k in keys], float); n1 = np.array([cs[k][ARMS[1]][1] for k in keys], float)
    k0 = np.array([cs[k][ARMS[0]][0] for k in keys], float); n0 = np.array([cs[k][ARMS[0]][1] for k in keys], float)
    ti = np.array([tix[t] for _, t in keys])
    return dict(keys=keys, tasks=tasks, ti=ti, k1=k1, n1=n1, k0=k0, n0=n0)


# ---------------------------------------------------------------- estimators
def mh_log_or(k1, n1, k0, n0):
    """Mantel-Haenszel common log odds ratio across cells (with-skills against no-skills)."""
    n = n1+n0
    num = np.sum(k1*(n0-k0)/n)
    den = np.sum(k0*(n1-k1)/n)
    if num <= 0 or den <= 0:
        return float("nan")
    return float(math.log(num/den))


def task_effects(A):
    """Per task: pooled with-skills and no-skills pass rates (trial-weighted over setups), negative flag,
    and an inverse-variance pooled log-odds difference with 0.5 continuity correction."""
    T = len(A["tasks"])
    s1 = np.bincount(A["ti"], A["k1"], T); t1 = np.bincount(A["ti"], A["n1"], T)
    s0 = np.bincount(A["ti"], A["k0"], T); t0 = np.bincount(A["ti"], A["n0"], T)
    negative = s1/t1 < s0/t0
    p1 = (A["k1"]+0.5)/(A["n1"]+1); p0 = (A["k0"]+0.5)/(A["n0"]+1)
    d = np.log(p1/(1-p1))-np.log(p0/(1-p0))
    v = 1/(A["k1"]+0.5)+1/(A["n1"]-A["k1"]+0.5)+1/(A["k0"]+0.5)+1/(A["n0"]-A["k0"]+0.5)
    w = 1/v
    dt = np.bincount(A["ti"], w*d, T)/np.bincount(A["ti"], w, T)
    vt = 1/np.bincount(A["ti"], w, T)
    return dict(negative=negative, n_negative=int(negative.sum()), d=dt, v=vt)


def task_bootstrap(A, B, rng):
    """Task-cluster bootstrap of the MH pooled effect: resample tasks, keep every setup's cell of a drawn task.
    Tasks and setups are crossed; setup intercepts are absorbed by stratifying on the (setup, task) cell."""
    T = len(A["tasks"])
    out = np.empty(B)
    for b in range(B):
        w = np.bincount(rng.integers(0, T, T), minlength=T)[A["ti"]].astype(float)
        n = A["n1"]+A["n0"]
        num = np.sum(w*A["k1"]*(A["n0"]-A["k0"])/n); den = np.sum(w*A["k0"]*(A["n1"]-A["k1"])/n)
        out[b] = math.log(num/den) if num > 0 and den > 0 else np.nan
    return out


def null_cdf(A, theta):
    """Per cell, the CDF of the with-skills success count given the cell's margins (trials per arm and total
    successes) under a common odds ratio exp(theta): Fisher's noncentral hypergeometric distribution.
    Returns (lowest support value per cell, CDF rows padded with 1.0)."""
    n1, n0 = A["n1"].astype(int), A["n0"].astype(int)
    K = (A["k1"]+A["k0"]).astype(int)
    lo, hi = np.maximum(0, K-n0), np.minimum(n1, K)
    width = int((hi-lo).max())+1 if len(K) else 1
    x = lo[:, None]+np.arange(width)[None, :]
    pmf = stats.nchypergeom_fisher.pmf(x, (n1+n0)[:, None], n1[:, None], K[:, None], math.exp(theta))
    pmf = np.where(x <= hi[:, None], np.nan_to_num(pmf), 0.0)
    cdf = np.cumsum(pmf, axis=1)
    cdf /= cdf[:, -1:]
    cdf[:, -1] = 1.0                            # guard against rounding: the last support point always closes the CDF
    return lo, cdf


def null_negatives(A, theta, M, rng):
    """Shared-effect null, conditional on each cell's margins: the with-skills success count of every (setup, task)
    cell is drawn from Fisher's noncentral hypergeometric distribution at odds ratio exp(theta), and the no-skills
    count is the cell's total successes minus that draw. Returns the count of negative tasks in each of M datasets."""
    T = len(A["tasks"])
    lo, cdf = null_cdf(A, theta)
    K = A["k1"]+A["k0"]
    t1, t0 = np.bincount(A["ti"], A["n1"], T), np.bincount(A["ti"], A["n0"], T)
    counts = np.empty(M, int)
    for m in range(M):
        k1 = lo+(cdf < rng.random(len(lo))[:, None]).sum(axis=1)
        s1 = np.bincount(A["ti"], k1, T)/t1
        s0 = np.bincount(A["ti"], K-k1, T)/t0
        counts[m] = int(np.sum(s1 < s0))
    return counts


def null_negatives_registered(A, theta, M, rng):
    """The pre-registered shared-effect null (commit 041ebbe9): every cell keeps its trial counts and its no-skills
    rate (from the data, 0.5-corrected); the with-skills rate is the no-skills rate shifted by theta, and both arms
    are binomial draws. Returns the count of negative tasks in each of M simulated datasets."""
    p0 = (A["k0"]+0.5)/(A["n0"]+1)
    p1 = 1/(1+np.exp(-(np.log(p0/(1-p0))+theta)))
    T = len(A["tasks"])
    counts = np.empty(M, int)
    for m in range(M):
        k1 = rng.binomial(A["n1"].astype(int), p1); k0 = rng.binomial(A["n0"].astype(int), p0)
        s1 = np.bincount(A["ti"], k1, T)/np.bincount(A["ti"], A["n1"], T)
        s0 = np.bincount(A["ti"], k0, T)/np.bincount(A["ti"], A["n0"], T)
        counts[m] = int(np.sum(s1 < s0))
    return counts


NULLS = {"conditional": null_negatives, "registered": null_negatives_registered}


def mc_p(null, observed):
    """One-sided Monte Carlo p, (1 + #{null >= observed}) / (M + 1), and whether it sits at its floor 1 / (M + 1)."""
    hits = int(np.sum(np.asarray(null) >= observed))
    return (1+hits)/(len(null)+1), hits == 0


def secondary_hierarchical(d, v, prior_mu_sd, prior_tau_sd):
    """Normal-normal model on task effects, d_t ~ N(mu, v_t + tau^2), mu ~ N(0, prior_mu_sd^2),
    tau ~ half-normal(prior_tau_sd); posterior on a grid. Returns the posterior mean and 95% interval of mu,
    the posterior median of tau and P(tau > 0.25)."""
    mus = np.linspace(-3, 3, 1201); taus = np.linspace(0, 3, 601)
    MU, TA = np.meshgrid(mus, taus, indexing="ij")
    ll = np.zeros_like(MU)
    for dt, vt in zip(d, v):
        s2 = vt+TA**2
        ll += -0.5*np.log(s2)-0.5*(dt-MU)**2/s2
    lp = ll-0.5*(MU/prior_mu_sd)**2-0.5*(TA/prior_tau_sd)**2
    post = np.exp(lp-lp.max()); post /= post.sum()
    pm = post.sum(axis=1); pt = post.sum(axis=0)
    cm = np.cumsum(pm); ct = np.cumsum(pt)
    return dict(mu_mean=float(np.sum(mus*pm)), mu_interval=[float(mus[np.searchsorted(cm, 0.025)]), float(mus[np.searchsorted(cm, 0.975)])],
                tau_median=float(taus[np.searchsorted(ct, 0.5)]), p_tau_above_0_25=float(pt[taus > 0.25].sum()),
                prior=dict(mu_sd=prior_mu_sd, tau_half_normal_sd=prior_tau_sd))


# ---------------------------------------------------------------- analysis
def analyse(rows_path, seed, B, M, null="conditional"):
    """null: "conditional" (the post-hoc default, docs/S2.md) or "registered" (the pre-registered binomial null)."""
    null_fn = NULLS[null]
    print("statsmodels importable:", importlib.util.find_spec("statsmodels") is not None,
          "(the method is the numpy task-cluster bootstrap either way)")
    rows, excluded = load_rows(rows_path)
    cs = cells(rows)
    A = arrays(cs)
    pairs = np.minimum(A["n1"], A["n0"])
    median_trials = float(np.median(pairs)) if len(pairs) else 0.0
    out = dict(rows=len(rows), excluded_infrastructure=excluded, cells=len(cs), tasks=len(A["tasks"]),
               setups=len({s for s, _ in A["keys"]}), median_trials_per_arm=median_trials, seed=seed, B=B, M=M)
    # reproduction check on the paper subset
    paper_rows = [r for r in rows if PAPER_SOURCE in r.get("source", "")]
    pc = cells(paper_rows)
    if pc:
        P = arrays(pc)
        n_neg_paper = task_effects(P)["n_negative"]
    else:
        n_neg_paper = None
    reproduced = n_neg_paper is not None and REPRO_BAND[0] <= n_neg_paper <= REPRO_BAND[1]
    out["reproduction"] = dict(paper_subset_cells=len(pc), negative_tasks=n_neg_paper, band=list(REPRO_BAND),
                               paper_value=PAPER_NEGATIVES, reproduced=reproduced)
    if median_trials < MIN_MEDIAN_TRIALS:
        out["abort"] = f"median trials per arm per cell {median_trials} is below {MIN_MEDIAN_TRIALS}: descriptive only"
        out["verdict"] = "DESCRIPTIVE ONLY"
        return out
    rng = np.random.default_rng(np.random.SeedSequence([seed, 1]))
    theta = mh_log_or(A["k1"], A["n1"], A["k0"], A["n0"])
    boot = task_bootstrap(A, B, rng)
    ok = boot[np.isfinite(boot)]
    te = task_effects(A)
    null = null_fn(A, theta, M, np.random.default_rng(np.random.SeedSequence([seed, 2])))
    p, floor = mc_p(null, te["n_negative"])
    out["primary"] = dict(shared_log_odds=theta, odds_ratio=math.exp(theta),
                          interval_95=[float(np.quantile(ok, 0.025)), float(np.quantile(ok, 0.975))],
                          bootstrap_defined=int(ok.size))
    out["negatives"] = dict(observed=te["n_negative"], null_mean=float(null.mean()),
                            null_95th=float(np.quantile(null, 0.95)), p_one_sided=p, p_is_floor=floor, alpha=ALPHA)
    out["secondary"] = secondary_hierarchical(te["d"], te["v"], 1.0, 0.5)
    out["sensitivity"] = secondary_hierarchical(te["d"], te["v"], 2.5, 1.0)
    more = p < ALPHA
    if reproduced:
        out["verdict"] = ("REPRODUCED; MORE NEGATIVE TASKS THAN A SHARED EFFECT PRODUCES" if more
                          else "REPRODUCED; NEGATIVE TASKS CONSISTENT WITH A SHARED EFFECT")
    else:
        out["verdict"] = ("NOT REPRODUCED; MORE NEGATIVE TASKS THAN A SHARED EFFECT PRODUCES" if more
                          else "NOT REPRODUCED; NEGATIVE TASKS CONSISTENT WITH A SHARED EFFECT")
    return out


# ---------------------------------------------------------------- simulation (same schema, no benchmark values)
def simulate(out, seed, tasks, setups, trials, heterogeneity, theta=0.3):
    rng = np.random.default_rng(seed)
    base = rng.normal(0.0, 1.5, tasks)          # task difficulty on the log-odds scale
    skill = rng.normal(0.0, 0.8, setups)        # setup strength
    slope = rng.normal(0.0, heterogeneity, tasks)
    lines = []
    for s in range(setups):
        src = "src-paper-v1" if s < setups//3 else "src-sim"
        for t in range(tasks):
            for arm in ARMS:
                eta = base[t]+skill[s]+(theta+slope[t] if arm == "with-skills" else 0.0)
                p = 1/(1+math.exp(-eta))
                for j in range(trials):
                    reward = 1.0 if rng.random() < p else float(rng.choice([0.0, 0.5]))
                    lines.append(json.dumps(dict(setup=f"sim-harness|sim-model-{s:02d}", condition=arm, task=f"task-{t:03d}",
                                                 trial=f"{t:03d}-{s:02d}-{arm}-{j}", source=src, reward=reward,
                                                 error=None, verifier_error=None)))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text("\n".join(lines)+"\n", encoding="utf-8", newline="\n")
    print("simulated rows", len(lines), "seed", seed, "tasks", tasks, "setups", setups, "trials", trials, "heterogeneity", heterogeneity)


def main(argv=None):
    a = argparse.ArgumentParser()
    s = a.add_subparsers(dest="cmd", required=True)
    m = s.add_parser("simulate"); m.add_argument("--out", required=True); m.add_argument("--seed", type=int, required=True)
    m.add_argument("--tasks", type=int, default=87); m.add_argument("--setups", type=int, default=30)
    m.add_argument("--trials", type=int, default=5); m.add_argument("--heterogeneity", type=float, default=0.0)
    n = s.add_parser("analyse"); n.add_argument("--rows", required=True); n.add_argument("--seed", type=int, required=True)
    n.add_argument("--B", type=int, default=1999); n.add_argument("--M", type=int, default=19999)
    n.add_argument("--out", help="also write the result JSON here")
    x = a.parse_args(argv)
    if x.cmd == "simulate":
        simulate(x.out, x.seed, x.tasks, x.setups, x.trials, x.heterogeneity)
    else:
        text = json.dumps(analyse(x.rows, x.seed, x.B, x.M), indent=1, sort_keys=True)
        print(text)
        if x.out:
            Path(x.out).write_text(text+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
