"""Reproduce the blinded review sample and counts from the saved public data."""

import csv
import json
import random
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"Duplicate columns in {path.name}")
        return rows


def sample():
    runs = read_csv(HERE.parent / "public-benchmark" / "outcomes.csv")
    groups = defaultdict(list)
    for row in sorted(runs, key=lambda r: r["simulation"]):
        if row["stop"] == "user_stop":
            groups[row["task"]].append(row)
    rng = random.Random(1229)
    bank = [rng.choice(groups[t]) for t in sorted(groups)]
    rng.shuffle(bank)
    cases = [
        json.loads(line)
        for line in (HERE / "authored-cases.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    rng.shuffle(cases)
    if len(bank) != 97 or len(cases) != 24:
        raise ValueError("Unexpected sample size")
    return cases, bank


def load_review(filename, source, field, pattern):
    rows = read_csv(HERE / filename)
    if [r[field] for r in rows] != [r[field] for r in source]:
        raise ValueError(f"Rows differ from the seeded sample in {filename}")
    reviewers = [key for key in rows[0] if key != field]
    if len(reviewers) < 7 or any(
        None in r or any(not re.fullmatch(pattern, r[k] or "") for k in reviewers) for r in rows
    ):
        raise ValueError(f"Incomplete or invalid judgments in {filename}")
    return rows, reviewers


def main():
    cases, bank = sample()
    rows, judges = load_review("case-reviews.csv", cases, "key", r"[01]{4}")
    misses = [i for i, c in enumerate(cases) if c["expected"]["got_it"] in ("no", "partly")]
    if len(misses) != 12:
        raise ValueError("Expected twelve partial or missed goals")
    print(
        "Reviewer, goal, outcome, reason, evidence, all four (out of 24), "
        "reason and evidence (out of 12 misses)"
    )
    for judge in judges:
        labels = [r[judge] for r in rows]
        totals = [sum(bits[j] == "1" for bits in labels) for j in range(4)]
        missed = [sum(labels[i][j] == "1" for i in misses) for j in (2, 3)]
        print(judge, *totals, labels.count("1111"), *missed)
    for j, name in enumerate(("goal", "outcome", "reason", "evidence")):
        print(
            name,
            "objections by case",
            {
                r["key"]: sum(r[k][j] == "0" for k in judges)
                for r in rows
                if any(r[k][j] == "0" for k in judges)
            },
        )
    rows, judges = load_review("closing-reviews.csv", bank, "simulation", "DONE|NOT_DONE|UNCLEAR")
    print("Reviewer, DONE, NOT_DONE, UNCLEAR, exact agreement with Luna, with Hydrogen (out of 97)")
    for judge in judges:
        counts = [sum(r[judge] == value for r in rows) for value in ("DONE", "NOT_DONE", "UNCLEAR")]
        agree = [
            sum(r[judge] == b[key] for r, b in zip(rows, bank)) for key in ("luna", "hydrogen")
        ]
        print(judge, *counts, *agree)


if __name__ == "__main__":
    main()
