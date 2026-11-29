"""Alternate two builds of `search all` on the same store and print each run's seconds and the medians.

Usage: python3 ab.py <rounds> <before wcat-wirecat.js> <after wcat-wirecat.js> [query words...]
Run it with the environment pointing both builds at a copy of the store (MESSAGING_STORE, a throwaway HOME).
Output goes to /dev/null: only the time is kept.
"""
import statistics
import subprocess
import sys
import time

rounds, before, after = int(sys.argv[1]), sys.argv[2], sys.argv[3]
query = sys.argv[4:] or ["ok"]
builds = [("before", before), ("after", after)]
times = {name: [] for name, _ in builds}
for n in range(rounds):
    for name, entry in builds if n % 2 == 0 else builds[::-1]:
        start = time.monotonic()
        done = subprocess.run(["node", entry, "search", "all", *query, "--limit", "10", "--compact"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        times[name].append(time.monotonic() - start)
        print(f"{name},{n + 1},{times[name][-1]:.2f},exit={done.returncode}", flush=True)
for name, values in times.items():
    print(f"median {name} {statistics.median(values):.2f} s  min {min(values):.2f}  max {max(values):.2f}")
