"""Part I: skill-placebo main run. Reads its records only. The statistics are this repository's own code,
except evalstats, which runs in its own environment.

  uv run python -m scripts.replay_i          (needs the v0.1.0 agent logs extracted under out/placebo_logs/x)

Cost and pass follow METHOD.md sections 7 and 8 of the pinned commit; the cost-ratio interval follows its section 9.
"""
import itertools
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from replay import draws, rules
from scripts import replay_common as common

sys.path.insert(0, str(common.ROOT/"tools"))
import skill_eval_stats as repo

SOURCE = common.THIRD/"placebo"/"results"/"main"
LOGS = common.ROOT/"out"/"placebo_logs"/"x"/"v1-claude-code-main"/"trials"
PRICE = dict(uncached=4.00, cached=0.20, cache_write=5.00, output=20.00)     # claude-opus-5-5, its METHOD.md prices
INFRA = {"AgentSetupTimeoutError", "EnvironmentStartTimeoutError", "HealthcheckError", "SandboxBuildFailedError",
         "AddTestsDirError"}
JOB = re.compile(r"^b\d+-\d+__claude-code__(?P<arm>.+?)__")


def load(path):
    try:
        return json.loads(Path("\\\\?\\"+str(path.resolve())).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def trials():
    """arm -> task -> [(cost in USD, passed)] in job order, and the number of records without a trajectory."""
    out, missing = {}, 0
    root = Path("\\\\?\\"+str((SOURCE/"claude-code"/"trials").resolve()))
    for result in sorted(root.glob("*/*/*/result.json")):
        directory = result.parent
        relative = directory.relative_to(root)
        r = load(Path(str(result)[4:]))
        if not r.get("task_name"):
            continue
        arm = JOB.match(relative.parts[1]).group("arm")
        exception = (r.get("exception_info") or {}).get("exception_type")
        reward = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
        rerun = load(Path(str(directory)[4:])/"verifier_rerun.json")
        if exception in ("VerifierTimeoutError", "RewardFileNotFoundError") and rerun.get("outcome") == "rerun within timeout":
            reward = rerun.get("reward")
        if exception == "AgentTimeoutError":
            passed = False
        elif reward is None:
            if exception in INFRA:
                continue
            passed = False
        else:
            passed = float(reward) >= 1.0
        trajectory = load(LOGS/relative/"agent"/"trajectory.json")
        missing += not trajectory
        extra = (trajectory.get("final_metrics") or {}).get("extra") or {}
        write = extra.get("total_cache_creation_input_tokens") or extra.get("total_cache_write_input_tokens") or 0
        a = r.get("agent_result") or {}
        n_in, cached, n_out = (a.get(k) or 0 for k in ("n_input_tokens", "n_cache_tokens", "n_output_tokens"))
        cost = (max(0, n_in-cached-write)*PRICE["uncached"]+cached*PRICE["cached"]+write*PRICE["cache_write"]
                + n_out*PRICE["output"])/1e6
        out.setdefault(arm, {}).setdefault(r["task_name"], []).append((cost, passed))
    return out, missing


def per_task(arm, tasks):
    return (np.array([sum(c for c, _ in arm[t]) for t in tasks]), np.array([sum(p for _, p in arm[t]) for t in tasks]),
            np.array([len(arm[t]) for t in tasks]))


def compare(treat, control):
    tasks = sorted(set(treat) & set(control))
    ct, pt, nt = per_task(treat, tasks)
    cc, pc, nc = per_task(control, tasks)
    index = np.random.default_rng(20260925).integers(0, len(tasks), size=(10000, len(tasks)))
    ratios = (ct[index].sum(1)/nt[index].sum(1))/(cc[index].sum(1)/nc[index].sum(1))
    diffs = (pt[index].sum(1)/nt[index].sum(1)-pc[index].sum(1)/nc[index].sum(1))*100
    return tasks, dict(ratio=float(ct.sum()/nt.sum()/(cc.sum()/nc.sum())),
                       ratio_interval=np.quantile(ratios, [0.025, 0.975]).tolist(),
                       diff_pp=float(pt.sum()/nt.sum()-pc.sum()/nc.sum())*100,
                       diff_interval_pp=np.quantile(diffs, [0.025, 0.975]).tolist())


def repository_interval(treat, control, tasks, number):
    """tools/skill_eval_stats.py: ratio of aggregate cost per success, BCa over tasks."""
    ct, pt, _ = per_task(treat, tasks)
    cc, pc, _ = per_task(control, tasks)
    out = repo.ratio_cps(ct, cc, pt, pc, rng=draws.rng("I", number))
    return {k: v for k, v in out.items() if k in ("defined", "interval_defined", "ratio", "point", "ratio_interval", "reason")}


def rule_verdicts(pairs):
    """Section 4 rules on each placebo pair: w and wo are (tasks, trials) of pass or fail."""
    counts, records, sizes = {}, [], []
    for w, wo in pairs:
        records.append(dict(w=w.tolist(), wo=wo.tolist()))
        for name, rule in rules.RULES.items():
            row = counts.setdefault(name, dict(helps=0, harms=0, nothing=0, cannot_speak=0))
            if not rules.can_speak(name, *w.shape):
                row["cannot_speak"] += 1
                continue
            code = int(rule(w[None], wo[None])[0])
            row["helps" if code == 1 else "harms" if code == -1 else "nothing"] += 1
    with tempfile.TemporaryDirectory() as d:
        inp, outp = Path(d)/"in.json", Path(d)/"out.json"
        inp.write_text(json.dumps(records))
        subprocess.run([common.env_python("evalstats"), "-I", str(common.ROOT/"scripts"/"replay_evalstats.py"),
                        str(inp), str(outp)], check=True, env=common.clean_environment())
        row = counts.setdefault("evalstats", dict(helps=0, harms=0, nothing=0, cannot_speak=0, errors=0))
        for s in json.loads(outp.read_text()):
            if s.get("error") == "InsufficientItemsError":
                row["cannot_speak"] += 1
                continue
            row["errors"] += "error" in s
            code = 0 if "error" in s else int(rules.read_interval(s["ci_low"], s["ci_high"]))
            row["helps" if code == 1 else "harms" if code == -1 else "nothing"] += 1
    return counts


def main():
    arms, missing = trials()
    published = json.loads((SOURCE/"claude-code.json").read_text(encoding="utf-8"))["comparisons"]
    placebos = sorted(a for a in arms if a.startswith("placebo"))
    # check 1: the comparisons among the placebo arms
    comparisons, pairs = [], []
    for a, b in itertools.combinations(placebos, 2):
        tasks, c = compare(arms[a], arms[b])
        comparisons.append(dict(c, pair=f"{a} vs {b}", tasks=len(tasks)))
        k = min(min(len(arms[x][t]) for t in tasks) for x in (a, b))
        assert all(len(arms[x][t]) == k for x in (a, b) for t in tasks), "unequal trials per task"
        pairs.append(tuple(np.array([[p for _, p in arms[x][t]] for t in tasks], np.int8) for x in (a, b)))
    check1 = dict(placebo_arms=len(placebos), comparisons=len(comparisons),
                  cost_ratio_interval_excludes_1=sum(not c["ratio_interval"][0] <= 1 <= c["ratio_interval"][1]
                                                     for c in comparisons),
                  pass_difference_interval_excludes_0=sum(not c["diff_interval_pp"][0] <= 0 <= c["diff_interval_pp"][1]
                                                          for c in comparisons),
                  rules_on_pass_or_fail=rule_verdicts(pairs), detail=comparisons)
    # check 2: their cost ratios, and this repository's interval beside them
    skills, repo_excludes = {}, 0
    for number, (skill, theirs) in enumerate(sorted(published.items()), 1):
        treat, control = arms[f"skill-{skill}"], arms[theirs["placebo"]]
        tasks, c = compare(treat, control)
        skills[skill] = dict(placebo=theirs["placebo"], published_ratio=theirs["ratio"],
                             published_interval=theirs["ratio_ci"], ratio=c["ratio"], interval=c["ratio_interval"],
                             repository=repository_interval(treat, control, tasks, number))
    s = skills["superpowers"]
    ok = all(abs(x-y) <= 0.01 for x, y in zip([s["ratio"], *s["interval"]], (0.98, 0.91, 1.06)))
    line = (f"{'match' if ok else 'mismatch'}: superpowers cost ratio {s['ratio']:.3f} "
            f"[{s['interval'][0]:.3f}, {s['interval'][1]:.3f}] against 0.98 [0.91, 1.06]")
    common.write("I", line, dict(trials={a: sum(map(len, t.values())) for a, t in arms.items()},
                                 trials_without_trajectory=missing, placebo_pairs=check1, skills=skills),
                 dict(commit="caeb74c060f5c9523d101abc926b5a309f85d693", logs_sha256="306ff51dff39426ec88ab0e2197ac7b6834769b2bb25ca952683cdf1b793443b"))


if __name__ == "__main__":
    main()
