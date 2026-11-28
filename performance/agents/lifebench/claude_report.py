#!/usr/bin/env python3
"""Tables for the Claude Code stage-1 run: accuracy per setup (micro and macro over LifeBench's nine categories),
the paired difference against files with a bootstrap interval over questions, cost, seconds and tool calls.

    python3 -I claude_report.py --fixture <fenghaoran-348> --run files=<answers>:<judge.json> \
        --run wirecat=<answers>:<judge.json> ... --output claude-stage1-results.json

An answer whose transcript names the answer key, the download or the owner's home, or whose tool calls went to
the network, counts as wrong. Verdicts with two or more failed judge votes are refused: an empty key is not a
wrong answer.
"""

import argparse
import json
import random
import statistics
from collections import defaultdict
from pathlib import Path

ORDER = ("Single_hop", "Multi_hop", "Temporal", "Pattern_recognition(Non-declarative)", "Knowledge_update", "Causal",
         "Conflict", "Hidden_info", "Unanswerable")
SHORT = {"Pattern_recognition(Non-declarative)": "Pattern"}
SEED = 20261127
DRAWS = 10000


def load(spec):
    name, rest = spec.split("=", 1)
    answers, judged = rest.split(":", 1)
    rows = {r["id"]: r for r in json.loads((Path(answers) / "per-question.json").read_text())}
    verdicts = {r["id"]: r for r in next(iter(json.loads(Path(judged).read_text())["runs"].values()))["results"]}
    return name, {qid: row for qid, row in rows.items() if qid in verdicts}, verdicts


def scores(rows, verdicts):
    out, refused, flagged = {}, [], []
    for qid, row in rows.items():
        verdict = verdicts.get(qid)
        if verdict is None or verdict["votes"]["failed"] >= 2:
            refused.append(qid)
            continue
        bad = bool(row["answer_key_mentions"] or row["network_calls"])
        if bad:
            flagged.append(qid)
        out[qid] = 0 if bad else int(verdict["is_correct"])
    return out, refused, flagged


def micro_macro(score, oracle, ids):
    by = defaultdict(list)
    for qid in ids:
        for category in oracle[qid]["categories"]:
            by[category].append(score[qid])
    micro = sum(score[q] for q in ids) / len(ids)
    macro = statistics.mean(sum(v) / len(v) for c, v in by.items())
    return micro, macro, {c: (sum(v), len(v)) for c, v in by.items()}


def paired(a, b, ids, oracle):
    rng = random.Random(SEED)
    diff = (sum(a[q] for q in ids) - sum(b[q] for q in ids)) / len(ids)
    draws, macro_draws = [], []
    for _ in range(DRAWS):
        sample = [rng.choice(ids) for _ in ids]
        draws.append(sum(a[q] - b[q] for q in sample) / len(sample))
        by_a, by_b = defaultdict(list), defaultdict(list)
        for q in sample:
            for c in oracle[q]["categories"]:
                by_a[c].append(a[q])
                by_b[c].append(b[q])
        macro_draws.append(statistics.mean(sum(v) / len(v) for v in by_a.values())
                           - statistics.mean(sum(v) / len(v) for v in by_b.values()))
    draws.sort()
    macro_draws.sort()
    cut = lambda d: (d[int(0.025 * DRAWS)], d[int(0.975 * DRAWS) - 1])  # noqa: E731
    _, macro_a, _ = micro_macro(a, oracle, ids)
    _, macro_b, _ = micro_macro(b, oracle, ids)
    return {"micro": diff, "micro_95": cut(draws), "macro": macro_a - macro_b, "macro_95": cut(macro_draws),
            "a_only": sum(a[q] > b[q] for q in ids), "b_only": sum(b[q] > a[q] for q in ids)}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--run", action="append", required=True, metavar="NAME=ANSWERS:JUDGE")
    parser.add_argument("--baseline", default="files")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--answers", type=Path, help="also write every answer and verdict here, one JSON per line")
    args = parser.parse_args()
    oracle = {r["id"]: r for r in json.loads((args.fixture / "oracle.json").read_text())}
    runs = [load(spec) for spec in args.run]
    scored = {name: scores(rows, verdicts) for name, rows, verdicts in runs}
    report = {"setups": {}, "paired": {}}
    base = scored[args.baseline][0]
    header = "| Setup | Questions | Micro | Macro | vs files, micro (95%) | vs files, macro (95%) | Answers, list price | " \
             "Median s | Median tool calls | Flagged |"
    print(header)
    print("| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |")
    for name, rows, verdicts in runs:
        score, refused, flagged = scored[name]
        ids = sorted(score)
        micro, macro, cats = micro_macro(score, oracle, ids)
        usd = sum(r["list_price_usd_estimate"] or 0 for r in rows.values())
        seconds = statistics.median(r["seconds"] for r in rows.values())
        calls = statistics.median(r["tool_calls"] for r in rows.values())
        entry = {"questions": len(ids), "micro": micro, "macro": macro, "categories": cats, "refused": refused,
                 "flagged": flagged, "answers_usd_list": usd, "usd_per_question": usd / len(rows),
                 "median_seconds": seconds, "max_seconds": max(r["seconds"] for r in rows.values()),
                 "median_tool_calls": calls, "tool_calls": sum(r["tool_calls"] for r in rows.values()),
                 "no_json": sum(bool(r["problem"]) for r in rows.values()),
                 "judge_usd_billed": sum((v.get("usage") or {}).get("cost", 0) for v in verdicts.values())}
        cell = ""
        if name != args.baseline:
            common = sorted(set(ids) & set(base))
            p = paired(score, base, common, oracle)
            report["paired"][name] = {**p, "questions": len(common)}
            cell = (f"{100 * p['micro']:+.1f} ({100 * p['micro_95'][0]:+.1f}…{100 * p['micro_95'][1]:+.1f}) | "
                    f"{100 * p['macro']:+.1f} ({100 * p['macro_95'][0]:+.1f}…{100 * p['macro_95'][1]:+.1f})")
        else:
            cell = " | "
        report["setups"][name] = entry
        print(f"| {name} | {len(ids)} | {100 * micro:.1f} | {100 * macro:.1f} | {cell} | ${usd:.2f} | {seconds:.0f} | "
              f"{calls:.0f} | {len(flagged)} |")
    print()
    print("| Category | Questions | " + " | ".join(name for name, *_ in runs) + " |")
    print("| --- | ---: | " + " | ".join("---:" for _ in runs) + " |")
    for category in ORDER:
        cells = []
        count = None
        for name, *_ in runs:
            right, total = report["setups"][name]["categories"].get(category, (0, 0))
            count = count or total
            cells.append(f"{100 * right / total:.1f}" if total else "-")
        print(f"| {SHORT.get(category, category)} | {count} | " + " | ".join(cells) + " |")
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    if args.answers:
        with args.answers.open("w") as sink:
            for name, rows, verdicts in runs:
                for qid in sorted(rows):
                    row, verdict = rows[qid], verdicts[qid]
                    sink.write(json.dumps({
                        "setup": name, "id": qid, "categories": oracle[qid]["categories"], "answer": verdict["answer"],
                        "correct": scored[name][0].get(qid), "votes": verdict["votes"], "stage": row.get("stage"),
                        "seconds": row["seconds"], "cost_usd_list_price": row["list_price_usd_estimate"],
                        "tool_calls": row["tool_calls"], "tools": row["tools"], "json_reply": not row["problem"],
                        "answer_key_mentions": row["answer_key_mentions"], "network_calls": len(row["network_calls"])},
                        ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
