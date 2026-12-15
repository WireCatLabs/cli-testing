"""Cold and warm `wcat search all` on a real store, LanceDB against int8 SQLite.

Evicts the store and the LanceDB folder from the page cache with posix_fadvise(DONTNEED) before each cold run and
reports wall time and the largest read_bytes of the process tree (/proc/<pid>/io). Queries come as arguments, so no
real search text is kept here. The int8 run uses a second config folder whose wcat config leaves `vector_backend`
unset; the store is the same.

  python3 cold-owner.py --store ~/.local/share/WireCat --sqlite-config /path/to/xdg-config "query one" "query two"
"""

import argparse
import glob
import os
import subprocess
import time


def drop(store):
  files = glob.glob(os.path.join(store, "wirecat.db*")) + glob.glob(os.path.join(store, "vectors.lance", "**", "*"), recursive=True)
  for path in files:
    if os.path.isfile(path):
      fd = os.open(path, os.O_RDONLY)
      os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
      os.close(fd)


def tree_read(pid):
  total = 0
  for p in [pid] + [int(c) for c in open(f"/proc/{pid}/task/{pid}/children").read().split()]:
    try:
      for line in open(f"/proc/{p}/io"):
        if line.startswith("read_bytes"):
          total += int(line.split()[1])
    except OSError:
      pass
  return total


def run(binary, query, env, store, cold):
  if cold:
    drop(store)
  load = os.getloadavg()[0]
  start = time.time()
  proc = subprocess.Popen([binary, "search", "all", query, "--compact"], env=env,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  peak = 0
  while proc.poll() is None:
    try:
      peak = max(peak, tree_read(proc.pid))
    except OSError:
      pass
    time.sleep(0.2)
  return time.time() - start, peak, load


def main():
  parser = argparse.ArgumentParser()
  parser.add_argument("--store", required=True, help="the folder holding wirecat.db and vectors.lance")
  parser.add_argument("--sqlite-config", required=True, help="XDG_CONFIG_HOME whose wcat config uses int8 SQLite")
  parser.add_argument("--binary", default="wcat")
  parser.add_argument("--cold-runs", type=int, default=2)
  parser.add_argument("queries", nargs="+")
  args = parser.parse_args()

  base = dict(os.environ)
  sqlite = dict(base, XDG_CONFIG_HOME=args.sqlite_config)
  modes = ["cold"] * args.cold_runs + ["warm"]
  for n, query in enumerate(args.queries, 1):
    for label, env in (("lancedb", base), ("sqlite", sqlite)):
      for mode in modes:
        dt, read, load = run(args.binary, query, env, args.store, mode == "cold")
        print(f"q{n}\t{label}\t{mode}\t{dt:.1f}s\tread={read / 1e6:.0f}MB\tload={load:.1f}", flush=True)


if __name__ == "__main__":
  main()
