"""Shows one dumped query's merged page under a variant: rank, source, rank in source, cosine, found by, key mark.

python3 look.py <size> <set> <question> <query substring> [variant]
"""
import json
import os
import sys
from pathlib import Path

sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], *sys.argv[5:]] + ["__look__", *sys.argv[3:5]]
look_at = sys.argv.index("__look__")
q, sub = sys.argv[look_at + 1], sys.argv[look_at + 2]
sys.argv = sys.argv[:look_at]
src = Path(__file__).with_name("sim.py").read_text().split("rows, retry_rows = {}, {}")[0]
exec(compile(src, "sim.py", "exec"))
spec = sys.argv[3] if len(sys.argv) > 3 else "base"
name, p = parse(spec)  # noqa: F821
for i in queries:  # noqa: F821
    if i["q"] != q or (i["query"] != sub[1:] if sub.startswith("=") else sub not in i["query"]):
        continue
    d = dump_of(i["query"], retry=bool(os.environ.get("ANY")))  # noqa: F821
    keyrefs = {refmap.get(e) for e in KEYS[q]["evidence"]}  # noqa: F821
    print("##", i["query"][:150], "| period", bool(d["period"]))
    merged = merge(d, name, p)  # noqa: F821
    for n, x in enumerate(merged[:12]):
        mark = "KEY" if x["ref"] in keyrefs else ""
        print(f"  {n + 1:2d} src{x['src']} r{x['rank']:<3d} cos {x['cos']:.3f} {str(x['by']):22s} {x['kind']:8s} len {x['len']:5d} {mark}")
    for x in merged[12:]:
        if x["ref"] in keyrefs:
            print(f"  key at {merged.index(x) + 1}: src{x['src']} r{x['rank']} cos {x['cos']:.3f} {x['by']}")
    break
