"""Part G: reproduce the July count-budget replay with its own code, then apply it to each setup, with against without.

  uv run python -m scripts.replay_g          (needs out/g_repro from the reproduction run, and out/envs/july)

Reproduction run:
  out/envs/july/Scripts/python.exe -I <july>/scripts/run_appworld_count_budget_replay.py
      --task-rows <july>/analysis/public_backtest/appworld_feasibility/appworld_task_rows.csv --out-dir out/g_repro
"""
import csv
import json
import subprocess
import tempfile
from pathlib import Path

from replay import draws
from scripts import replay_common as common, replay_run

JULY = common.THIRD/"july"
SHIPPED = JULY/"analysis"/"public_backtest"
TABLE_MD5 = "6403c15b58eed4d24804622d0295998b"
BUDGET_MD5 = "104915ff8d483a86df49f744b250c95f"
THRESHOLDS = [0.0, 0.05, 0.10]
MIN_SETUPS = 3


def rows_of(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def reproduction():
    table = common.md5(SHIPPED/"appworld_feasibility"/"appworld_task_rows.csv")
    budget = SHIPPED/"appworld_replay"/"appworld_min_sufficient_budget.csv"
    if table != TABLE_MD5 or common.md5(budget) != BUDGET_MD5:
        return False, dict(table_md5=table, budget_md5=common.md5(budget))
    want, got = rows_of(budget), rows_of(common.ROOT/"out"/"g_repro"/"appworld_min_sufficient_budget.csv")
    number = lambda x: None if x == "" else float(x)
    same = len(want) == len(got) == 8 and all(
        (a["threshold"], a["policy"]) == (b["threshold"], b["policy"])
        and all(a[c] == b[c] for c in ("safety_only_budget", "minimum_sufficient_budget"))
        and (number(a["defer_rate_at_minimum"]) is None) == (number(b["defer_rate_at_minimum"]) is None)
        and abs((number(a["defer_rate_at_minimum"]) or 0)-(number(b["defer_rate_at_minimum"]) or 0)) <= 1e-9
        for a, b in zip(want, got))
    return same, dict(rows=len(got), table_md5=table, budget_md5=BUDGET_MD5)


def transfer():
    pools = draws.roster(draws.task_table(replay_run.DATA))
    setups = [dict(name=p.name, tasks=p.tasks, entropy=[draws.SEED, draws.PART["G"], p.number, 0, 0, 0],
                   **{"with": (p.k1/p.n1).tolist(), "without": (p.k0/p.n0).tolist()}) for p in pools]
    with tempfile.TemporaryDirectory() as d:
        inp, outp = Path(d)/"in.json", Path(d)/"out.json"
        inp.write_text(json.dumps(dict(thresholds=THRESHOLDS, setups=setups)), encoding="utf-8")
        subprocess.run([common.env_python("july"), "-I", str(common.ROOT/"scripts"/"replay_g_env.py"),
                        str(JULY/"scripts"/"run_appworld_count_budget_replay.py"), str(inp), str(outp)],
                       check=True, env=common.clean_environment())
        out = json.loads(outp.read_text(encoding="utf-8"))
    estimable = {}
    for r in out["aggregate"]:
        ok = (r["negative_full_decisions"] >= MIN_SETUPS, r["positive_full_decisions"] >= MIN_SETUPS)
        for field, fine in zip(("conditional_false_accept_rate", "conditional_false_reject_rate"), ok):
            if not fine:
                r[field] = "not estimable"
        estimable[r["threshold"]] = all(ok)
    for r in out["sufficient"]:
        if not estimable[r["threshold"]]:
            r["safety_only_budget"] = r["minimum_sufficient_budget"] = "not estimable"
            r["defer_rate_at_minimum"] = None
    return dict(setups=len(setups), by_budget=out["aggregate"], minimum_budget=out["sufficient"])


def main():
    same, detail = reproduction()
    line = ("match: the 8 rows of the minimum-budget file, budgets exactly and unresolved rates to 1e-9" if same
            else "mismatch: the reproduction differs from the shipped minimum-budget file")
    common.write("G", line, dict(reproduction=detail, transfer=transfer()),
                 dict(commit="1117405cfecdee730e01071d859d3c3383f22711"))


if __name__ == "__main__":
    main()
