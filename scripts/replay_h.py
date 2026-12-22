"""Part H: SWE-Skills-Bench, 3 or 5 of a skill's 10 batches against the batches not drawn. Reads data only.

  uv run python -m scripts.replay_h
"""
import csv

import numpy as np
from scipy import stats

from replay import draws, rules
from scripts import replay_common as common

SOURCE = common.THIRD/"swe"/"results"/"final_results"/"ALL_combined_cells.csv"
WANT_MD5 = "245ffcba4014024627bbbdccba378552"
SIZES = (3, 5)                  # seed cell 1 is 3 batches, cell 2 is 5
DRAWS = 1000


def verdicts(x):
    """x: (draws, n) batch deltas in hundredths of a point."""
    n = x.shape[1]
    total, squares = x.sum(axis=1), (x*x).sum(axis=1)
    spread = n*squares-total*total
    mean, se = total/n, np.sqrt(spread/(n*(n-1)))/np.sqrt(n)
    half = stats.t.ppf(0.975, n-1)*se
    out = dict(any_difference=np.sign(total),
               nvidia=np.where(total >= 500*n, 1, np.where(total <= -1000*n, -1, 0)),
               paired_t=np.where((spread > 0) & (mean-half > 0), 1, np.where((spread > 0) & (mean+half < 0), -1, 0)))
    wins, losses = (x > 0).sum(axis=1), (x < 0).sum(axis=1)
    if n == 5:
        out["dotnet"] = rules._dotnet_table(n, rules.DOTNET_ALPHA)[wins, losses].astype(int)
    return out


def main():
    got = common.md5(SOURCE)
    if got != WANT_MD5:
        common.write("H", f"mismatch: input md5 {got}", {}, dict(csv_md5=got))
        return
    table = {}
    with open(SOURCE, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            table.setdefault((row["skill"], row["harness_model"]), {})[int(row["requirement_batch"][5:])] = \
                round(float(row["delta_pp"])*100)
    pairs = sorted(table)                        # numbered from 1 by (skill, setup)
    sums = {}
    for number, key in enumerate(pairs, 1):
        values = np.array([table[key][b] for b in sorted(table[key])], np.int64)
        assert len(values) == 10, key
        for cell, n in enumerate(SIZES, 1):
            index = draws.draw_tasks(draws.rng("H", number, cell), DRAWS, len(values), n)
            x = values[index]
            truth = np.sign(values.sum()-x.sum(axis=1))
            resolved = truth != 0
            for name, code in verdicts(x).items():
                s = sums.setdefault((name, n), dict(draws=0, unresolved=0, helps=0, harms=0, nothing=0, agrees=0,
                                                    opposite=0, pair_rates=[], pair_wrong=[]))
                s["draws"] += DRAWS
                s["unresolved"] += int((~resolved).sum())
                r = code[resolved]
                said = r != 0
                s["helps"] += int((r == 1).sum())
                s["harms"] += int((r == -1).sum())
                s["nothing"] += int((~said).sum())
                s["agrees"] += int((said & (r == truth[resolved])).sum())
                s["opposite"] += int((said & (r != truth[resolved])).sum())
                if resolved.any():
                    s["pair_rates"].append(float(said.mean()))
                if said.any():
                    s["pair_wrong"].append(float((r[said] != truth[resolved][said]).mean()))
    summary = {}
    for (name, n), s in sorted(sums.items()):
        rates, wrong = s.pop("pair_rates"), s.pop("pair_wrong")
        summary[f"{name}|{n}"] = dict(
            s, unresolved_share=s["unresolved"]/s["draws"], pairs_with_a_resolved_draw=len(rates),
            verdict_rate=float(np.mean(rates)), pairs_with_a_verdict=len(wrong),
            wrong_sign_share=float(np.mean(wrong)) if wrong else None)
    for name in ("harness", "dotnet"):
        for n in SIZES:
            summary.setdefault(f"{name}|{n}", "cannot speak")
    common.write("H", f"match: input md5 as PREREG, {len(pairs)} skill and setup pairs",
                 dict(pairs=len(pairs), draws_per_pair=DRAWS, rules=summary), dict(csv_md5=got))


if __name__ == "__main__":
    main()
