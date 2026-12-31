"""Where the saving per passed task comes from: cost, tokens, minutes and steps per run of 39 agent setups, with and without skills.

  uv run python map/cost_breakdown.py

The numbers are Vals AI's own (vals-breakdown.json, CC BY 4.0). A "typical" change is the median over the setups that report it.
"""
import json
from pathlib import Path
from statistics import median

SETUPS = json.loads((Path(__file__).resolve().parent/"vals-breakdown.json").read_text(encoding="utf-8"))["setups"]


def per_pass(side):
    return 100*side["cost"]/side["passed"]


def per_run(side, field):
    """Tokens are totals over the measured runs; the rest is already an average per run."""
    value = side[field]
    return value/side["measured"] if value and field.endswith("tokens") else value


def changes(value):
    """The change with skills in every setup that has the number on both sides."""
    pairs = [(value(m["without"]), value(m["with"])) for m in SETUPS]
    return [after/before-1 for before, after in pairs if before and after]


ROWS = (("Cost per passed task", per_pass), ("Cost per run", lambda s: s["cost"]), ("Output tokens per run", lambda s: per_run(s, "output_tokens")),
        ("Input tokens per run", lambda s: per_run(s, "input_tokens")), ("Time per run", lambda s: s["seconds"]), ("Steps per run", lambda s: s["turns"]))


def main():
    print("TYPICAL CHANGE WITH SKILLS")
    for name, value in ROWS:
        found = changes(value)
        print(f"  {name:22} {100*median(found):+6.1f}%   lower in {sum(x < 0 for x in found)} of {len(found)} setups")
    more = [m["without"]["passed"]/m["with"]["passed"]-1 for m in SETUPS]
    print(f"  passing more often alone would change the cost per passed task by {100*median(more):+.1f}%, lower in {sum(x < 0 for x in more)} of {len(more)}")
    print(f"  the cost per passed task fell by a quarter or more in {sum(x <= -0.25 for x in changes(per_pass))}, by a third or more in {sum(x <= -1/3 for x in changes(per_pass))}")
    print("\nCOST PER PASSED TASK, largest saving first")
    for m in sorted(SETUPS, key=lambda m: per_pass(m["with"])/per_pass(m["without"])):
        a, b = per_pass(m["without"]), per_pass(m["with"])
        print(f"  {m['name']+', '+m['program']:36} ${a:5.2f} to ${b:5.2f}  {100*(b/a-1):+4.0f}%   run ${m['without']['cost']:.2f} to ${m['with']['cost']:.2f}, passed {m['without']['passed']:.0f}% to {m['with']['passed']:.0f}%")
    opus = next(m for m in SETUPS if m["name"] == "Claude Opus 5.6")
    saving = per_pass(opus["without"])-per_pass(opus["with"])
    print(f"\nBREAK-EVEN EXAMPLE: Claude Opus 5.6 saves ${saving:.2f} per passed task, so a skill that costs $50 to write pays back after {50/saving:.0f} passed tasks")
    print("\nCHECK FINISHED")


if __name__ == "__main__":
    main()
