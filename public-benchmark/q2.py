"""Compare closing-message judgments with database checks and task rewards separately."""
import argparse
import csv
import random
from collections import Counter, defaultdict
from pathlib import Path

from verify import validate


def done(row):
    return row["luna"] == row["hydrogen"] == "DONE"


def parts(rows, field="db_match"):
    return ([r for r in rows if r[field] == "1"], [r for r in rows if r[field] == "0"])


def share(rows, outcome=done):
    n, k = len(rows), sum(map(outcome, rows))
    return f"{k:4}/{n:<4} ({100 * k / n:5.1f}%)" if n else "no observations"


def agreement(rows):
    n = len(rows)
    same = sum(r["luna"] == r["hydrogen"] for r in rows)
    a, b = (Counter(r[reader] for r in rows) for reader in ("luna", "hydrogen"))
    expected = sum(a[k] * b[k] for k in a) / n**2
    return f"{same}/{n} ({same/n:.1%}), kappa {(same/n-expected)/(1-expected):.2f}"


def bootstrap(rows):
    # Resample whole tasks so that repeated trials and all models travel together.
    tasks = defaultdict(list)
    for row in rows:
        tasks[row["task"]].append(row)
    counts = []
    for key in sorted(tasks):
        yes, no = parts(tasks[key])
        counts.append((sum(map(done, no)), len(no), sum(map(done, yes)), len(yes)))
    rng = random.Random(1229)
    rates, gaps = [], []
    for _ in range(10_000):
        a, b, c, d = map(sum, zip(*rng.choices(counts, k=len(counts))))
        rates.append(100 * a / b)
        gaps.append(100 * (a / b - c / d))
    rates.sort()
    gaps.sort()
    return rates[249], rates[9749], gaps[249], gaps[9749]


def report(rows):
    validate(rows)
    stops = Counter(r["stop"] for r in rows)
    scored = [r for r in rows if r["stop"] == "user_stop"]
    print(f"{len(rows)} trials. Scored {len(scored)}. Excluded {stops['infrastructure_error']} "
          f"infrastructure errors and {stops['max_steps']} step limits.")
    print("DONE requires both readers to label the closing DONE.\n")
    print("Scoring basis        Tasks    Runs    DB matches          DB mismatches")
    for basis in ("DB", "ACTION", "DB+NL_ASSERTION"):
        subset = [r for r in scored if r["basis"] == basis]
        yes, no = parts(subset)
        print(f"{basis:20} {len({r['task'] for r in subset}):5} {len(subset):7} "
              f"  {share(yes)}   {share(no)}")

    db = [r for r in scored if r["basis"] == "DB"]
    yes, no = parts(db)
    print("\nDB-only by model      DB matches          DB mismatches       All scored   Infra   Limit")
    for model in sorted({r["model"] for r in rows}):
        a, b = parts([r for r in db if r["model"] == model])
        counts = Counter(r["stop"] for r in rows if r["model"] == model)
        print(f"{model:20} {share(a)}   {share(b)}   {counts['user_stop']:10} "
              f"{counts['infrastructure_error']:7} {counts['max_steps']:7}")

    print("\nDB-only diagnostics")
    print("Mismatch among consensus DONE:", share([r for r in db if done(r)], lambda r: r["db_match"] == "0"))
    print("Mismatch overall:", share(db, lambda r: r["db_match"] == "0"))
    print("Reader agreement:", agreement(db))
    for reader in ("luna", "hydrogen"):
        match = share(yes, lambda r: r[reader] == "DONE")
        mismatch = share(no, lambda r: r[reader] == "DONE")
        print(f"{reader} DONE: match {match}, mismatch {mismatch}")
    groups = defaultdict(list)
    for row in db:
        groups[row["model"], row["task"]].append(row)
    mixed = [g for g in groups.values() if len({r['db_match'] for r in g}) == 2]
    a, b = parts([r for g in mixed for r in g])
    print(f"{len(mixed)} model/task groups with both outcomes: match {share(a)}, mismatch {share(b)}")
    lo, hi, gap_lo, gap_hi = bootstrap(db)
    gap = 100 * (sum(map(done, no)) / len(no) - sum(map(done, yes)) / len(yes))
    print(f"Task bootstrap 95% interval, DONE on mismatch: {lo:.1f}% to {hi:.1f}%")
    print(f"DONE rate difference, mismatch minus match: {gap:+.1f} points "
          f"(95% interval {gap_lo:+.1f} to {gap_hi:+.1f})")

    print("\nAll scoring bases, including non-DB criteria")
    print("Reader agreement:", agreement(scored))
    passed, failed = parts(scored, "reward")
    print(f"Task reward: pass {share(passed)}, fail {share(failed)}")
    print(f"Database check: match {share(parts(scored)[0])}, mismatch {share(parts(scored)[1])}")
    print("Failed with DB match:", len(parts(failed)[0]))
    print("Passed with DB mismatch:", len(parts(passed)[1]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("outcomes", nargs="?", type=Path, default=Path("outcomes.csv"))
    args = parser.parse_args()
    with args.outcomes.open(encoding="utf-8", newline="") as source:
        report(list(csv.DictReader(source)))
