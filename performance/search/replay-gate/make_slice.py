#!/usr/bin/env python3
"""Rebuild slice/ from the v3 benchmark's local files. Not needed to run the gate: only to grow or change the slice.

  make_slice.py --corpus corpus.jsonl --sessions rows.json --pages s0-base.jsonl --native native/1x \
      --wcatbench ../wcatbench --size 2000

- corpus: the v3 synthetic corpus (1x), one record per line.
- sessions: the no-model replay's per-session rows (dev, heldout-1, heldout-2 and the import audit's queries, each
  with its calls, group, answer record ids, and for right held-out sessions the store refs its answer cited).
- pages: one replay's pages, to turn a cited store ref into its corpus record by shared 6-word runs.
- native: the 1x native export with imports.json; wcatbench re-exports only the picked records from it.
- stores: the v3 stores folder, whose 1x/small-slice.json pins the corpus checksum the re-export checks.
- wcatbench: a synced checkout (its .venv) with `wcatbench.pipeline.memory_r3` (the v3 round's branch, not yet on
  main).

The slice is every answer record, up to UNIT_SPAN records around it in its unit (a chat-day, a mail thread, a
document's versions: the look-alikes a page must rank it against), and records of every kind at random, in the
corpus's proportions, up to --size. Held-out set 3, unans-1 and the sealed keys are never read.
"""

import argparse
import ast
import collections
import html
import json
import os
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNIT_SPAN = 12
SEED = 20261206
WORDS = re.compile(r"[0-9a-z]+")
JSON_ESCAPE = re.compile(r"\\[nrt]")
MINUTE = re.compile(r"\d{4}-\d\d-\d\d[t ]\d\d:\d\d")


def words(text: str) -> str:
    return " ".join(WORDS.findall(JSON_ESCAPE.sub(" ", html.unescape(text)).casefold()))


def runs_of(text: str, n: int = 6) -> set[str]:
    found = words(text).split()
    return {" ".join(found[i : i + n]) for i in range(len(found) - n + 1)}


def marks(record: dict) -> list[str]:
    meta = record.get("metadata") or {}
    if isinstance(meta, str):
        try:
            meta = ast.literal_eval(meta)
        except (ValueError, SyntaxError):
            meta = {}
    native = meta.get("native") or {}
    names = [record.get("id"), meta.get("filename"), native.get("thrid"), native.get("message_id"),
             native.get("gmail_id")]
    found = [str(n).casefold() for n in names if n and len(str(n)) >= 8]
    stamp = str(record.get("timestamp") or "")
    if len(stamp) >= 16:
        found += [f"{stamp[:10]}t{stamp[11:16]}", f"{stamp[:10]} {stamp[11:16]}"]
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("corpus", "sessions", "pages", "native", "stores", "wcatbench"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--size", type=int, default=2000)
    args = parser.parse_args()

    records = {r["id"]: r for r in map(json.loads, args.corpus.open())}
    record_runs = {i: runs_of(str(r.get("text") or "")) for i, r in records.items()}
    run_count = collections.Counter(x for runs in record_runs.values() for x in runs)
    minute_count = collections.Counter(m for r in records.values() for m in set(marks(r)) if MINUTE.fullmatch(m))
    pages = [json.loads(line)["out"] for line in args.pages.open()]

    def cited(ref: str) -> str | None:
        for page in pages:
            for line in page.splitlines():
                if line.startswith(ref + " · "):
                    runs = runs_of(line)
                    best = max(record_runs, key=lambda i: len(runs & record_runs[i]))
                    if len(runs & record_runs[best]) >= 2:
                        return best
        return None

    sessions = []
    for row in json.loads(args.sessions.read_text()):
        if row["group"] not in ("heldout-failed", "heldout-right", "dev-right", "dev-wrong", "audit-exact",
                                "audit-para"):
            continue
        answers = row["ev"] if row["group"] != "heldout-right" else sorted({c for c in map(cited, row["cited"]) if c})
        if answers:
            sessions.append({"id": f"{row['split']}|{row['row']}|{row['question']}", "group": row["group"],
                             "calls": row["calls"], "answers": answers})
    answers = {a for s in sessions for a in s["answers"]}

    units = collections.defaultdict(list)
    for r in sorted(records.values(), key=lambda r: r["timestamp"]):
        units[str(r.get("unit") or r["id"])].append(r["id"])
    picked = set(answers)
    for a in answers:
        members = units[str(records[a].get("unit") or a)]
        at = members.index(a)
        picked.update(members[max(0, at - UNIT_SPAN // 2) : at + UNIT_SPAN // 2])
    rng = random.Random(SEED)
    rest = collections.defaultdict(list)
    for r in records.values():
        if r["id"] not in picked:
            rest[r["kind"]].append(r["id"])
    room = max(0, args.size - len(picked))
    total = sum(map(len, rest.values()))
    for _, ids in sorted(rest.items()):
        rng.shuffle(ids)
        picked.update(ids[: round(room * len(ids) / total)])

    out = HERE / "slice"
    out.mkdir(exist_ok=True)
    # Held-out sessions pick records but are not published: an agent's search often repeats its question's words.
    published = [s for s in sessions if not s["group"].startswith("heldout")]
    with (out / "sessions.jsonl").open("w") as handle:
        handle.writelines(json.dumps(s, ensure_ascii=False) + "\n" for s in published)
    (out / "answers.json").write_text(json.dumps({
        a: {
            "kind": records[a]["kind"],
            "timestamp": records[a]["timestamp"],
            "marks": [m for m in marks(records[a]) if not MINUTE.fullmatch(m) or minute_count[m] <= 1],
            "runs": sorted(x for x in record_runs[a] if run_count[x] <= 1),
        }
        for a in sorted({a for s in published for a in s["answers"]})
    }, ensure_ascii=False, indent=1) + "\n")
    ids = out / "slice-ids.json"
    ids.write_text(json.dumps(sorted(picked)) + "\n")
    shutil.rmtree(out / "native", ignore_errors=True)
    # wcatbench's re-export writes the picked records in each tool's own export format, with imports.json.
    code = (
        "import json, sys; from pathlib import Path; from wcatbench.pipeline import memory_r3 as r3; "
        "r3.small_native(Path(sys.argv[1]), Path(sys.argv[2]), set(json.loads(Path(sys.argv[3]).read_text())))"
    )
    env = os.environ | {"WCATBENCH_R3_DATA": str(args.native.parent.parent), "WCATBENCH_R3_STORES": str(args.stores)}
    subprocess.run([str(args.wcatbench / ".venv/bin/python"), "-c", code, str(args.native),
                    str(out / "native"), str(ids)], env=env, check=True)
    ids.unlink()
    kinds = collections.Counter(records[i]["kind"] for i in picked)
    print(f"{len(sessions)} sessions, {len(answers)} answer records, {len(picked)} records: {dict(kinds)}")


if __name__ == "__main__":
    main()
