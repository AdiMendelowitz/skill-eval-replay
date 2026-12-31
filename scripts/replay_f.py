"""Part F: the pinned evalstats. Reproduction of its Table 6 cell, and its default comparison on the core run's evals.

  uv run python -m scripts.replay_f          (needs out/envs/evalstats and out/f_repro/cells.json)

Reproduction run first, repeated until it prints DONE (scripts/replay_f_harness.py):
  <evalstats python> scripts/replay_f_harness.py out/third_party/evalstats out/f_repro/cells.json 500

The evals are those of the core run (same seeds, scripts.replay_run.evals_for). For binary scores the interval of
the pinned version is a function of the number of tasks and three sums over tasks: the run differences, their squares,
and the discordant runs. One record per distinct triple is scored, and a second, different one checks the reduction.
"""
import json
import pickle
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from replay import draws, planning, rules
from scripts import replay_common as common, replay_run

CELLS = ((18, 1), (20, 1), (20, 3))
CHECK_EVALS = 200
PROCESSES = 3
SAVED = common.ROOT/"out"/"parts"/"f_scores.json"      # record -> answer, so that a stopped run resumes
BATCH = 1500


def keys_of(w, wo):
    d = w.sum(axis=2, dtype=np.int64)-wo.sum(axis=2, dtype=np.int64)
    u = np.abs(w.astype(np.int64)-wo).sum(axis=2)
    T, k = w.shape[1], w.shape[2]
    return (((T*10+k)*1000+d.sum(1)+500)*10000+(d*d).sum(1))*1000+u.sum(1), d.sum(1)/(T*k)


def patterns_of(w, wo):
    """Per eval the sorted per-task trial patterns: the set of per-task results."""
    bits = np.concatenate([w, wo], axis=2).astype(np.int64)
    return np.sort(bits @ (1 << np.arange(bits.shape[2])), axis=1)


def score_now(records):
    chunks = [records[i::PROCESSES] for i in range(PROCESSES)]

    def one(chunk):
        with tempfile.TemporaryDirectory() as d:
            inp, outp = Path(d)/"in.json", Path(d)/"out.json"
            inp.write_text(json.dumps(chunk), encoding="utf-8")
            subprocess.run([common.env_python("evalstats"), "-I", str(common.ROOT/"scripts"/"replay_evalstats.py"),
                            str(inp), str(outp)], check=True, env=common.clean_environment())
            return json.loads(outp.read_text(encoding="utf-8"))

    out = [None]*len(records)
    with ThreadPoolExecutor(PROCESSES) as executor:
        for i, part in enumerate(executor.map(one, chunks)):
            out[i::PROCESSES] = part
    return out


def score(records):
    """score_now in batches, keeping every answer on disk under the record itself."""
    saved = json.loads(SAVED.read_text(encoding="utf-8")) if SAVED.exists() else {}
    texts = [json.dumps(r) for r in records]
    todo = sorted({t for t in texts if t not in saved})
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i+BATCH]
        saved.update(zip(batch, score_now([json.loads(t) for t in batch])))
        SAVED.parent.mkdir(parents=True, exist_ok=True)
        temporary = SAVED.with_suffix(".tmp")
        temporary.write_text(json.dumps(saved), encoding="utf-8")
        temporary.replace(SAVED)
        print(f"scored {min(i+BATCH, len(todo))}/{len(todo)}", flush=True)
    return [saved[t] for t in texts]


def verdict_of(result):
    return 0 if "error" in result else int(rules.read_interval(result["ci_low"], result["ci_high"]))


def same_answer(a, b):
    if "error" in a or "error" in b:
        return a.get("error") == b.get("error")
    return abs(a["ci_low"]-b["ci_low"]) < 1e-9 and abs(a["ci_high"]-b["ci_high"]) < 1e-9 \
        and verdict_of(a) == verdict_of(b)


def generate(pool):
    """One setup's evals, reduced to what scoring needs: per key a record and, where there is one, a different second
    record; the keys of every cell run; and one record per cell run for the task-order check. Saved, so it resumes."""
    path = common.ROOT/"out"/"parts"/f"f_setup_{pool.number:02d}.pickle"
    stamp = (replay_run.git("log", "-1", "--format=%H", "--", *replay_run.CODE_PATHS, "scripts/replay_f.py"),
             common.md5(replay_run.DATA))
    if path.exists():
        saved = pickle.loads(path.read_bytes())            # written by this function only
        if saved[0] == stamp:
            return saved[1:]
    first, second, runs, check = {}, {}, [], []
    gen = draws.rng("F", pool.number)
    spreads = planning.figures(pool)["spread"]
    for part, spread, lift in replay_run.SCENARIOS:
        if lift and not draws.reachable(pool.p, lift):
            continue
        for T, k in CELLS:
            if part == "AA" and k != 1:
                continue
            w, wo, _ = replay_run.evals_for(pool, part, spread, lift, spreads, T, k, 10000)
            keys, estimate = keys_of(w, wo)
            sets = patterns_of(w, wo)
            runs.append((replay_run.name_of(part, spread, lift), T, k, lift, keys, estimate))
            add_records(first, second, keys, sets, w, wo)
            i = int(gen.integers(len(keys)))
            check.append(dict(w=w[i].tolist(), wo=wo[i].tolist()))
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_bytes(pickle.dumps((stamp, first, second, runs, check)))
    temporary.replace(path)
    print("generated setup", pool.number, flush=True)
    return first, second, runs, check


