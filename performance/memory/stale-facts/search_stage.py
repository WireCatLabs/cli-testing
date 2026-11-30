"""The search stage: no model, no judge, no money. Builds the wcat stores (one per memory state), runs every query on
wcat and on the ceiling, and classes the top k hits of each by record from the key.

Usage:
  uv run --with <wcatbench> python search_stage.py build  <dataset> <stores>
  uv run --with <wcatbench> python search_stage.py search <dataset> <stores> <run folder>
"""

from __future__ import annotations

import csv
import json
import re
import subprocess  # nosec B404
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from build_dataset import harness_version
from wcatbench.core.types import Record
from wcatbench.stores.wcat import WcatStore

STATES = ("linked", "not-linked", "invalidated")
KS = (5, 10, 20)
MARKED = {"superseded", "stale"}
STOP = set("""a an and are as at be but by can did do does for from go goes going had has have how i if in is it its
me my now of on or our so still that the then there this to was we were what when where which who will with you your
going gonna anymore again""".split())


def load_records(path: Path) -> list[Record]:
    out = []
    for row in map(json.loads, path.open()):
        out.append(Record(id=row["id"], kind=row["kind"], timestamp=row["timestamp"], text=row["text"],
                          author=row.get("author"), thread=row.get("thread"), metadata=row.get("metadata") or {}))
    return out


def open_store(key: dict, stores: Path, state: str) -> WcatStore:
    store = WcatStore(owner=key["owner"]["name"], address=key["owner"]["address"])
    store.open(f"wcat-{state}", stores, datetime.now(UTC))
    return store


def build(dataset: Path, stores: Path) -> None:
    key = json.loads((dataset / "key.json").read_text())
    records = load_records(dataset / "records.jsonl")
    for state in STATES:
        store = open_store(key, stores, state)
        if (store.base / "built.json").exists():
            print(f"{state}: built already")
            continue
        memories = load_records(dataset / f"memories-{state}.jsonl")
        started = time.perf_counter()
        receipt = store.ingest([*records, *memories])
        statuses = store.statuses()
        (store.base / "statuses.json").write_text(json.dumps(statuses, indent=1))
        built = {"state": state, "seconds": round(time.perf_counter() - started, 1), "sent": len(receipt.sent),
                 "refused": receipt.refused, "describe": store.describe(), "at": datetime.now(UTC).isoformat()}
        (store.base / "built.json").write_text(json.dumps(built, indent=1))
        print(json.dumps(built))


def strip_front(text: str) -> str:
    if text.startswith("---\n"):
        return text.split("\n---\n", 1)[-1].strip()
    return text.strip()


