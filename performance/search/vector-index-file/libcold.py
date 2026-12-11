"""Time loading a native search library in a fresh process with its files out of the page cache.

  python3 -I libcold.py <runs> <node script> <file or folder,...>

Every `wcat` run is a new process; after a reboot the library itself is read from disk again. The query rows of
run.py evict only the index, so this adds what loading the library costs: each run evicts the given files, then
times `node <script>` (a script that only loads the library).
"""

import json
import os
import statistics
import subprocess
import sys
import time


def files(paths: str) -> list[str]:
  found = []
  for path in paths.split(","):
    if os.path.isdir(path):
      found += [os.path.join(root, name) for root, _, names in os.walk(path) for name in names]
    else:
      found.append(path)
  return found


def evict(paths: list[str]) -> None:
  for path in paths:
    if not os.path.isfile(path):
      continue
    fd = os.open(path, os.O_RDONLY)
    try:
      os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    finally:
      os.close(fd)


def main() -> None:
  runs, script, paths = int(sys.argv[1]), sys.argv[2], files(sys.argv[3])
  cold, warm = [], []
  for _ in range(runs):
    evict(paths)
    started = time.perf_counter()
    subprocess.run(["node", script], check=True)
    cold.append((time.perf_counter() - started) * 1000)
    started = time.perf_counter()
    subprocess.run(["node", script], check=True)
    warm.append((time.perf_counter() - started) * 1000)
  size = sum(os.path.getsize(p) for p in paths if os.path.isfile(p))
  print(json.dumps({"script": os.path.basename(script), "mb": round(size / 1e6, 1),
                    "cold_ms": round(statistics.median(cold)), "warm_ms": round(statistics.median(warm)),
                    "load1": os.getloadavg()[0]}))


if __name__ == "__main__":
  main()
