"""Runs bench.ts queries for one built variant, cold and warm, and prints one CSV row per depth, filter and mode.

  python3 -I run.py <family> <db> <queries.f32> <truth.json> <filters.json> <depths,...> <filters,...> <modes> [csv of queries]

Cold: before each query the variant's database files are dropped from the page cache with posix_fadvise(DONTNEED)
(no root needed), then a fresh process opens the database and runs that one query. Warm: one process runs every query
twice and the second pass is timed. Recall is the share of the exact top 10 / top 50 (truth.json) a variant returned.
The bench prints chunk ids; they stay in the per-query file given last, never in the summary.
"""

import csv
import json
import os
import statistics
import subprocess
import sys
from pathlib import Path

BENCH = Path(__file__).with_name("bench.ts")
# vectorlite keeps its graph in a file of its own: <db> is then "<database>,<index file>".
VECTORLITE = Path(__file__).with_name("vectorlite.ts")
# usearch: <db> is "<index file>,<f32|f16|i8>".
USEARCH = Path(__file__).with_name("usearch.ts")


# The separate-index study (../vector-index-file): <db> is "<sqlite file>,<index file>,<options>" for hybrid and
# "<lance folder>,<options>" for lance.
HYBRID = Path(__file__).parent.parent / "vector-index-file" / "hybrid.ts"
LANCE = Path(__file__).parent.parent / "vector-index-file" / "lance.ts"


def files(db: str) -> list[str]:
  found = []
  for part in db.split(","):
    if os.path.isdir(part):
      found += [os.path.join(root, name) for root, _, names in os.walk(part) for name in names]
    else:
      found += [part + suffix for suffix in ("", "-wal", "-shm")]
  return found


def evict(db: str) -> None:
  for path in files(db):
    if not os.path.isfile(path):
      continue
    fd = os.open(path, os.O_RDONLY)
    try:
      os.fdatasync(fd)
      os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    finally:
      os.close(fd)


def bench(family: str, db: str, queries: str, depth: int, filter_: dict, first: int, last: int, passes: int) -> dict:
  tail = [queries, str(depth), json.dumps(filter_), str(first), str(last), str(passes)]
  if family == "hybrid":
    args = ["node", str(HYBRID), "query", db, *tail]
  elif family == "lance":
    args = ["node", str(LANCE), "query", db, *tail]
  elif family == "usearch":
    args = ["node", str(USEARCH), "query", db, *tail]
  elif family == "vectorlite":
    args = ["node", str(VECTORLITE), "query", *db.split(","), *tail]
  else:
    args = ["node", str(BENCH), "query", family, db, *tail]
  done = subprocess.run(args, capture_output=True, text=True, check=True)
  return json.loads(done.stdout.strip().splitlines()[-1])


def quantile(values: list[float], share: float) -> float:
  ordered = sorted(values)
  return ordered[min(len(ordered) - 1, int(len(ordered) * share))]


def main() -> None:
  family, db, queries, truth_path, filters_path, depths, names, modes = sys.argv[1:9]
  detail_path = sys.argv[9] if len(sys.argv) > 9 else None
  truth = json.loads(Path(truth_path).read_text())
  filters = json.loads(Path(filters_path).read_text())
  count = len(truth["none"]["top"])
  out = csv.writer(sys.stdout)
  out.writerow(["family", "depth", "filter", "filter_rows", "mode", "recall10", "recall50", "median_ms", "p90_ms",
                "open_ms", "read_mb_median", "max_rss_mb", "load1", "rss_anon_mb", "rss_file_mb", "extra"])
  detail = open(detail_path, "a", newline="") if detail_path else None
  detail_out = csv.writer(detail) if detail else None
  for name in names.split(","):
    top = truth[name]["top"]
    for depth in [int(d) for d in depths.split(",")]:
      for mode in modes.split(","):
        load = os.getloadavg()[0]
        anon, mapped = 0.0, 0.0
        if mode == "warm":
          result = bench(family, db, queries, depth, filters[name], 0, count - 1, 2)
          rows = [row for row in result["rows"] if row["pass"] == 2]
          reads, rss, opens = [result["readBytes"] / 1e6], result["maxRssKb"] / 1024, [result["openMs"]]
          anon, mapped = result.get("rssAnonKb", 0) / 1024, result.get("rssFileKb", 0) / 1024
        else:
          rows, reads, rss, opens = [], [], 0.0, []
          for q in range(count):
            evict(db)
            result = bench(family, db, queries, depth, filters[name], q, q, 1)
            rows += result["rows"]
            reads.append(result["readBytes"] / 1e6)
            opens.append(result["openMs"])
            rss = max(rss, result["maxRssKb"] / 1024)
            anon = max(anon, result.get("rssAnonKb", 0) / 1024)
            mapped = max(mapped, result.get("rssFileKb", 0) / 1024)
        # Per-query notes a variant reports (which path the planner took, how many candidates it pulled, short
        # answers), as counts per value.
        notes: dict[str, int] = {}
        for r in rows:
          for key, value in r.get("note", {}).items():
            notes[f"{key}={value}"] = notes.get(f"{key}={value}", 0) + 1
        recall10 = statistics.mean(len(set(r["ids"][:10]) & set(top[r["q"]][:10])) / max(1, min(10, len(top[r["q"]]))) for r in rows)
        recall50 = statistics.mean(len(set(r["ids"][:50]) & set(top[r["q"]][:50])) / max(1, len(top[r["q"]])) for r in rows)
        ms = [r["ms"] for r in rows]
        out.writerow([family, depth, name, truth[name]["size"], mode, f"{recall10:.4f}", f"{recall50:.4f}",
                      f"{statistics.median(ms):.1f}", f"{quantile(ms, 0.9):.1f}", f"{statistics.median(opens):.1f}",
                      f"{statistics.median(reads):.1f}", f"{rss:.0f}", f"{load:.1f}", f"{anon:.0f}", f"{mapped:.0f}",
                      " ".join(f"{k}:{v}" for k, v in sorted(notes.items()))])
        sys.stdout.flush()
        if detail_out:
          for r in rows:
            detail_out.writerow([family, depth, name, mode, r["q"], f"{r['ms']:.2f}"])
  if detail:
    detail.close()


if __name__ == "__main__":
  main()
