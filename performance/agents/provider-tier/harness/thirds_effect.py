"""Per cell, right runs with and without the third reads, on answerable and on no-answer questions (read-only).

Shows whether the third reader (a contestant model) leaned toward its own family. Needs WT (a wcatbench checkout) on
PYTHONPATH via env.sh, PT_DIR, and the joint folder as the first argument:

  python -I thirds_effect.py $PT_DIR/joint-final
"""

import importlib.util
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

WT = Path(os.environ["WT"])
OUT = Path(sys.argv[1])
PLAN = json.loads((Path(os.environ["PT_DIR"]) / "plan.json").read_text())
spec = importlib.util.spec_from_file_location("joint_pt", WT / "scripts/provider-tier/joint.py")
joint = importlib.util.module_from_spec(spec)
sys.modules["joint_pt"] = joint
spec.loader.exec_module(joint)
r3 = joint.report3

added: dict = defaultdict(lambda: [0, 0])  # (family, cell) -> [answerable, no-answer] runs the third reads made right
for name, s in PLAN["sets"].items():
    folder = OUT / name
    bank = joint.bank_of(name, s.get("keys", ""))
    answerable = {q for q in s["questions"] if bank.answerable(q)}
    mapping = json.loads((folder / "blind-map.json").read_text())
    verdicts = joint.verdicts_of(folder, mapping)
    thirds = r3.third_reads(folder / "third-reads.jsonl")
    for line in (folder / "results.jsonl").read_text().splitlines():
        r = json.loads(line)
        if not joint.round_r3.valid_session(r):
            continue
        key = (r["row"], r["question"])
        gain = bool(r3.run_outcome(verdicts, key, thirds)) - bool(r3.run_outcome(verdicts, key, {}))
        cell = (PLAN["cells"][r["cell"]].get("family", ""), r["cell"])
        added[cell][0 if r["question"] in answerable else 1] += gain
print("| Family | Cell | Added on answerable | Added on no-answer |")
print("| --- | --- | ---: | ---: |")
for (family, cell), (ans, none) in sorted(added.items()):
    print(f"| {family} | {cell} | {ans} | {none} |")
