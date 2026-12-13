"""Show one cell's answers and both judges' verdicts for given questions (read-only).

usage: cellq.py <joint folder> <plan.json> <cell> <question>...
"""

import importlib.util
import json
import os
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "joint_pt", Path(os.environ["WT"]) / "scripts/provider-tier/joint.py"
)
joint = importlib.util.module_from_spec(spec)
sys.modules["joint_pt"] = joint
spec.loader.exec_module(joint)

out, plan, cell, *questions = sys.argv[1:]
plan = json.loads(Path(plan).read_text())
for name in plan["sets"]:
    folder = Path(out) / name
    mapping = json.loads((folder / "blind-map.json").read_text())
    verdicts = joint.verdicts_of(folder, mapping)
    sheets = {s["question"]: s for s in json.loads((folder / "sheets.json").read_text())}
    for q in questions:
        if q not in mapping:
            continue
        for letter, row in mapping[q].items():
            if not row.startswith(cell + "#"):
                continue
            text = next(a["text"] for a in sheets[q]["answers"] if a["letter"] == letter)
            said = {j: ((v.get((row, q)) or {}).get("verdict"), (v.get((row, q)) or {}).get("reason", "")[:200])
                    for j, v in verdicts.items()}
            print("==", q, row, "| asked:", sheets[q]["asked"], "| key:", sheets[q]["key"])
            print("answer:", text[:500].replace("\n", " "))
            print("verdicts:", said)
