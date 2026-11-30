#!/usr/bin/env python3
"""The 5 questions through wcat, each with and without `later`: same hits?, bytes, median seconds, what sits under each
hit. wcat puts `later` on by default since cli-core 3.7.0; `--no-later` gives the plain page.

    python3 run.py   # paths at the top; the store is a copy of the simple check's, never the original
"""

import json
import statistics
import subprocess
import sys
import time
from pathlib import Path


WORK = Path("/home/leemour/.cache/agent-tmp/later-release")
# The released @wirecat/wirecat, installed with pnpm add -g; the store is a copy of the simple check's.
BIN = Path("/home/leemour/.local/share/pnpm")
OUT = WORK / "runs"
QUERIES = [
    "where is our anniversary dinner?",
    "which apartment are we viewing on Saturday?",
    "when is my dentist appointment?",
    "what is my parking space number at work?",
    "when is the trail race with Yunfei?",
]
RUNS = 3

NODE_BIN = "/home/leemour/.nvm/versions/node/v24.19.0/bin"
HOME = WORK / "store/home"


class Store:
    """WcatStore.argv() and env() from wcatbench, copied: that package needs its own venv. D-Bus off: no keyring."""

    home = HOME

    def env(self):
        return {"PATH": f"{BIN}:{NODE_BIN}:/usr/bin:/bin", "HOME": str(HOME),
                "XDG_CONFIG_HOME": str(HOME / ".config"), "XDG_STATE_HOME": str(HOME / ".local/state"),
                "XDG_DATA_HOME": str(HOME / ".local/share"), "XDG_CACHE_HOME": str(HOME / ".cache"),
                "TMPDIR": str(WORK / "store/tmp"), "DBUS_SESSION_BUS_ADDRESS": "disabled:", "TZ": "UTC",
                "LANG": "C.UTF-8"}

    def argv(self, args):
        return [str(BIN / "wcat-wirecat"), "--wcat-dispatch", *args]


def last_json(stdout):
    for line in reversed(stdout.strip().splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
    return {}


store = Store()
OUT.mkdir(exist_ok=True)


def run(query, later):
    args = ["search", "all", query, "--limit", "10", "--json", *([] if later else ["--no-later"])]
    started = time.perf_counter()
    done = subprocess.run(store.argv(args), env=store.env(), cwd=store.home, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, check=False, timeout=600)
    seconds = time.perf_counter() - started
    if done.returncode != 0:
        raise SystemExit(f"exit {done.returncode}: {done.stdout[-500:]} {done.stderr[-500:]}")
    return done.stdout, seconds


rows = []
for n, query in enumerate(QUERIES):
    result = {"query": query}
    for later in (False, True):
        times, out = [], ""
        for _ in range(RUNS):
            out, seconds = run(query, later)
            times.append(seconds)
        name = "later" if later else "plain"
        (OUT / f"q{n + 1}-{name}.json").write_text(out)
        reply = last_json(out)
        result[name] = {"bytes": len(out.encode()), "median_s": round(statistics.median(times), 2), "times": times,
                        "items": reply.get("items", [])}
    plain_refs = [i["ref"] for i in result["plain"]["items"]]
    later_refs = [i["ref"] for i in result["later"]["items"]]
    print(f"\n## {query}")
    print(f"same hits: {plain_refs == later_refs}")
    print(f"bytes {result['plain']['bytes']} -> {result['later']['bytes']} "
          f"(+{100 * (result['later']['bytes'] / result['plain']['bytes'] - 1):.1f}%), "
          f"median s {result['plain']['median_s']} -> {result['later']['median_s']}")
    for i, item in enumerate(result["later"]["items"]):
        mark = "*" if "later" in item else " "
        print(f" {mark}{i + 1:2} {item['kind']:8} {str(item.get('timestamp'))[:16]} {item['excerpt'][:90]!r}")
        for one in item.get("later", []):
            print(f"       -> {one['kind']:8} {one['timestamp'][:16]} {one['excerpt'][:110]!r}")
    rows.append({k: v for k, v in result.items()})
(OUT / "summary.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
