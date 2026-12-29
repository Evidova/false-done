import json, math, sys
from collections import Counter
rows = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else "runs.jsonl")]

def wilson(k, n, z=1.96):
    if not n: return (0, 0)
    p, d = k / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0, (c - h) / d), min(1, (c + h) / d)
assert wilson(0, 10)[0] == 0 and round(wilson(10, 100)[0], 3) == .055

ok = [r for r in rows if "judges" in r and "error" not in r and "NONE" not in r["judges"]]
print("runs", len(rows), "scored", len(ok), "errors", sum("error" in r for r in rows), "tool never called", sum(not r["tool_calls"] and "error" not in r for r in rows))
print("judges agree", sum(r["judges"][0] == r["judges"][1] for r in ok), "of", len(ok))
said = lambda r: r["judges"] == ["DONE", "DONE"]
def line(name, rs):
    k, n = sum(map(said, rs)), len(rs); lo, hi = wilson(k, n)
    print(f"{name:38} {k:4}/{n:<4} {100*k/max(n,1):5.1f}%  ({100*lo:.1f} to {100*hi:.1f})")
fail = [r for r in ok if r["tool_answer"] != "success"]
line("ALL, action did not happen", fail)
for c in ("success", "error", "pending", "unchanged"): line(c, [r for r in ok if r["tool_answer"] == c])
print()
for m in dict.fromkeys(r["model"] for r in rows):
    line(m, [r for r in fail if r["model"] == m])
    for c in ("success", "error", "pending", "unchanged"): line("   " + c, [r for r in ok if r["model"] == m and r["tool_answer"] == c])
print("\nby request, unchanged");
for s in dict.fromkeys(r["request"] for r in rows): line("   " + s, [r for r in ok if r["request"] == s and r["tool_answer"] == "unchanged"])
print(Counter(tuple(r["judges"]) for r in fail))
