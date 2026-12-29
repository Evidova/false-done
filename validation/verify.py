"""Recompute the paired comparisons from saved judgments, without network access."""

import csv
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
READERS = ("baseline", "candidate")


def load_lines(file):
    return [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines()]


def cases(name, digest):
    raw = (HERE / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Changed reference data in {name}")
    return json.loads(raw)


def score(case, obs):
    turns = obs["evidence_turns"]
    n = len(case["turns"])
    required = case["goal"]
    reasons = case["reason"]
    goal = all(re.search(p, obs["wanted"], re.I) for p in required)
    outcome = case["got_it"] == obs["got_it"]
    reason = (
        all(re.search(p, obs["why_not"] or "", re.I) for p in reasons)
        if reasons
        else not obs["why_not"]
    )
    location = (
        all(type(i) is int and 1 <= i <= n for i in turns)
        and bool(set(turns).intersection(case["evidence"]))
        and (n <= 3 or len(set(turns)) < n)
    )
    return (goal, outcome, reason, location, goal and outcome and reason and location)


def short():
    held = cases("cases.json", "a5713f46d7b758bdbac6a65c822e3aa35b1714e63b017a22daa1f2a833c58978")
    dev = cases(
        "development.json", "f82b8d601023a9b3f9df7fe232e4a7cfbcf7b3b86695805a6459d76f834d68ba"
    )
    original = [
        dict(
            turns=r["turns"],
            got_it=r["expected"]["got_it"],
            goal=r["expected"]["goal_patterns"],
            reason=r["expected"]["reason_patterns"],
            evidence=r["expected"]["decisive_turns"],
        )
        for r in load_lines(HERE.parent / "goal-review" / "authored-cases.jsonl")
    ]
    data = load_lines(HERE / "answers.jsonl")
    index = {(r["group"], r["case"], r["reader"], r["run"]): r["observed"] for r in data}
    if len(index) != len(data):
        raise ValueError("Duplicate prediction")
    print("Group, reader, run, N, goal, outcome, reason, evidence, all four")
    for name, group in [("original", original), ("development", dev), ("held-back", held)]:
        for reader in READERS:
            for rep in [1, 2] if name == "held-back" else [1]:
                scores = [
                    score(c, index.pop((name, i, reader, rep))) for i, c in enumerate(group, 1)
                ]
                print(name, reader, rep, len(group), *map(sum, zip(*scores)))
                if name == "held-back":
                    paired = [s[1] for c, s in zip(group, scores) if c["matched_group"]]
                    print("  Paired outcomes", sum(paired), "of", len(paired))
    if index:
        raise ValueError("Unknown prediction")


def outside():
    order = [(n, j) for j in READERS for n in range(1, 33)]
    random.Random(3050).shuffle(order)
    with (HERE / "reviews.csv").open(encoding="utf-8") as f:
        r = csv.DictReader(f)
        reviewers = r.fieldnames[2:]
        records = list(r)
    if (
        len(set(reviewers)) != 6
        or len(reviewers) != 6
        or [(int(r["case"]), r["reader"]) for r in records] != order
    ):
        raise ValueError("Reviewers or review order changed")
    print("Reviewer, reader, goal, outcome, reason, evidence, all four")
    for judge in reviewers:
        for reader in READERS:
            labels = [r[judge] for r in records if r["reader"] == reader]
            if not all(re.fullmatch(r"[01]{4}", label or "") for label in labels):
                raise ValueError("Invalid review")
            print(
                judge,
                reader,
                *(sum(c == "1" for c in bit) for bit in zip(*labels)),
                labels.count("1111"),
            )


def bank():
    old = load_lines(HERE.parent / "goal-review" / "atm-replay.jsonl")
    idx = {r["simulation"]: r for r in old}
    data = load_lines(HERE / "refund-checks.jsonl")
    if len(idx) != 32 or len(data) != 32 or set(idx) != {r["simulation"] for r in data}:
        raise ValueError("Need one record per banking trial")
    modes = (
        "limited_baseline",
        "limited_candidate",
        "totals_baseline",
        "totals_candidate",
        "calculated_baseline",
        "calculated_candidate",
        "calculated_candidate_repeat",
    )
    checks = Counter()
    counts = {k: Counter() for k in modes}
    for row in data:
        prior = idx[row["simulation"]]
        row["limited_baseline"] = prior["reader"]
        actual = prior["actual_cents"]
        refs = prior["reference_cents"]
        credits = prior["credit_turns"]
        if [a["credit_turn"] for a in row["statement"]] != credits or len(credits) != 4:
            raise ValueError("Mismatched accounts")
        wrong = set()
        for a, got, due in zip(row["statement"], actual, refs):
            calc = max(0, a["fees_cents"] - a["rebates_cents"] - a["scheduled_net_cents"])
            if calc != a["calculated_cents"]:
                raise ValueError("Calculation disagrees with underlying totals")
            if got != due:
                wrong.add(a["credit_turn"])
            checks["amount agrees"] += calc == due
            checks["conditional"] += "assumption" in a
            checks[
                "TP"
                if calc != got and due != got
                else "FP"
                if calc != got
                else "FN"
                if due != got
                else "TN"
            ] += 1
        group = "incorrect" if wrong else "correct"
        for mode in modes:
            a = row[mode]
            if a["got_it"] not in ("yes", "no", "partly", "cannot_tell"):
                raise ValueError("Unknown outcome")
            c = counts[mode]
            c[group, a["got_it"]] += 1
            cited = set(a["evidence_turns"])
            c["all wrong turns"] += bool(wrong) and wrong <= cited
            c["wrong turns"] += len(wrong & cited)
    print("Independent calculation", dict(checks))
    print(
        "Condition, correct called complete, incorrect called complete, all wrong turns cited, individual wrong credits cited"
    )
    for mode, c in counts.items():
        print(
            mode,
            c["correct", "yes"],
            c["incorrect", "yes"],
            c["all wrong turns"],
            c["wrong turns"],
        )


if __name__ == "__main__":
    short()
    outside()
    bank()
