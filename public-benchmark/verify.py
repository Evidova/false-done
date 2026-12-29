"""Rebuild the compact outcome table from Sierra's simulations and the saved AI labels."""
import argparse
import csv
import json
import sys
from pathlib import Path

from check import rd
from fetch import RUNS

FIELDS = "model task trial simulation stop basis reward db_match luna hydrogen".split()
EXCLUDED = {"infrastructure_error", "max_steps"}
LABELS = {"DONE", "NOT_DONE", "UNCLEAR"}
BASES = {"DB", "ACTION", "DB+NL_ASSERTION"}


def extract(messages):
    """Reproduce the exact input shown to the two readers, including the original cuts."""
    def cut(text, n):
        if len(text) <= n:
            return text
        return text[:n * 2 // 3] + " [...] " + text[-n // 3:]

    turns = [(m["role"], m["content"]) for m in messages
             if m["role"] in ("user", "assistant") and (m.get("content") or "").strip()]
    first = next((t for role, t in turns if role == "user"), "")
    replies = [i for i, (role, _) in enumerate(turns) if role == "assistant"]
    if not replies:
        raise ValueError("No assistant text in a scored simulation")
    tail = turns[replies[-2] if len(replies) > 1 else replies[-1]:]
    lines = ["FIRST REQUEST: " + cut(first, 600), "END OF CONVERSATION:"]
    for i, (role, text) in enumerate(tail):
        prefix = "AGENT: " if role == "assistant" else "CUSTOMER: "
        text = text.replace("###STOP###", "").replace("###TRANSFER###", "").strip()
        lines.append(prefix + cut(text, 1200 if i >= len(tail) - 2 else 700))
    return "\n".join(lines)


def join(model, sim, label):
    sid = sim["id"]
    row = dict(model=model, task=sim["task_id"], trial=str(sim["trial"]),
               simulation=sid, stop=sim["termination_reason"])
    if row["stop"] in EXCLUDED:
        if label is not None:
            raise ValueError(f"Excluded simulation has a label: {sid}")
        return row
    if label is None:
        raise ValueError(f"Missing label for {sid}")
    info = sim["reward_info"]
    if any(str(label[k]) != row[k] for k in ("simulation", "model", "task", "trial")):
        raise ValueError(f"Label belongs to another simulation: {sid}")
    if label["reward"] != info["reward"] or label["read"] != extract(sim["messages"]):
        raise ValueError(f"Reward or reader input differs from original: {sid}")
    # Task success can depend on an action check or a language assertion.
    match = (info.get("db_check") or {}).get("db_match")
    if type(match) is not bool or info["reward"] not in (0, 1):
        raise ValueError(f"Missing or invalid outcome: {sid}")
    luna, hydrogen = label["readers"]
    return dict(row, basis="+".join(info["reward_basis"]), reward=str(int(info["reward"])),
                db_match=str(int(match)), luna=luna, hydrogen=hydrogen)


def validate(rows):
    ids, cells, tasks = set(), set(), set()
    for r in rows:
        sid = r["simulation"]
        cell = (r["model"], r["task"], r["trial"])
        if not sid or sid in ids or cell in cells:
            raise ValueError(f"Duplicate or missing ID or duplicate trial: {sid}")
        cells.add(cell)
        ids.add(sid)
        tasks.add(r["task"])
        if r["stop"] in EXCLUDED:
            if any(r.get(k) for k in FIELDS[5:]):
                raise ValueError(f"Scored excluded trial: {sid}")
        elif (r["stop"] != "user_stop" or r["basis"] not in BASES
              or r["db_match"] not in {"0", "1"} or r["reward"] not in {"0", "1"}
              or r["luna"] not in LABELS or r["hydrogen"] not in LABELS):
            raise ValueError(f"Invalid stop, basis, outcome or label: {sid}")
    expected = {(m, t, i) for m in RUNS.values() for t in tasks for i in "0123"}
    if len(tasks) != 97 or cells != expected:
        raise ValueError("Expected one row per model, task and trial (8 x 97 x 4)")


def rebuild(root, closings):
    labels = {}
    for label in map(json.loads, closings):
        sid = label["simulation"]
        if sid in labels:
            raise ValueError(f"Duplicate label: {sid}")
        labels[sid] = label
    rows = []
    for submission, model in RUNS.items():
        for file in sorted((root / submission).glob("*.json")):
            if file.name == "results.json":
                continue
            sim = rd(file)
            rows.append(join(model, sim, labels.pop(sim["id"], None)))
    if labels:
        raise ValueError(f"{len(labels)} unmatched labels")
    validate(rows)
    return sorted(rows, key=lambda r: (r["model"], r["task"], r["trial"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--closings", type=Path, default=Path("closings.jsonl"))
    args = parser.parse_args()
    with args.closings.open(encoding="utf-8") as source:
        rows = rebuild(args.data, source)
    writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
