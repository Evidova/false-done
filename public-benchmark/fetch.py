"""Download the public conversations (about 300 MB) into data/<submission>/."""
import re
import urllib.parse
import urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

BUCKET = "https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/"
RUNS = {
    "gpt-5-6-sol_sierra_2026-08-04": "GPT-5.6 Sol",
    "claude-opus-5_sierra_2026-08-04": "Claude Opus 5",
    "gemini-3-1-pro-preview_sierra_2026-05-05": "Gemini 3.1 Pro",
    "kimi-k3_sierra_2026-08-04": "Kimi K3",
    "glm-5-2_sierra_2026-08-04": "GLM 5.2",
    "grok-4-5_sierra_2026-08-04": "Grok 4.5",
    "inkling_sierra_2026-08-04": "Inkling",
    "qwen3-8-max_sierra_2026-08-04": "Qwen3.8 Max",
}


def keys(run):
    token = None
    while True:
        q = {"list-type": 2, "prefix": f"submissions/{run}/trajectories/banking_knowledge/simulations/"}
        if token:
            q["continuation-token"] = token
        x = urllib.request.urlopen(BUCKET + "?" + urllib.parse.urlencode(q), timeout=30).read().decode()
        yield from re.findall(r"<Key>(.*?)</Key>", x)
        m = re.search(r"<NextContinuationToken>(.*?)<", x)
        if not m:
            return
        token = m[1]


def get(key):
    path = Path("data") / key.split("/")[1] / key.split("/")[-1]
    if path.exists():
        return
    with urllib.request.urlopen(BUCKET + key, timeout=60) as source:
        data = source.read()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


if __name__ == "__main__":
    files = [key for run in RUNS for key in keys(run) if not key.endswith("/results.json")]
    with ThreadPoolExecutor(16) as pool:
        list(pool.map(get, files))
    print(len(files), "conversations in data/")
