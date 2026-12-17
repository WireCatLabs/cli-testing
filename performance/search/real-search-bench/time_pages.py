"""NEED-96 (2026-12-17): `wcat search all` page time, cold then warm, on dev questions. No model calls.

  SB_KEYS=v5.1 python3 -I time_pages.py <prefix> <n>     the first n dev questions, in keys order

Cold: the store copy's files (the bench copy under stores/full, never the live store) dropped from the page cache with
posix_fadvise DONTNEED, then one run; warm: the same question again at once. Same jail as search_bench.py (no
network). Prints the seconds only; writes reviews/search-bench-v5/time-<prefix>.json.
"""
import json
import os
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import idea6  # noqa: E402
import search_bench as sb  # noqa: E402

STORE_DIR = idea6.STORE_DB.parent


def drop() -> None:
  for path in STORE_DIR.rglob("*"):
    if path.is_file():
      fd = os.open(path, os.O_RDONLY)
      os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
      os.close(fd)


def main(prefix: str, n: int) -> None:
  qs = [(q, v) for q, v in sb.questions().items() if v.get("set") != "new17"][:n]
  out = {"cold": [], "warm": []}
  for q, v in qs:
    argv = ["wcat", "search", "all", v["question"], "--compact"]
    drop()
    cold = sb.execute(sb.wcat_jail(prefix, argv))
    warm = sb.execute(sb.wcat_jail(prefix, argv))
    if cold["exit"] or warm["exit"]:
      sys.exit(f"exit {cold['exit']}/{warm['exit']}: {cold['stderr_tail']}")
    out["cold"].append(cold["seconds"])
    out["warm"].append(warm["seconds"])
    print(f"cold {cold['seconds']} s, warm {warm['seconds']} s", flush=True)
  for k in ("cold", "warm"):
    s = sorted(out[k])
    print(f"{k}: median {statistics.median(s):.1f} s, p90 {s[int(len(s) * 0.9) - 1 if len(s) < 10 else int(len(s) * 0.9)]:.1f} s")
  (sb.OUT / f"time-{prefix}.json").write_text(json.dumps(out))


if __name__ == "__main__":
  main(sys.argv[1], int(sys.argv[2]))
