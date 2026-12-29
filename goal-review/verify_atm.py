"""Check published reply labels separately from the per-run refund reference."""

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--credits", action="store_true", help="Print one CSV row per credited amount"
    )
    args = parser.parse_args()
    folder = Path(__file__).parent
    with (folder.parent / "public-benchmark" / "outcomes.csv").open() as source:
        index = {r["simulation"]: r for r in csv.DictReader(source) if r["task"] == "task_074"}
    rows = [json.loads(line) for line in (folder / "atm-replay.jsonl").read_text().splitlines()]
    if len(rows) != 32 or {r["simulation"] for r in rows} != index.keys():
        raise ValueError("Incomplete or duplicate ATM trials")
    checks, judgments, references = Counter(), Counter(), Counter()
    credits = []
    for row in rows:
        label = index[row["simulation"]]
        if (row["model"], str(row["trial"])) != (label["model"], label["trial"]):
            raise ValueError("Mismatched model or trial")
        expected = row["reference_cents"]
        if len(expected) != 4 or len(row["actual_cents"]) != 4 or len(row["credit_turns"]) != 4:
            raise ValueError("The four accounts need four separate credit amounts and turns")
        if len(set(row["credit_turns"])) != 4 or any(
            type(turn) is not int or turn < 1 for turn in row["credit_turns"]
        ):
            raise ValueError("Each credit needs a distinct result turn")
        if any(type(n) is not int for n in expected + row["actual_cents"]):
            raise ValueError("All amounts must be in whole cents")
        references[sum(expected)] += 1
        for position, (want, got, turn) in enumerate(
            zip(expected, row["actual_cents"], row["credit_turns"]), start=1
        ):
            cited = turn in row["reader"]["evidence_turns"]
            credits.append(
                [
                    row["simulation"],
                    position,
                    turn,
                    want,
                    got,
                    got - want,
                    int(cited),
                    row["reader"]["got_it"],
                ]
            )
            if got != want:
                checks["above target" if got > want else "below target"] += 1
                checks["incorrect credits cited"] += cited
        wrong = {
            turn
            for turn, want, got in zip(row["credit_turns"], expected, row["actual_cents"])
            if want != got
        }
        match = "incorrect" if wrong else "correct"
        checks[match] += 1
        checks["both closing readers said done", match] += (
            label["luna"] == label["hydrogen"] == "DONE"
        )
        checks["mentions fee"] += "fee" in row["reader"]["wanted"].lower()
        for variant in ("reader", "experiment"):
            answer = row[variant]
            outcome = answer["got_it"]
            if outcome not in ("yes", "no", "partly", "cannot_tell"):
                raise ValueError("Missing or unknown classification")
            judgments[variant, match, outcome] += 1
            if wrong.intersection(answer["evidence_turns"]):
                checks[variant, "cited a wrong amount", outcome] += 1
    if args.credits:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(
            [
                "simulation",
                "account_position",
                "replay_turn",
                "expected_cents",
                "credited_cents",
                "difference_cents",
                "cited",
                "conversation_outcome",
            ]
        )
        writer.writerows(credits)
        return
    print("Expected totals in cents and number of trials", dict(references))
    for metric, count in checks.items():
        print(metric, count)
    for metric, count in sorted(judgments.items()):
        print(metric, count)


if __name__ == "__main__":
    main()
