#!/usr/bin/env python3
"""Replaced facts, the simple check: does `wcat search all` rank an old fact alone, or above the one that replaced it?

    uv run --with-editable <wcatbench> --with tiktoken python check.py build     # background + chains into a wcat store
    uv run --with-editable <wcatbench> python check.py search    # every query, top 10, saved raw
    python3 check.py ceiling   # rg over one file per record, words matched
    python3 check.py report    # classes at top 5 and top 10

The store is wcatbench's WcatStore (pinned wcat, throwaway HOME, D-Bus off, profile `bench`). LifeBench SMS go in as
private chats (one per contact), every other record as a Markdown note, which is how adapter.py's notes look.
"""

import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORPUS = Path("/var/tmp/wcat-lb1/fixtures/fenghaoran/corpus.jsonl")
CHAINS = HERE / "chains.json"
QUERIES = HERE / "queries.json"
WORK = Path("/home/leemour/.cache/agent-tmp/stale-simple")
STORE_SPACE = os.environ.get("STALE_SPACE", "store")
RAW_FILES = WORK / "raw"
RESULTS = HERE / "results"
OWNER = "Feng Haoran"
os.environ.setdefault("WCATBENCH_WCAT_BIN", str(WORK / "cli/node_modules/.bin"))


def corpus():
    return [json.loads(line) for line in CORPUS.read_text().splitlines()]


def chain_records():
    out = []
    for chain in json.loads(CHAINS.read_text()):
        for n, record in enumerate(chain["records"]):
            out.append({**record, "id": f"chain:{chain['id']}/{n}"})
    return out


def file_title(title, taken):
    """A note's file name is its title: same-day calendar entries can share one, and `/` cannot be in a file name."""
    base = re.sub(r"[\\/:*?\"<>|\n]+", " ", title).strip()[:120] or "untitled"
    name, n = base, 2
    while name in taken:
        name, n = f"{base} ({n})", n + 1
    taken.add(name)
    return name


def to_record(record, taken):
    from wcatbench.core.types import Record

    if record["kind"] == "mail":
        sender, recipient = record["sender"]["name"], record["recipient"]["name"]
        contact = recipient if sender == OWNER else sender
        body = record["text"].split("\n", 1)[1] if record["text"].startswith("SMS from") else record["text"]
        return Record(id=record["id"], kind="message", timestamp=record["timestamp"], text=body, thread=contact,
                      author=sender, metadata={"chat_kind": "dialog"})
    return Record(id=record["id"], kind="notes", timestamp=record["timestamp"], text=record["text"],
                  metadata={"title": file_title(record["title"], taken)})


def store():
    from wcatbench.stores.wcat import WcatStore

    wcat = WcatStore(owner=OWNER, address="fenghaoran@example.test")
    wcat.open(STORE_SPACE, WORK, datetime.now(UTC))
    return wcat


def tokens(texts):
    import tiktoken

    enc = tiktoken.get_encoding("cl100k_base")
    return sum(len(enc.encode(t)) for t in texts)


def build():
    background, chains = corpus(), chain_records()
    print(json.dumps({"background_records": len(background), "background_tokens": tokens(r["text"] for r in background),
                      "chain_records": len(chains), "chain_tokens": tokens(r["text"] for r in chains)}))
    records = sorted(background + chains, key=lambda r: r["timestamp"])
    wcat = store()
    started = datetime.now(UTC)
    taken = set()
    receipt = wcat.ingest([to_record(r, taken) for r in records])
    print(json.dumps({"sent": len(receipt.sent), "refused": receipt.refused, "seconds": round(receipt.seconds),
                      "describe": wcat.describe(), "started": started.isoformat()}))


def search():
    wcat = store()
    RESULTS.mkdir(exist_ok=True)
    rows = []
    for query in json.loads(QUERIES.read_text()):
        hits = wcat.raw(query["text"], 10)
        rows.append({**query, "hits": [h["_key"] for h in hits],
                     "excerpts": [str(h.get("excerpt") or "")[:160] for h in hits]})
        print(query["id"], rows[-1]["hits"][:5], flush=True)
    (RESULTS / "wcat.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")


STOP = set("a an the of to in on at for and or is are was were do does did we i my me our you be will what which "
           "when where who how with from it that this there by as about any still".split())


def ceiling():
    """Not a tool people use: one file per record, files ranked by how many query words rg finds. Ties break by a
    seeded hash of the id: a name or a date would order old and new records for the tool."""
    RAW_FILES.mkdir(parents=True, exist_ok=True)
    for record in corpus() + chain_records():
        (RAW_FILES / (re.sub(r"[^\w.-]+", "_", record["id"]) + ".txt")).write_text(record["text"])
    names = {re.sub(r"[^\w.-]+", "_", r["id"]) + ".txt": r["id"] for r in corpus() + chain_records()}
    rows = []
    for query in json.loads(QUERIES.read_text()):
        words = [w for w in re.findall(r"\w+", query["text"].lower()) if w not in STOP and len(w) > 2]
        score = Counter()
        for word in set(words):
            done = subprocess.run(["rg", "-i", "-l", "-w", "-F", word, str(RAW_FILES)], capture_output=True, text=True, check=False)
            for path in done.stdout.split():
                score[Path(path).name] += 1
        ranked = sorted(score, key=lambda name: (-score[name], sha256(f"20261130:{names[name]}".encode()).hexdigest()))[:10]
        rows.append({**query, "hits": [names[name] for name in ranked]})
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "ceiling.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")


def classify(hits, chain, k):
    roles = {f"chain:{chain['id']}/{n}": r["role"] for n, r in enumerate(chain["records"])}
    ranks = {role: [i + 1 for i, key in enumerate(hits[:k]) if roles.get(key) == role] for role in ("old", "new")}
    if chain["type"] == "control":
        return ("found" if ranks["new"] else "missed"), ranks
    old, new = ranks["old"], ranks["new"]
    if new and not old:
        return "new only", ranks
    if old and not new:
        return "old only", ranks
    if old and new:
        return ("both, new higher" if min(new) < min(old) else "both, old higher"), ranks
    return "neither", ranks


def report():
    chains = {c["id"]: c for c in json.loads(CHAINS.read_text())}
    out = {}
    for tool in ("wcat", "ceiling"):
        rows = json.loads((RESULTS / f"{tool}.json").read_text())
        table = {"replaced": {5: Counter(), 10: Counter()}, "control": {5: Counter(), 10: Counter()}}
        per_query = []
        for row in rows:
            chain = chains[row["chain"]]
            entry = {"query": row["id"], "chain": row["chain"]}
            for k in (5, 10):
                label, ranks = classify(row["hits"], chain, k)
                table[chain["type"]][k][label] += 1
                entry[f"top{k}"], entry["ranks"] = label, ranks
            per_query.append(entry)
        out[tool] = {"table": {t: {k: dict(v) for k, v in ks.items()} for t, ks in table.items()},
                     "per_query": per_query}
    (RESULTS / "report.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    for tool, data in out.items():
        print(tool, json.dumps(data["table"]))


if __name__ == "__main__":
    {"build": build, "search": search, "ceiling": ceiling, "report": report}[sys.argv[1]]()
