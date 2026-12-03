"""Replays agent queries with `wcat search all <query> --json --limit $LIMIT` in the sandbox; one JSON row per query."""
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
SIZE = os.environ.get("SIZE", "1x")
LIMIT = os.environ.get("LIMIT", "10")
SRC = Path(os.environ["QUERIES"])
KEYS = Path(os.environ.get("KEYS") or f"/home/leemour/.cache/wcat-bench2/data/{SIZE}/keys.json")
STATE = Path(f"/home/leemour/.cache/wcat-bench2/stores/{SIZE}/wcat-3.10.11/store/state.json")
keys = {k["id"]: k for k in json.loads(KEYS.read_text())}
refmap = json.loads(STATE.read_text())["keys"]
# Three key records the store holds under another ref (the same fix as context-fields/replay.py).
refmap.update({"2d86a6824b": "document:20", "f2ac259b86": "document:124"} if SIZE == "1x" else {"034f55cb46": "document:13"})
out = Path(sys.argv[1])
only = set(os.environ["ONLY"].split(",")) if os.environ.get("ONLY") else None
src = [i for i in json.loads(SRC.read_text()) if keys[i["q"]]["type"] != "unanswerable" and (not only or i["q"] in only)]
done = {(d["q"], d["query"]) for d in map(json.loads, out.read_text().splitlines())} if out.exists() else set()
todo = [i for i in src if (i["q"], i["query"]) not in done]
print(out, len(todo), "to run", flush=True)


def run(item):
    started = time.time()
    proc = subprocess.run([str(HERE / "ww"), "search", "all", item["query"], "--json", "--limit", LIMIT],
                          capture_output=True, text=True, timeout=600)
    try:
        refs = [i["ref"] for i in json.loads(proc.stdout)["items"]]
    except Exception:
        refs = None
    ranks = {e: (refs.index(refmap[e]) + 1 if refs and refmap.get(e) in refs else None)
             for e in keys[item["q"]]["evidence"]}
    return {"q": item["q"], "query": item["query"], "refs": refs, "ranks": ranks,
            "s": round(time.time() - started, 1), "err": proc.stderr[-300:] if refs is None else ""}


with out.open("a") as f, ThreadPoolExecutor(int(os.environ.get("JOBS", "4"))) as pool:
    for n, row in enumerate(pool.map(run, todo)):
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        f.flush()
        if n % 10 == 0:
            print(n, len(todo), flush=True)
