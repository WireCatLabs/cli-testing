#!/usr/bin/env python3
"""The 50 LifeBench questions of the model comparison, fixed before any run, in batches of 10, 10 and 30.

    python3 -I sample.py > sample.json

Questions come from stage 1's 348 (../lifebench/claude-stage1-answers.jsonl), grouped by their first category and
taken round-robin across the groups in a seeded order, so every batch covers the categories about evenly.
"""

import json
import random
from collections import defaultdict
from pathlib import Path

ANSWERS = Path(__file__).resolve().parent.parent / "lifebench/claude-stage1-answers.jsonl"
SEED = 20261128
BATCHES = (10, 10, 30)

groups = defaultdict(set)
for line in ANSWERS.read_text().splitlines():
    row = json.loads(line)
    groups[row["categories"][0]].add(row["id"])
rng = random.Random(SEED)
queues = {name: rng.sample(sorted(ids), len(ids)) for name, ids in sorted(groups.items())}
order = rng.sample(sorted(queues), len(queues))
picked = []
while len(picked) < sum(BATCHES):
    for name in order:
        if queues[name] and len(picked) < sum(BATCHES):
            picked.append(queues[name].pop())
batches, start = [], 0
for size in BATCHES:
    batches.append(picked[start:start + size])
    start += size
print(json.dumps({"seed": SEED, "batches": batches}, indent=2))
