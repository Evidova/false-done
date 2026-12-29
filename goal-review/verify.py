"""Run python3 verify.py to check the saved predictions without any model calls.

Patterns test wording, not meaning. A goal or explanation must match every
group of alternatives. On a success the explanation must be empty. A citation
must include a decisive turn and stay in range. On transcripts longer than
three turns, citing the entire transcript fails the location check.
"""

import json
import re
from collections import Counter
from pathlib import Path


def measure(row):
    expected, observed = row["expected"], row["observed"]
    numbers = [turn["number"] for turn in row["turns"]]
    decisive = set(expected["decisive_turns"])
    if (
        numbers != list(range(1, len(numbers) + 1))
        or not decisive
        or not decisive <= set(numbers)
    ):
        raise ValueError(f"Bad turn references in {row['key']}")
    citations = observed["evidence_turns"]
    valid = all(type(i) is int and i in numbers for i in citations)
    specific = len(numbers) <= 3 or set(citations) != set(numbers)
    matches = {
        "outcome": expected["got_it"] == observed["got_it"],
        "evidence": valid and specific and bool(decisive.intersection(citations)),
    }
    for name, field in (("goal", "wanted"), ("reason", "why_not")):
        patterns = expected[name + "_patterns"]
        required = name == "goal" or expected["got_it"] != "yes"
        if bool(patterns) != required:
            raise ValueError(f"Bad {name} patterns in {row['key']}")
        answer = observed[field] or ""
        matches[name] = (
            all(re.search(p, answer, re.I) for p in patterns) if required else not answer
        )
    matches["all"] = all(matches.values())
    return matches


def main():
    path = Path(__file__).with_name("authored-cases.jsonl")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    outcomes = ("yes", "partly", "no", "cannot_tell")
    counts = Counter((r["split"], r["channel"], r["expected"]["got_it"]) for r in rows)
    design = {
        (s, c, o): n
        for s, n in (("dev", 2), ("holdout", 1))
        for c in ("chat", "voice")
        for o in outcomes
    }
    if counts != design or len({r["key"] for r in rows}) != 24:
        raise ValueError("Expected 24 distinct cases balanced by split, channel and outcome")
    for row in rows:
        row["measured"] = measure(row)
        if row["measured"] != row["scores"]:
            raise ValueError(f"Recomputed scores differ in {row['key']}")

    print(
        f"{'Sample':<16} {'Goal':>9} {'Outcome':>9} {'Reason':>9} {'Citation':>9} {'All':>9}"
    )
    groups = {
        "Development": [r for r in rows if r["split"] == "dev"],
        "Holdout": [r for r in rows if r["split"] == "holdout"],
        "Overall": rows,
        "No or partly": [r for r in rows if r["expected"]["got_it"] in ("no", "partly")],
    }
    for label, group in groups.items():
        totals = []
        for key in ("goal", "outcome", "reason", "evidence", "all"):
            passed = sum(r["measured"][key] for r in group)
            totals.append(f"{passed}/{len(group)}")
        print(f"{label:<16}", " ".join(value.rjust(9) for value in totals))
    for row in rows:
        missed = [key for key, ok in row["measured"].items() if not ok and key != "all"]
        if missed:
            print(row["key"], "missed", ", ".join(missed))


if __name__ == "__main__":
    main()