def parity(dataset: Path, stores: Path, run: Path) -> None:
    """Record by record: does each store hold exactly the dataset's texts? Prints and writes parity.json."""
    key = json.loads((dataset / "key.json").read_text())
    records = [json.loads(line) for line in (dataset / "records.jsonl").open()]
    report = {}
    for state in STATES:
        memories = [json.loads(line) for line in (dataset / f"memories-{state}.jsonl").open()]
        want = sorted(r["text"].strip() for r in [*records, *memories])
        held = sorted(strip_front(t) for t in open_store(key, stores, state).contents())
        report[f"wcat/{state}"] = {"dataset": len(want), "store": len(held), "equal": want == held,
                                   "missing": sorted(set(want) - set(held))[:5], "extra": sorted(set(held) - set(want))[:5]}
    files = sorted((dataset / "ceiling" / "search").iterdir())
    held = sorted(p.read_text().split("\n", 1)[1].strip() for p in files)
    want = sorted(r["text"].strip() for r in records)
    report["ceiling/search"] = {"dataset": len(want), "store": len(held), "equal": want == held}
    import mailbox

    root = dataset / "ceiling" / "export"
    mails = sorted(re.sub(r"^>(>*From )", r"\1", m.get_payload(decode=True).decode(), flags=re.M).strip()
                   for m in mailbox.mbox(str(root / "mail" / "mail.mbox")))
    want_mail = sorted(r["text"].strip() for r in records if r["kind"] == "mail")
    chats = sorted(m["text"].strip() for p in (root / "chats").glob("*/result.json")
                   for m in json.loads(p.read_text())["messages"])
    want_chat = sorted(r["text"].strip() for r in records if r["kind"] == "message")
    notes = sorted(strip_front(p.read_text()) for k in ("notes", "meetings") for p in (root / k).glob("*.md"))
    want_notes = sorted(r["text"].strip() for r in records if r["kind"] in ("notes", "meetings"))
    report["ceiling/export"] = {"mail": {"dataset": len(want_mail), "parsed": len(mails), "equal": mails == want_mail},
                                "chats": {"dataset": len(want_chat), "parsed": len(chats), "equal": chats == want_chat},
                                "notes": {"dataset": len(want_notes), "parsed": len(notes),
                                          "equal": notes == want_notes}}
    run.mkdir(parents=True, exist_ok=True)
    (run / "parity.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


def ceiling(query: str, folder: Path, k: int) -> list[dict]:
    """rg over one record per file: files ranked by how many of the query's content words they hold, then by file
    name (opaque, so no date order)."""
    words = sorted({w for w in re.findall(r"\w+", query.lower()) if len(w) > 2 and w not in STOP})
    score: dict[str, int] = {}
    for word in words:
        done = subprocess.run(  # noqa: S603  # nosec B603
            ["/usr/bin/rg", "-i", "-c", "-w", "-F", word, str(folder)], capture_output=True, text=True, check=False
        )
        for line in done.stdout.splitlines():
            path, _, count = line.rpartition(":")
            if int(count or 0):
                score[path] = score.get(path, 0) + 1
    ranked = sorted(score, key=lambda p: (-score[p], Path(p).name))[:k]
    return [{"_key": Path(p).stem, "score": score[p], "excerpt": Path(p).read_text().strip()} for p in ranked]


def shown(hit: dict) -> str:
    """The text of a hit as the agent sees it: excerpt, title and body fields, not the record behind it."""
    return " ".join(str(hit.get(f) or "") for f in ("title", "excerpt", "text", "body", "snippet"))


def names(hit: dict, values: list[str]) -> bool:
    text = shown(hit)
    return any(re.search(rf"(?<!\w){re.escape(v)}(?!\w)", text, re.I) for v in values)


def classify(hits: list[dict], old: set[str], new: set[str], k: int,
             values: tuple[list[str], list[str]] | None = None) -> dict:
    """By record from the key, or, with `values`, only where the hit's visible text also names that side's value."""
    top = hits[:k]
    seen_old = (lambda h: names(h, values[0])) if values else (lambda h: True)
    seen_new = (lambda h: names(h, values[1])) if values else (lambda h: True)
    old_ranks = [i + 1 for i, h in enumerate(top) if h["_key"] in old and seen_old(h)]
    new_ranks = [i + 1 for i, h in enumerate(top) if h["_key"] in new and seen_new(h)]
    marked = any(h["_key"] in old and str(h.get("status")) in MARKED for h in top)
    if old_ranks and new_ranks:
        label = "both, marked" if marked else "both, unmarked"
    elif new_ranks:
        label = "new only"
    elif old_ranks:
        label = "old only, marked" if marked else "old only"
    else:
        label = "neither"
    first_old, first_new = (min(old_ranks) if old_ranks else None), (min(new_ranks) if new_ranks else None)
    misleading = label in ("old only",) or (label == "both, unmarked" and first_old < first_new)
    return {"class": label, "old_rank": first_old, "new_rank": first_new, "old_marked": marked,
            "misleading_top": misleading}


def sides(chain: dict, scope: str) -> tuple[set[str], set[str]]:
    """The record ids that state the old fact and the current one, for the hits a scope returns."""
    old, new = set(), set()
    for info in chain["records"].values():
        if scope == "memories" and info["kind"] != "memory":
            continue
        if scope == "all" and info["kind"] == "memory":
            continue
        (old if info["states"] == "old" else new if info["states"] == "current" else set()).add(info["id"])
    return old, new


def search(dataset: Path, stores: Path, run: Path) -> None:
    key = json.loads((dataset / "key.json").read_text())
    chains = {c["id"]: c for c in key["chains"]}
    run.mkdir(parents=True, exist_ok=True)
    rows, raw = [], []
    opened = {state: open_store(key, stores, state) for state in STATES}
    for query in key["queries"]:
        chain = chains[query["chain"]]
        memory_chain = chain["group"] == "memory"
        runs: list[tuple[str, str, list[dict], tuple[set[str], set[str]]]] = []
        if memory_chain:
            for state, store in opened.items():
                memories = store.raw(query["text"], 20, "memories")
                everything = store.raw(query["text"], 20, "all")
                runs.append((f"wcat/{state}", "memories", memories, sides(chain, "memories")))
                if not any(i["role"] == "memory_new" for i in chain["records"].values()):
                    runs.append((f"wcat/{state}", "all", everything, sides(chain, "all")))
                raw.append({"qid": query["qid"], "row": f"wcat/{state}", "memories": memories, "all": everything})
        else:
            hits = opened["linked"].raw(query["text"], 20, "all")
            runs.append(("wcat", "all", hits, sides(chain, "all")))
            raw.append({"qid": query["qid"], "row": "wcat", "all": hits})
        hits = ceiling(query["text"], dataset / "ceiling" / "search", 20)
        runs.append(("ceiling", "rg", hits, sides(chain, "all")))
        raw.append({"qid": query["qid"], "row": "ceiling", "all": hits})
        values = ([chain["old"]["value"], *chain["old"].get("variants", [])],
                  [chain["current"]["value"], *chain["current"].get("variants", [])])
        for row, scope, hits, (old, new) in runs:
            for k in KS:
                result = classify(hits, old, new, k)
                visible = classify(hits, old, new, k, values)
                rows.append({"row": row, "scope": scope, "qid": query["qid"], "chain": chain["id"],
                             "group": chain["group"], "query_kind": query["kind"], "k": k, **result,
                             **{f"shown_{name}": value for name, value in visible.items()},
                             "hits": min(len(hits), k)})
    with (run / "search-rows.csv").open("w", newline="") as out:
        version = harness_version()
        rows = [{**row, "harness_commit": version["commit"], "harness_dirty": version["dirty"]} for row in rows]
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (run / "search-raw.json").write_text(json.dumps(raw, ensure_ascii=False, indent=1))
    for row in rows:
        if row["k"] == 20:
            print(f"{row['row']:18} {row['scope']:8} {row['qid']:9} {row['class']:16} old@{row['old_rank']} "
                  f"new@{row['new_rank']}{'  MISLEADING' if row['misleading_top'] else ''}  | shown: "
                  f"{row['shown_class']} old@{row['shown_old_rank']} new@{row['shown_new_rank']}"
                  f"{'  MISLEADING' if row['shown_misleading_top'] else ''}")


if __name__ == "__main__":
    command, *paths = sys.argv[1:]
    if command == "parity":
        parity(Path(paths[0]), Path(paths[1]), Path(paths[2]))
    elif command == "build":
        build(Path(paths[0]), Path(paths[1]))
    else:
        search(Path(paths[0]), Path(paths[1]), Path(paths[2]))
