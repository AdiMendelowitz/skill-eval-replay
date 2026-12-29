"""The study's main comparison without the tasks whose grader checks a rule that only the skill states. Not in PREREG.

  uv run python map/without_hidden_rules.py

Run in the root of the repository, with hidden-rules.json beside this file. Reads only, calls no model, and takes a
few minutes, because it repeats the 10,000 evals of each setup and size. Exploratory: the tasks were read after the
results, so it cannot change the headline or the outcome sentence.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path.cwd()))

from scripts import without_audit_tasks as study

if __name__ == "__main__":
    read = json.loads((HERE/"hidden-rules.json").read_text(encoding="utf-8"))
    rule = tuple(t for t, r in sorted(read.items()) if r["A"]["hidden"] == r["B"]["hidden"] == "yes")
    print(f"{len(rule)} tasks left out")
    setups, headline = study.analyse(rule)
    print()
    for spread in ("low", "central", "high"):
        found = headline[spread]
        rates = ", ".join(f"{k} {100*v[0]:.1f}%" for k, v in found["rates"].items())
        print(f"{spread:8}{found['setups']} setups, recommends {found['recommend'] or 'neither layout'}: {rates}")
    print("\nCHECK FINISHED")
