#!/usr/bin/env python3
"""Tables, paired intervals and the answer file of the model comparison, from the judged runs.

    python3 -I report.py --judge <judge.json> --runs haiku=<dir> --runs sonnet=<dir> --runs opus=<dir> \
      --output results.json --answers answers.jsonl

<dir> is a claude_lifebench.py run folder (rows/<id>.json). The interval is a paired bootstrap over questions; it
takes every verdict as fixed, so judge noise is not in it.
"""

import argparse
import json
import random
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAMPLE = HERE / "sample.json"
SEED = 20261128
DRAWS = 10_000


def interval(diffs, rng):
    means = sorted(sum(rng.choice(diffs) for _ in diffs) / len(diffs) for _ in range(DRAWS))
    return [round(100 * sum(diffs) / len(diffs), 1), round(100 * means[DRAWS // 40], 1),
            round(100 * means[DRAWS - DRAWS // 40 - 1], 1)]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--judge", type=Path, required=True)
    parser.add_argument("--runs", action="append", required=True, metavar="NAME=DIR")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--answers", type=Path, required=True)
    args = parser.parse_args()
    ids = [qid for batch in json.loads(SAMPLE.read_text())["batches"] for qid in batch]
    verdicts = {name: {r["id"]: r for r in run["results"]} for name, run in json.loads(args.judge.read_text())["runs"].items()}
    runs = dict(spec.split("=", 1) for spec in args.runs)
    rows = {name: {qid: json.loads((Path(folder) / "rows" / f"{qid}.json").read_text()) for qid in ids}
            for name, folder in runs.items()}
    models, answers = {}, []
    for name in runs:
        v, r = verdicts[name], rows[name]
        models[name] = {
            "model": r[ids[0]]["init"]["model"], "questions": len(ids),
            "correct": sum(v[q]["is_correct"] for q in ids),
            "weighted_score": round(sum(v[q]["weighted_score"] for q in ids) / len(ids), 3),
            "list_price_usd": round(sum(r[q]["list_price_usd_estimate"] or 0 for q in ids), 2),
            "median_seconds": statistics.median(r[q]["seconds"] for q in ids),
            "max_seconds": max(r[q]["seconds"] for q in ids),
            "median_tool_calls": statistics.median(r[q]["tool_calls"] for q in ids),
            "failed_votes": sum(v[q]["votes"]["failed"] for q in ids),
        }
        answers += [{"model": name, "id": q, "categories": v[q]["categories"], "answer": v[q]["answer"],
                     "correct": int(v[q]["is_correct"]), "weighted_score": v[q]["weighted_score"],
                     "votes": v[q]["votes"], "seconds": r[q]["seconds"], "tool_calls": r[q]["tool_calls"],
                     "tools": r[q]["tools"], "list_price_usd": r[q]["list_price_usd_estimate"]} for q in ids]
    rng = random.Random(SEED)
    names = list(runs)
    pairs = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            pairs[f"{a}-{b}"] = {
                key: interval([float(verdicts[a][q][key]) - float(verdicts[b][q][key]) for q in ids], rng)
                for key in ("is_correct", "weighted_score")
            } | {"only_first": sum(verdicts[a][q]["is_correct"] > verdicts[b][q]["is_correct"] for q in ids),
                 "only_second": sum(verdicts[a][q]["is_correct"] < verdicts[b][q]["is_correct"] for q in ids)}
    args.output.write_text(json.dumps({"models": models, "pairs": pairs, "seed": SEED}, indent=2) + "\n")
    args.answers.write_text("".join(json.dumps(a, ensure_ascii=False) + "\n" for a in answers))
    print(json.dumps({"models": models, "pairs": pairs}, indent=2))


if __name__ == "__main__":
    main()
