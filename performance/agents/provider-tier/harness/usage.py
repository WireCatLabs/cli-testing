"""Per-cell session counts and token totals from the full-run results (read-only)."""

import glob
import json
import os
import statistics
from collections import defaultdict

runs = f"{os.environ['WCATBENCH_R3_RUNS']}/1x"
cells = defaultdict(list)
for f in glob.glob(f"{runs}/*/*-r[12]/results.jsonl"):
    stage = f.split("/")[-2]
    cell = stage.rsplit("-r", 1)[0]
    for line in open(f):
        r = json.loads(line)
        if r["outcome"] in ("completed", "answered"):
            cells[cell].append(r)
for cell, rs in sorted(cells.items()):
    tok = [(r.get("usage") or {}).get("input_tokens") or 0 for r in rs]
    cache = [(r.get("usage") or {}).get("cache_read_tokens") or 0 for r in rs]
    out = [(r.get("usage") or {}).get("output_tokens") or 0 for r in rs]
    calls = [(r.get("r3") or {}).get("memory") or 0 for r in rs]
    stops = sum(1 for c in calls if c >= 30)
    print(f"{cell:10} sessions {len(rs):3} input total {sum(tok) / 1e6:.2f}M (cache read {sum(cache) / 1e6:.2f}M) "
          f"output {sum(out) / 1e3:.0f}k median input {statistics.median(tok) / 1e3:.0f}k calls median "
          f"{statistics.median(calls)} at the 30-call stop {stops}")
