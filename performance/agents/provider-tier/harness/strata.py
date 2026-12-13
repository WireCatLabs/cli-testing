"""Right answers per question type per cell (mean of runs), from a joint tables.json (read-only)."""

import json
import sys
from collections import defaultdict
from pathlib import Path

t = json.load(open(sys.argv[1]))
sel = json.load(open(Path(__file__).resolve().parent.parent / "selection.json"))
stratum = {q["id"]: q["stratum"] for q in sel["questions"]}
out = defaultdict(lambda: defaultdict(float))
n = defaultdict(set)
for key, runs in t["per_question"].items():
    cell, q = key.split("|")
    out[cell][stratum[q]] += sum(runs) / len(runs)
    n[stratum[q]].add(q)
order = ["single", "latest", "list", "multi", "date", "none"]
print("| Row | " + " | ".join(f"{s} (of {len(n[s])})" for s in order) + " |")
print("| --- |" + " ---: |" * len(order))
for cell, by in out.items():
    print(f"| {cell} | " + " | ".join(f"{by[s]:g}" for s in order) + " |")
