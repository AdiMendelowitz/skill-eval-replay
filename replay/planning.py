"""Planning figures of docs/PREREG.md section 6."""
import math

import numpy as np

from replay import draws

BOOTSTRAPS = 2000


def per_task(pool):
    """d_t, v_t and the run variance term of each task."""
    p0, p1 = pool.k0/pool.n0, pool.k1/pool.n1
    q0, q1 = p0*(1-p0), p1*(1-p1)
    return (p1-p0, q0/(pool.n0-1)+q1/(pool.n1-1), q0*pool.n0/(pool.n0-1)+q1*pool.n1/(pool.n1-1))


def figures(pool):
    d, v, run = per_task(pool)
    gen = draws.rng("planning", pool.number)
    index = gen.integers(0, len(d), (BOOTSTRAPS, len(d)))
    tau2 = max(0.0, float(d.var(ddof=1)-v.mean()))
    tau2_boot = np.maximum(0.0, d[index].var(axis=1, ddof=1)-v[index].mean(axis=1))
    sigma2_boot = run[index].mean(axis=1)
    return dict(tasks=len(d), sigma2=float(run.mean()), sigma2_interval=np.quantile(sigma2_boot, [0.025, 0.975]).tolist(),
                tau2=tau2, tau2_interval=np.quantile(tau2_boot, [0.025, 0.975]).tolist(),
                spread=dict(zip(("low", "central", "high"),
                                (math.sqrt(x) for x in (np.quantile(tau2_boot, 0.025), tau2,
                                                        np.quantile(tau2_boot, 0.975))))))


def mean_difference_variance(tau2, sigma2, T, K):
    return (tau2+sigma2/K)/T


def best_repeats(c_task, c_run, sigma2, tau2):
    """Repeats per arm that minimise the variance per unit of cost; None when tau2 is 0 (no limit)."""
    if tau2 <= 0:
        return None
    k = math.sqrt(c_task*sigma2/(c_run*tau2))
    lower = max(1, math.floor(k))
    cost = lambda K: (c_task+c_run*K)*(tau2+sigma2/K)
    return min(lower, lower+1, key=cost)


def pool_check(pool, evals=10000):
    """Replay variance against the finite-pool formula on the tasks with exactly 3 usable trials in each arm."""
    exact = pool.subset((pool.n0 == 3) & (pool.n1 == 3))
    out = dict(tasks=len(exact), rows=[], left_out=[])
    if len(exact) < 2:
        out["left_out"].append("fewer than 2 tasks")
        return out
    d, _, run = per_task(exact)
    var_d, sigma2, N = float(d.var(ddof=1)), float(run.mean()), len(d)
    for T in range(1, N//2+1):
        for K in draws.TRIALS:
            expected = (var_d*(1-T/N)+sigma2*(1/K-1/3))/T
            if expected <= 0:
                out["left_out"].append(f"T={T} K={K}: the formula gives 0")
                continue
            cell = (T-1)*len(draws.TRIALS)+K          # cell 0 is the bootstrap's
            w, wo, _ = draws.real(draws.rng("planning", pool.number, cell), exact, evals, T, K)
            difference = (w.sum(axis=(1, 2), dtype=np.int64)-wo.sum(axis=(1, 2), dtype=np.int64))/(T*K)
            got = float(difference.var(ddof=1))
            out["rows"].append(dict(T=T, K=K, expected=expected, replay=got, ratio=got/expected))
    return out
