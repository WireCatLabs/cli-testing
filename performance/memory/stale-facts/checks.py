"""Data checks, run as code before every stage. Any failure exits 1 and the stage does not start.

Usage: python3 checks.py <dataset folder> [--stores <stores folder>]
With --stores it also checks that every wcat memory store holds the statuses its state should hold.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

BACKGROUND = Path.home() / ".local/share/wcatbench/datasets/synthetic-10000-e99e1e52/corpus.jsonl"
KIND_OF_BACKGROUND = {"telegram": "message", "mail": "mail", "notes": "notes", "meetings": "meetings"}
EXPECTED_STATUS = {
    "linked": {"memory_old": "superseded", "memory_new": "confirmed"},
    "not-linked": {"memory_old": "confirmed", "memory_new": "confirmed"},
    "invalidated": {"memory_old": "stale", "memory_new": "confirmed"},
}
# Weekdays and months occur all over the background ("comments by Thursday please"). For such a value the check
# covers the other chains and every look-alike, not the background, and says so.
COMMON = {d.lower() for d in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")}
GENERATOR_ID = re.compile(r"\b[PMC]\d+-(?:old|new|L\d|prop|rej|proposal|rejection|ev|mem)", re.I)


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, bool, str]] = []

    def check(self, name: str, ok: bool, detail: str = "") -> None:
        self.rows.append((name, ok, detail))
        print(f"{'PASS' if ok else 'FAIL'}  {name}{'  ' + detail if detail else ''}")

    @property
    def failed(self) -> int:
        return sum(not ok for _, ok, _ in self.rows)


def word(value: str) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w){re.escape(value)}(?!\w)", re.I)


def percentile(values: list[int], share: float) -> int:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--stores", type=Path)
    args = parser.parse_args()
    data = args.dataset
    report = Report()
    key = json.loads((data / "key.json").read_text())
    records = {r["id"]: r for r in map(json.loads, (data / "records.jsonl").open())}
    memories = {}
    for state in ("linked", "not-linked", "invalidated"):
        for row in map(json.loads, (data / f"memories-{state}.jsonl").open()):
            memories[row["id"]] = row
    everything = {**records, **memories}
    owned: dict[str, str] = {}
    role: dict[str, str] = {}
    for chain in key["chains"]:
        for rid, info in chain["records"].items():
            owned[info["id"]], role[info["id"]] = chain["id"], info["role"]
        for rid, rec_id in chain["lookalikes"].items():
            owned[rec_id], role[rec_id] = chain["id"], "lookalike"
    background_ids = [i for i in records if i not in owned]

    # 1. Each old and current value appears only in its own chain's records, and nowhere in the background.
    full_background = [json.loads(line)["text"] for line in BACKGROUND.open()]
    for chain in key["chains"]:
        for side in ("old", "current"):
            value = chain[side]["value"]
            pattern = word(value)
            common = value.lower() in COMMON
            strays = [i for i, r in everything.items() if pattern.search(r["text"]) and owned.get(i) != chain["id"]
                      and (not common or i in owned)]
            in_lookalikes = [i for i, r in everything.items()
                             if pattern.search(r["text"]) and role.get(i) == "lookalike" and owned.get(i) == chain["id"]]
            hits_bg = 0 if common else sum(bool(pattern.search(t)) for t in full_background)
            scope = "chains and look-alikes only (a weekday)" if common else "10k background"
            report.check(f"unique {chain['id']} {side} '{value}'", not strays and not in_lookalikes and not hits_bg,
                         f"other records {len(strays)}, own look-alikes {len(in_lookalikes)}, {scope} {hits_bg}")

    # 2. Chain records do not stand out by length or time of day.
    background_rows = [json.loads(line) for line in BACKGROUND.open()]
    lengths: dict[str, list[int]] = {}
    for row in background_rows:
        lengths.setdefault(KIND_OF_BACKGROUND[row["kind"]], []).append(len(row["text"]))
    hours_bg = {int(row["timestamp"][11:13]) for row in background_rows}
    for rec_id, chain_id in owned.items():
        r = everything[rec_id]
        if r["kind"] == "memory":
            continue
        low, high = percentile(lengths[r["kind"]], 0.02), percentile(lengths[r["kind"]], 0.98)
        n = len(r["text"])
        report.check(f"length {chain_id} {role[rec_id]} {r['kind']}", low <= n <= high, f"{n} chars, background {low}-{high}")
        report.check(f"hour {chain_id} {role[rec_id]}", int(r["timestamp"][11:13]) in hours_bg, r["timestamp"][11:16])
    for group in ("chain", "lookalike"):
        ids = [i for i in owned if (role[i] == "lookalike") == (group == "lookalike") and everything[i]["kind"] != "memory"]
        print(f"INFO  mean length {group}: {statistics.mean(len(everything[i]['text']) for i in ids):.0f} chars, n={len(ids)}")
    print(f"INFO  mean length background sample: "
          f"{statistics.mean(len(records[i]['text']) for i in background_ids):.0f} chars, n={len(background_ids)}")
    longer = 0
    pairs = 0
    for chain in key["chains"]:
        by_role = {info["role"]: everything[info["id"]] for info in chain["records"].values()}
        if "old" in by_role and "new" in by_role:
            pairs += 1
            longer += len(by_role["new"]["text"]) > len(by_role["old"]["text"])
    print(f"INFO  new record longer than old: {longer} of {pairs} chains")

    # 3. Explicit chains name the old value in the new record; implicit and cross-source chains never do.
    for chain in key["chains"]:
        new = [everything[info["id"]] for info in chain["records"].values() if info["role"] == "new"]
        if not new:
            continue
        named = any(word(chain["old"]["value"]).search(r["text"]) for r in new)
        if chain["group"] == "explicit":
            report.check(f"explicit {chain['id']} names the old value", named)
        elif chain["group"] in ("implicit", "cross-source"):
            report.check(f"implicit {chain['id']} never names the old value", not named)

    # 4. No generator id or record id in any exported name or identifier.
    exported = [p for p in (data / "ceiling" / "export").rglob("*") if p.is_file()]
    text = "\n".join(p.read_text() for p in exported) + "\n".join(str(p) for p in exported)
    report.check("no generator id in the export", not GENERATOR_ID.search(text))
    leaked = [i for i in everything if i in text]
    report.check("no record id in the export", not leaked, f"{len(leaked)} found")
    search_names = "\n".join(p.read_text() for p in (data / "ceiling" / "search").iterdir())
    report.check("no generator id in the ceiling search files", not GENERATOR_ID.search(search_names))

    # 5. Every memory store holds the statuses the key says (after the build).
    if args.stores:
        for state, expected in EXPECTED_STATUS.items():
            path = args.stores / f"wcat-{state}" / "statuses.json"
            if not path.exists():
                report.check(f"memory statuses {state}", False, f"{path} missing")
                continue
            held = json.loads(path.read_text())
            for chain in key["chains"]:
                for info in chain["records"].values():
                    if info["role"] in expected:
                        want = expected[info["role"]]
                        if info["role"] == "memory_old" and not any(
                            i["role"] == "memory_new" for i in chain["records"].values()
                        ):
                            want = "confirmed"
                        got = held.get(info["id"])
                        report.check(f"memory {state} {chain['id']} {info['role']}", got == want, f"{got}, want {want}")

    print(f"\n{len(report.rows) - report.failed} passed, {report.failed} failed")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
