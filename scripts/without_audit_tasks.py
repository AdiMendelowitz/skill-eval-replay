"""The section 8 decision without the three tasks that an audit questioned (arXiv 2611.33943). Not in PREREG.

  uv run python -m scripts.without_audit_tasks --nothing-dropped   must reproduce the published headline; writes nothing
  uv run python -m scripts.without_audit_tasks                     writes expected/without-audit-tasks.json

The result goes into docs/RESULTS.md as this list item, filled from the file (central spread):

  - Without the three tasks that an audit questioned ([limits](#limits)), the main comparison recommends X. False
    verdicts are a% at 3 x 3 and b% at 9 x 1, and correct ones c% and d%. Y

X is "9 x 1", "3 x 3" or "neither layout". Y is "The same holds when effects vary less or more between tasks." when
the low, central and high spreads recommend the same, and "The recommendation changes when effects vary less or more
between tasks." when they do not.

If X is not 9 x 1, the last item of the README list "With only 18 runs" also ends with "Without three tasks that an
audit questioned, it doesn't hold." Otherwise, if Y is the second sentence, it ends with "Without three tasks that an
audit questioned, it depends on how much effects vary."

The check was added after the results. It cannot change the headline or the outcome sentence.
"""
import argparse
import json
import sys

from scripts import replay_run                      # first: it limits the numpy threads
from replay import draws, planning

DROPPED = ("earthquake-plate-calculation", "flood-risk-analysis", "protein-expression-analysis")
EVALS = 10000
OUT = replay_run.ROOT/"expected"/"without-audit-tasks.json"
SCENARIOS = [s for s in replay_run.SCENARIOS
             if s[0] == "B" or (s[0] == "D" and s[2] == 0.20 and s[1] != "none")]


def analyse(dropped):
    setups = []
    for pool in draws.roster(draws.task_table(replay_run.DATA)):
        kept = pool.subset([t not in dropped for t in pool.tasks])
        core = replay_run.core(kept, planning.figures(kept)["spread"], EVALS, replay_run.HEADLINE, SCENARIOS)
        setups.append(dict(name=pool.name, tasks_before=len(pool), tasks_after=len(kept), core=core))
        print(f"{pool.name}: {len(pool)} tasks before, {len(kept)} after", flush=True)
    return setups, replay_run.headline(setups, "core", EVALS)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--nothing-dropped", action="store_true")
    a = p.parse_args(argv)
    setups, headline = analyse(() if a.nothing_dropped else DROPPED)
    if a.nothing_dropped:
        published = json.loads((replay_run.ROOT/"expected"/"replay-core.json").read_text(encoding="utf-8"))
        same = replay_run.fixed(headline) == published["summary"]["headline"]["main"]
        print("headline equals summary.headline.main" if same else "headline DIFFERS from summary.headline.main")
        return 0 if same else 1
    document = dict(dropped=list(DROPPED), evals=EVALS, headline=headline,
                    setups=[{k: s[k] for k in ("name", "tasks_before", "tasks_after")} for s in setups])
    OUT.write_text(json.dumps(replay_run.fixed(document), sort_keys=True, separators=(",", ":"))+"\n",
                   encoding="utf-8", newline="\n")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
