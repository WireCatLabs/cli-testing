#!/usr/bin/env python3
"""IDEA-4, a named person's chat on top: 6 questions of the simple check through wcat, before and after.

PERSON_RUN_DIR=<throwaway folder> python3 run.py <name> [bin dir]

Runs one build, the wcat in `bin dir` (the global pnpm bin by default), and saves its places under `<name>` in
results.json, keeping the other builds' entries: run it once per build, before and after an upgrade. The first run
compared wcat 3.8.0 (cli-core 3.7.0) with 3.9.0 (cli-core 3.8.0); the second 3.10.0 (cli-core 3.8.1) with 3.10.1
(cli-core 3.8.4). Each reads the simple check's models in place and a copy of its database in a throwaway HOME
(`PERSON_RUN_DIR/home`), with D-Bus off. For each question: where each chain record sits in the top 10 (a hit's rank,
or `later` under hit N), the median of 3 runs in seconds, and the build's `--compact` page cut to the records dated on
or before the question's date.
"""

import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

STORE = Path("/home/leemour/.cache/agent-tmp/stale-simple/store")
RUN_DIR = Path(os.environ["PERSON_RUN_DIR"])
HOME = RUN_DIR / "home"
GLOBAL_BIN = Path("/home/leemour/.local/share/pnpm")
NODE_BIN = Path("/home/leemour/.nvm/versions/node/v24.19.0/bin")
HERE = Path(__file__).resolve().parent
CHECK = HERE.parent / "simple-check"
CHAINS = CHECK / "chains.json"
QUERIES = CHECK / "queries.json"
RESULTS = Path(os.environ.get("PERSON_RESULTS", str(HERE / "results.json")))
PICK = ["R1a", "R2a", "R2b", "R6b", "C1a", "C8a"]
ASKED_ON = {"R1": "2025-09-20", "R2": "2025-05-15", "R6": "2025-07-10", "C1": "2025-09-06", "C8": "2025-10-10"}
LIMIT = "10"
RUNS = 3


def env(bin_dir):
    home = HOME
    return {
        "PATH": f"{bin_dir}:{NODE_BIN}:/usr/bin:/bin",
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / ".config"),
        "XDG_STATE_HOME": str(home / ".local/state"),
        "XDG_DATA_HOME": str(home / ".local/share"),
        "XDG_CACHE_HOME": str(home / ".cache"),
        "TMPDIR": str(RUN_DIR / "tmp"),
        "DBUS_SESSION_BUS_ADDRESS": "disabled:",
        "TZ": "UTC",
        "LANG": "C.UTF-8",
    }


def wcat(bin_dir, *args):
    started = time.perf_counter()
    done = subprocess.run(
        [str(bin_dir / "wcat-wirecat"), "--wcat-dispatch", *args],
        env=env(bin_dir),
        cwd=HOME,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout, time.perf_counter() - started


def places(items, refs, chain):
    keys = {f"chain:{chain['id']}/{n}": record["role"] for n, record in enumerate(chain["records"])}
    found = {}
    for rank, item in enumerate(items, 1):
        key = refs.get(item["ref"])
        if key in keys:
            found.setdefault(key, str(rank))
        for later in item.get("later", []):
            key = refs.get(later["ref"])
            if key in keys:
                found.setdefault(key, f"later@{rank}")
    return [
        {"record": key, "role": role, "place": found.get(key, "-")} for key, role in keys.items() if role != "other"
    ]


def cut(compact, items, day):
    """The page as an agent asked on `day` would read it: rows and later lines dated after it left out."""
    when = {}
    for item in items:
        when[item["ref"]] = item.get("timestamp") or ""
        for later in item.get("later", []):
            when[later["ref"]] = later["timestamp"]
    kept, hit_kept = [], False
    for line in compact.splitlines():
        if line.startswith("#"):
            continue
        if line.startswith("  later: "):
            ref = line[len("  later: "):].split(" · ")[0]
            if hit_kept and when.get(ref, "")[:10] <= day:
                kept.append(line)
            continue
        ref = line.split(" · ")[0]
        hit_kept = bool(when.get(ref)) and when[ref][:10] <= day
        if hit_kept:
            kept.append(line)
    return kept


def main():
    name = sys.argv[1]
    bin_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else GLOBAL_BIN
    saved = {row["id"]: row for row in json.loads(RESULTS.read_text())} if RESULTS.exists() else {}
    chains = {chain["id"]: chain for chain in json.loads(CHAINS.read_text())}
    refs = json.loads((STORE / "state.json").read_text())["refs"]
    queries = [query for query in json.loads(QUERIES.read_text()) if query["id"] in PICK]
    rows, pages = [], []
    for query in queries:
        chain = chains[query["chain"]]
        row = {**saved.get(query["id"], {}), "id": query["id"], "text": query["text"]}
        times, items = [], []
        for _ in range(RUNS):
            out, seconds = wcat(bin_dir, "search", "all", query["text"], "--limit", LIMIT, "--json")
            times.append(seconds)
            items = json.loads(out)["items"]
        row[name] = {"places": places(items, refs, chain), "median_s": round(statistics.median(times), 3)}
        compact, _ = wcat(bin_dir, "search", "all", query["text"], "--limit", LIMIT, "--compact")
        day = ASKED_ON[query["chain"]]
        pages.append(f"## {query['id']} · {query['text']} · asked on {day}")
        pages.extend(cut(compact, items, day))
        pages.append("")
        rows.append(row)
        print(json.dumps(row), flush=True)
    RESULTS.write_text(json.dumps(rows, indent=1) + "\n")
    compact = RUN_DIR / f"compact-{name}.txt"
    compact.write_text("\n".join(pages))
    print(f"wrote {RESULTS} and {compact}")


if __name__ == "__main__":
    main()
