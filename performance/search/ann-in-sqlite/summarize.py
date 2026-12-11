"""Prints the README's tables from a results folder of run.py and bench.ts output (totals only, no ids).

  python3 -I summarize.py <results folder>
"""

import csv
import json
import sys
from pathlib import Path


def main() -> None:
  folder = Path(sys.argv[1])
  print("| Variant | Depth | Filter | Mode | Recall@10 | Recall@50 | Median ms | p90 ms | Read MB | RSS MB | Load | "
        "Heap MB | Mapped MB | Notes |")
  print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
  for path in sorted(folder.glob("*.warm.csv")) + sorted(folder.glob("*.cold.csv")):
    for row in csv.DictReader(path.open()):
      print(f"| {path.name.split('.')[0]} | {row['depth']} | {row['filter']} | {row['mode']} | {row['recall10']} | "
            f"{row['recall50']} | {row['median_ms']} | {row['p90_ms']} | {row['read_mb_median']} | {row['max_rss_mb']} | "
            f"{row['load1']} | {row.get('rss_anon_mb', '')} | {row.get('rss_file_mb', '')} | {row.get('extra', '')} |")
  print()
  print("| Variant | Vectors | Build s | Index MB | Side tables MB | Insert 1,000 ms | Delete 1,000 ms |")
  print("|---|---|---|---|---|---|---|")
  for path in sorted(folder.glob("*.build.json")):
    name = path.name.split(".")[0]
    lines = path.read_text().splitlines()
    if not lines:
      continue
    build = json.loads(lines[0])
    upkeep_path = folder / f"{name}.upkeep.json"
    upkeep = json.loads(upkeep_path.read_text()) if upkeep_path.exists() else {}
    sizes = build.get("bytes", {})
    index = sizes.get("index", 0) if isinstance(sizes, dict) else sizes
    side = sizes.get("vectors", 0) + sizes.get("meta", 0) if isinstance(sizes, dict) else 0
    print(f"| {name} | {build.get('n')} | {build.get('buildMs', 0) / 1000:.0f} | {index / 1e6:.0f} | {side / 1e6:.0f} | "
          f"{upkeep.get('insertMs', 0):.0f} | {upkeep.get('deleteMs', 0):.0f} |")


if __name__ == "__main__":
  main()
