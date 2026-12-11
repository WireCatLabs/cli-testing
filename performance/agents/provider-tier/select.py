"""Draw the provider-tier question set from memory-r3's held-out and unans-1 keys, before any session.

The rule is fixed here and the draw is seeded, so the same inputs always give the same set:

- Keys: keys-reviewed.json where a set has one (the post-run key review of 2026-12-06), else keys.json. A key the
  review touched (`key_review`), dropped, or listed in scoring-exclusions*.json is out.
- Token cap: the median input tokens of the question's earlier wcat sessions (memory-r3 rows whose name starts with
  `wcat`, Hermes with gpt-5.6-terra) must be under CAP. It keeps a session from costing hundreds of thousands of
  tokens. The no-answer stratum is exempt; the 30-call guard bounds its cost. Earlier correctness is never read.
- Strata and quotas: QUOTAS below. Inside a stratum the ids are sorted, shuffled with SEED and the first n taken.

  python3 -I select.py --data <memory-r3 sealed folder> --runs <memory-r3 runs/v3/1x folder> --out <folder>

Writes pool.json (every eligible question with its stratum and token median) and selection.json (the drawn ids).
"""

import argparse
import json
import random
import statistics
from collections import Counter
from pathlib import Path

SETS = ("heldout-1", "heldout-2", "heldout-3", "unans-1")
CAP = 100_000
SEED = 20261211
QUOTAS = {"single": 5, "latest": 6, "list": 3, "multi": 3, "date": 3, "none": 4}
STRATUM = {
    "single": "single",
    "update": "latest",
    "cancel": "latest",
    "aggregation": "list",
    "multisource": "multi",
    "temporal": "date",
    "unanswerable": "none",
}


def load_keys(data: Path) -> dict[str, dict]:
    keys = {}
    for name in SETS:
        folder = data / name
        reviewed = folder / "keys-reviewed.json"
        path = reviewed if reviewed.exists() else folder / "keys.json"
        excluded = set()
        for extra in folder.glob("scoring-exclusions*.json"):
            excluded |= set(json.loads(extra.read_text())["ids"])
        for key in json.loads(path.read_text()):
            if key["id"] in excluded or key.get("key_review"):
                continue
            keys[key["id"]] = key | {"set": name}
    return keys


def wcat_inputs(runs: Path) -> dict[str, list[int]]:
    seen: dict[str, list[int]] = {}
    for name in SETS:
        for results in sorted((runs / name).glob("*/results.jsonl")):
            for line in results.open():
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                tokens = (row.get("usage") or {}).get("input_tokens")
                if row.get("outcome") == "completed" and str(row.get("row", "")).startswith("wcat") and tokens:
                    seen.setdefault(row["question"], []).append(tokens)
    return seen


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    keys = load_keys(args.data)
    inputs = wcat_inputs(args.runs)
    pool = []
    for qid, key in sorted(keys.items()):
        sessions = inputs.get(qid, [])
        if not sessions:
            continue
        median = statistics.median(sessions)
        kind = "none" if not key.get("answerable", True) else STRATUM.get(key.get("type", ""), "")
        # The cap tracks how long GPT searched before. On a question with no answer that is how long it kept
        # looking, so capping that stratum would keep only the ones GPT gave up on early.
        if kind and (median < CAP or kind == "none"):
            pool.append({
                "id": qid,
                "set": key["set"],
                "stratum": kind,
                "shape": key.get("v3_type"),
                "earlier_wcat_sessions": len(sessions),
                "median_input_tokens": int(median),
            })

    rng = random.Random(SEED)
    selection = []
    for kind, n in QUOTAS.items():
        ids = sorted(item["id"] for item in pool if item["stratum"] == kind)
        rng.shuffle(ids)
        if len(ids) < n:
            raise SystemExit(f"stratum {kind}: {len(ids)} eligible, quota {n}")
        selection += [{"id": qid, "stratum": kind} for qid in ids[:n]]

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "pool.json").write_text(json.dumps(pool, indent=2) + "\n")
    summary = {"seed": SEED, "cap_median_input_tokens": CAP, "quotas": QUOTAS, "questions": selection}
    (args.out / "selection.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("eligible", len(pool), dict(Counter(item["stratum"] for item in pool)))
    chosen = {item["id"] for item in selection}
    medians = [item["median_input_tokens"] for item in pool if item["id"] in chosen]
    print("selected", len(selection), "median input of earlier wcat sessions", int(statistics.median(medians)),
          "max", max(medians))


if __name__ == "__main__":
    main()
