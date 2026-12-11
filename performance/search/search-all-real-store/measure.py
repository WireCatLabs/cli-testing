"""Times `wcat search all` on the local store, cold (store and model pages evicted) and warm.

Prints one CSV row per run: label, lanes, mode, run, wall_s, user_s, sys_s, disk_read_mb, major_faults, load1, hits.
Query texts come from a file outside the repository (one per line) and are printed only as Q1..Qn.
"""

import csv
import os
import resource
import subprocess
import sys
import time
from pathlib import Path

STORE = Path.home() / ".local/share/WireCat"
EVICT = [STORE / "wirecat.db", *sorted((STORE / "models/text").rglob("*")), *sorted((STORE / "models/runtime").rglob("*"))]


def evict() -> None:
  for path in EVICT:
    if not path.is_file():
      continue
    fd = os.open(path, os.O_RDONLY)
    try:
      os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    finally:
      os.close(fd)


def run(query: str, only: str | None, extra: list[str]) -> tuple[float, float, float, float, int, int]:
  args = [*os.environ.get("WCAT_CMD", "wcat").split(), "search", "all", query, "--compact", *extra]
  if only:
    args += ["--only", only]
  before = resource.getrusage(resource.RUSAGE_CHILDREN)
  started = time.monotonic()
  done = subprocess.run(args, capture_output=True, text=True, env={**os.environ, "NO_COLOR": "1"})
  wall = time.monotonic() - started
  after = resource.getrusage(resource.RUSAGE_CHILDREN)
  hits = sum(1 for line in done.stdout.splitlines() if line[:1] not in ("", "#", " "))
  return (
    wall,
    after.ru_utime - before.ru_utime,
    after.ru_stime - before.ru_stime,
    (after.ru_inblock - before.ru_inblock) * 512 / 1e6,
    after.ru_majflt - before.ru_majflt,
    hits if done.returncode == 0 else -done.returncode,
  )


def main() -> None:
  queries = [line.strip() for line in Path(sys.argv[1]).read_text().splitlines() if line.strip()]
  lanes = sys.argv[2].split(";") if len(sys.argv) > 2 and sys.argv[2] else [""]
  modes = sys.argv[3].split(",") if len(sys.argv) > 3 else ["cold", "warm"]
  runs = int(sys.argv[4]) if len(sys.argv) > 4 else 3
  extra = sys.argv[5].split() if len(sys.argv) > 5 else []
  out = csv.writer(sys.stdout)
  out.writerow(["query", "lanes", "mode", "run", "wall_s", "user_s", "sys_s", "disk_read_mb", "major_faults", "load1", "hits"])
  for index, query in enumerate(queries, 1):
    for only in lanes:
      for mode in modes:
        for attempt in range(1, runs + 1):
          if mode == "cold":
            evict()
          else:
            run(query, only or None, extra) if attempt == 1 else None
          load = os.getloadavg()[0]
          wall, user, system, read_mb, faults, hits = run(query, only or None, extra)
          out.writerow([f"Q{index}", only or "all", mode, attempt, f"{wall:.2f}", f"{user:.2f}", f"{system:.2f}", f"{read_mb:.0f}", faults, f"{load:.1f}", hits])
          sys.stdout.flush()


if __name__ == "__main__":
  main()
