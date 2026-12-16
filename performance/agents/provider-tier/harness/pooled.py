"""Top minus small tier, pooled over chosen providers, from a joint tables.json (read-only).

The pre-registered pooled figure (all 3 providers) is in tables.json itself; this prints it per provider set, with
the same bootstrap interval and sign test as wcatbench's joint.py. Needs WT on PYTHONPATH via env.sh:

  python -I pooled.py $PT_DIR/joint-final/tables.json
"""

import importlib.util
import json
import os
import statistics
import sys
from pathlib import Path

WT = Path(os.environ["WT"])
spec = importlib.util.spec_from_file_location("joint_pt", WT / "scripts/provider-tier/joint.py")
joint = importlib.util.module_from_spec(spec)
sys.modules["joint_pt"] = joint
spec.loader.exec_module(joint)

t = json.loads(Path(sys.argv[1]).read_text())
per = {tuple(k.split("|")): v for k, v in t["per_question"].items()}
SETS = {
    "Claude and Codex": [("cc-opus", "cc-haiku"), ("cx-astra", "cx-luna")],
    "Kimi": [("oc-k31pro", "oc-k3")],
    "Claude, Codex and Kimi": [("cc-opus", "cc-haiku"), ("cx-astra", "cx-luna"), ("oc-k31pro", "oc-k3")],
}
for label, members in SETS.items():
    diffs = [
        statistics.fmean(per[(a, q)]) - statistics.fmean(per[(b, q)])
        for a, b in members
        for q in t["answerable"]
        if (a, q) in per and (b, q) in per
    ]
    low, high = joint.interval(diffs)
    print(
        f"{label}: n {len(diffs)}, {100 * statistics.fmean(diffs):+.1f} points, "
        f"interval {100 * low:+.1f} to {100 * high:+.1f}, sign test p {joint.sign_test(diffs):.3f}"
    )