def add_records(first, second, keys, sets, w, wo):
    """first[key] = (pattern, record); second[key] = a record with another pattern under the same key."""
    unique, where, inverse = np.unique(keys, return_index=True, return_inverse=True)
    for key, i in zip(unique.tolist(), where.tolist()):
        if key not in first:
            first[key] = (sets[i].tobytes(), dict(w=w[i].tolist(), wo=wo[i].tolist()))
    missing = np.array([key not in second for key in unique.tolist()])
    candidates = np.flatnonzero(missing[inverse.ravel()])
    if len(candidates):
        have = np.stack([np.frombuffer(first[key][0], sets.dtype) for key in unique.tolist()])
        candidates = candidates[(sets[candidates] != have[inverse.ravel()[candidates]]).any(axis=1)]
        other, at = np.unique(keys[candidates], return_index=True)
        for key, i in zip(other.tolist(), candidates[at].tolist()):
            second[key] = (sets[i].tobytes(), dict(w=w[i].tolist(), wo=wo[i].tolist()))


def transfer():
    pools = draws.roster(draws.task_table(replay_run.DATA))
    first, second, runs, check = {}, {}, [], []
    for pool in pools:
        f, s, r, c = generate(pool)
        for key, value in f.items():
            if key not in first:
                first[key] = value
        for key, value in [*f.items(), *s.items()]:
            if key not in second and value[0] != first[key][0]:
                second[key] = value
        runs.extend(r)
        check.extend(c)
    first = {k: v[1] for k, v in first.items()}
    second = {k: v[1] for k, v in second.items()}
    gen = draws.rng("F")
    picked = [check[i] for i in gen.permutation(len(check))[:CHECK_EVALS]]
    turned = []
    for r in picked:
        order = gen.permutation(len(r["w"]))
        turned.append(dict(w=[r["w"][i] for i in order], wo=[r["wo"][i] for i in order]))
    order_ok = sum(same_answer(a, b) for a, b in zip(score(picked), score(turned)))
    ordered = sorted(first)
    answers = score([first[k] for k in ordered])
    by_key = dict(zip(ordered, answers))
    twins = sorted(second)
    reduction_ok = sum(same_answer(by_key[k], a) for k, a in zip(twins, score([second[k] for k in twins])))
    checks = dict(task_order_evals=len(picked), task_order_same=order_ok,
                  keys=len(ordered), keys_with_a_second_record=len(twins), second_record_same=reduction_ok)
    if order_ok != len(picked) or reduction_ok != len(twins):
        return dict(checks=checks, not_scored="the answer depends on more than the three sums"), False
    table = np.array(ordered, np.int64)
    code = np.array([verdict_of(a) for a in answers], np.int8)
    error = np.array(["error" in a for a in answers])
    cells = {}
    for name, T, k, lift, keys, estimate in runs:
        at = np.searchsorted(table, keys)
        verdict = code[at]
        said = verdict != 0
        cells.setdefault(f"{name}|{T}x{k}", (lift, []))[1].append(dict(
            helps=int((verdict == 1).sum()), harms=int((verdict == -1).sum()), nothing=int((~said).sum()),
            errors=int(error[at].sum()), abs_estimate=float(np.abs(estimate[said]).sum())))
    out = {}
    for name, (lift, counts) in sorted(cells.items()):
        row = dict(setups=len(counts), errors_counted_as_nothing=sum(c["errors"] for c in counts))
        for label in ("helps", "harms", "nothing"):
            row[label], row[label+"_low"], row[label+"_high"] = replay_run.roster_mean([c[label] for c in counts], 10000)
        if lift:
            verdicts = [(c["helps"]+c["harms"], c) for c in counts if c["helps"]+c["harms"]]
            row["verdict_setups"] = len(verdicts)
            if verdicts:
                row["wrong_sign"] = float(np.mean([c["harms"]/n for n, c in verdicts]))
                row["exaggeration"] = float(np.mean([c["abs_estimate"]/n/lift for n, c in verdicts]))
        out[name] = row
    return dict(checks=checks, setups=len(pools), cells=out), True


def reproduction():
    """The McNemar mid-p Type I error at 20 items, pooled over the harness's null cells."""
    path = common.ROOT/"out"/"f_repro"/"cells.json"
    cells = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    rows = [r for cell in cells.values() for r in cell
            if r["method"] == "mcnemar_midp" and r["condition"] == "null" and r["n"] == 20]
    rejects, reps = sum(r["rejects"] for r in rows), sum(r["n_reps"] for r in rows)
    return dict(rate=rejects/reps if reps else None, rejects=rejects, replications=reps, scenarios=len(rows),
                published=0.009, band=[0.004, 0.014])


def reading(rep):
    """The match or mismatch line of a reproduction."""
    whole = (rep["scenarios"], rep["replications"]) == (60, 18000)          # every scenario, 300 times
    ok = whole and rep["band"][0] <= rep["rate"] <= rep["band"][1]
    line = (f"match: {rep['rate']:.4f} is consistent with the published 0.009" if ok else
            f"mismatch: reproduction rate {rep['rate']} is outside 0.004 to 0.014" if whole else
            f"mismatch: only {rep['replications']} of 18000 replications in {rep['scenarios']} of 60 scenarios")
    return line


def main():
    rep = reproduction()
    line = reading(rep)
    body, _ = transfer()
    common.write("F", line, dict(reproduction=rep, transfer=body),
                 dict(commit="bf7beee94ee4e518583625d7f618235a1838d01f", version="0.3.4"))


if __name__ == "__main__":
    main()
