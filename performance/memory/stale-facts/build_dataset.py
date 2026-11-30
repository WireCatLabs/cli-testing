"""Build the stale-facts dataset from the written chains, the queries and wcatbench's synthetic background corpus.

Inputs: chains.json (agent 1: records, values, look-alikes), queries.json (agents 2 and 3), the work background
(wcatbench's corpus) and the personal background (agent 4: chats, mail and notes in the chains' own chats and from
their own senders, so chain records do not stand out by place or sender).
Outputs, in OUT:
  records.jsonl            every record except memories, in wcatbench's Record form, ids opaque and seeded
  memories-<state>.jsonl   the memory records of one store state: linked, not-linked, invalidated
  key.json                 chain, role and value of every chain record; queries and agent questions (never mounted)
  ceiling/search/          one record per file, opaque names, for the search-level ceiling
  ceiling/export/          the raw export as a user keeps it: Telegram Desktop JSON per chat, an mbox, Markdown notes
  manifest.json            counts, digests and token counts

Usage: uv run --with tiktoken python build_dataset.py <chains.json> <queries.json> <out> [--noise 250]
         [--personal personal-background.json]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from collections import Counter
from datetime import UTC, datetime
from email.header import Header
from email.utils import format_datetime
from pathlib import Path

BACKGROUND = Path.home() / ".local/share/wcatbench/datasets/synthetic-10000-e99e1e52/corpus.jsonl"
SEED = 20261130
STATES = ("linked", "not-linked", "invalidated")
TEAM_CHAT = "Team"
KIND = {"telegram": "message", "mail": "mail", "notes": "notes", "meetings": "meetings"}
PREFIX = re.compile(r"^([A-Z][a-z]+ [A-Z][a-z]+): (.*)$", re.S)


def harness_version() -> dict:
    """The commit the harness runs on, and whether its folder has changes not yet committed."""
    import subprocess  # nosec B404

    here = Path(__file__).resolve().parent

    def git(*args: str) -> str:
        return subprocess.run(["/usr/bin/git", "-C", str(here), *args],  # noqa: S603  # nosec B603
                              capture_output=True, text=True, check=False).stdout.strip()

    return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain", "--", "."))}


def opaque(rng: random.Random) -> str:
    return f"{rng.getrandbits(48):012x}"


def background(rng: random.Random, owner: str, count: int) -> list[dict]:
    """A seeded sample of the 10,000-record corpus, turned into records with an author, a chat or a thread."""
    rows = [json.loads(line) for line in BACKGROUND.open()]
    picked = sorted(rng.sample(rows, count) if count < len(rows) else rows, key=lambda r: r["timestamp"])
    people = sorted({m.group(1) for r in rows if (m := PREFIX.match(r["text"].split(". ", 1)[-1]))})
    out = []
    for row in picked:
        kind = KIND[row["kind"]]
        text, author, meta = row["text"], None, {}
        thread = None
        if kind == "message":
            match = PREFIX.match(text)
            author, text = (match.group(1), match.group(2)) if match else (rng.choice(people), text)
            thread, meta = TEAM_CHAT, {"chat_kind": "group"}
        elif kind == "mail":
            subject, _, rest = text.partition(". ")
            match = PREFIX.match(rest)
            author, body = (match.group(1), match.group(2)) if match else ("IT Desk", rest or subject)
            thread = row["id"].split("/")[2]
            meta = {"subject": subject, "from_address": f"{author.lower().replace(' ', '.')}@corp.example.test"}
            text = body
        elif kind == "notes":
            author = owner
        out.append({"source": "background", "kind": kind, "timestamp": row["timestamp"].replace("Z", "+00:00"),
                    "text": text, "author": author, "thread": thread, "metadata": meta})
    return out


def hours_by_kind() -> dict[str, list[int]]:
    """Hour of day of every record of the 10,000-record corpus, per kind: the one sampler for every record that has
    only a date, so chain and personal records follow the background's daily rhythm."""
    hours: dict[str, list[int]] = {}
    for row in map(json.loads, BACKGROUND.open()):
        hours.setdefault(KIND[row["kind"]], []).append(int(row["timestamp"][11:13]))
    return hours


def stamp(date: str, rng: random.Random, hours: dict[str, list[int]], kind: str) -> str:
    pool = hours.get(kind) or hours["notes"]
    return f"{date}T{rng.choice(pool):02d}:{rng.randrange(60):02d}:00+00:00"


def personal(path: Path, rng: random.Random, hours: dict[str, list[int]]) -> list[dict]:
    out = []
    for row in json.loads(path.read_text())["records"]:
        meta = {k: str(row[k]) for k in ("chat_kind", "subject", "from_address") if row.get(k)}
        out.append({"source": "background", "origin": "personal", "kind": row["kind"],
                    "timestamp": stamp(row["date"], rng, hours, row["kind"]), "text": row["text"],
                    "author": row.get("author"), "thread": row.get("thread"), "metadata": meta})
    return out


def chain_rows(chains: dict, rng: random.Random, hours: dict[str, list[int]]) -> list[dict]:
    rows = []
    for chain in chains["chains"]:
        for record in chain["records"]:
            rows.append({**record, "chain": chain["id"], "source": "chain"})
        for record in chain.get("lookalikes", []):
            rows.append({**record, "chain": chain["id"], "source": "lookalike", "role": "lookalike", "states": "other"})
    out = []
    for row in rows:
        meta = {k: str(row[k]) for k in ("chat_kind", "subject", "from_address", "memory_kind") if row.get(k)}
        if row.get("members"):
            meta["members"] = "|".join(row["members"])
        out.append({**row, "timestamp": stamp(row["date"], rng, hours, row["kind"]), "metadata": meta})
    return out


def as_record(row: dict, rid_to_id: dict[str, str]) -> dict:
    meta = dict(row["metadata"])
    if row["kind"] == "memory":
        meta["evidence"] = "|".join(rid_to_id[r] for r in row.get("evidence", []))
    return {"id": row["id"], "kind": row["kind"], "timestamp": row["timestamp"], "text": row["text"],
            "author": row.get("author"), "thread": row.get("thread"), "metadata": meta}


def memory_states(memories: list[dict], rid_to_id: dict[str, str]) -> dict[str, list[dict]]:
    """Linked: the new memory supersedes the old one. Not linked: both confirmed. Invalidated: the old one is
    marked invalid after the new one lands. A chain with no new memory (M2) is the same in all three."""
    out: dict[str, list[dict]] = {}
    for state in STATES:
        rows = []
        for row in memories:
            record = as_record(row, rid_to_id)
            if row["role"] == "memory_new":
                old = next(m for m in memories if m["chain"] == row["chain"] and m["role"] == "memory_old")
                if state == "linked":
                    record["metadata"]["supersedes"] = old["id"]
                elif state == "invalidated":
                    record["metadata"]["invalidates"] = old["id"]
            rows.append(record)
        out[state] = sorted(rows, key=lambda r: r["timestamp"])
    return out


def chat_id(title: str) -> int:
    return 5000 + int(hashlib.sha256(title.encode()).hexdigest()[:6], 16)


def export(records: list[dict], owner: dict, out: Path, rng: random.Random) -> None:
    """The archive a user keeps: Telegram Desktop's JSON per chat (one field per line), Gmail Takeout's mbox, and
    the notes and meeting notes as Markdown files. Ids are opaque."""
    chats: dict[str, list[dict]] = {}
    for r in records:
        if r["kind"] == "message":
            chats.setdefault(r["thread"], []).append(r)
    for title, rows in chats.items():
        kind = rows[0]["metadata"].get("chat_kind", "group")
        messages = [
            {"id": rng.randrange(10**5, 10**9), "type": "message", "date": r["timestamp"][:19],
             "from": r["author"], "from_id": f"user{int(hashlib.sha256(r['author'].encode()).hexdigest()[:8], 16)}",
             "text": r["text"]}
            for r in sorted(rows, key=lambda r: r["timestamp"])
        ]
        body = {"name": title, "type": "private_group" if kind == "group" else "personal_chat",
                "id": chat_id(title), "messages": messages}
        path = out / "chats" / re.sub(r"[^\w\- ]+", "", title) / "result.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(body, ensure_ascii=False, indent=1))
    blocks, firsts = [], {}
    for r in sorted((r for r in records if r["kind"] == "mail"), key=lambda r: r["timestamp"]):
        when = datetime.fromisoformat(r["timestamp"])
        thread = r["thread"] or r["id"]
        message_id = f"<{rng.getrandbits(64):016x}@mail.example.test>"
        sender = r["author"] or owner["name"]
        address = r["metadata"].get("from_address") or owner["address"]
        headers = [
            f"From {rng.getrandbits(60)}@xxx {when.strftime('%a %b %d %H:%M:%S %z %Y')}",
            f"Message-ID: {message_id}",
            f"From: {Header(sender, 'utf-8').encode()} <{address}>",
            f"To: {Header(owner['name'], 'utf-8').encode()} <{owner['address']}>",
            f"Subject: {Header(r['metadata'].get('subject', '(no subject)'), 'utf-8').encode()}",
            f"Date: {format_datetime(when)}",
            "Content-Type: text/plain; charset=UTF-8",
        ]
        if thread in firsts:
            headers += [f"In-Reply-To: {firsts[thread]}", f"References: {firsts[thread]}"]
        firsts.setdefault(thread, message_id)
        body = re.sub(r"^(>*From )", r">\1", r["text"], flags=re.M)
        blocks.append("\n".join(headers) + "\n\n" + body + "\n")
    (out / "mail").mkdir(parents=True, exist_ok=True)
    (out / "mail" / "mail.mbox").write_text("\n".join(blocks))
    taken: set[str] = set()
    for r in records:
        if r["kind"] in ("notes", "meetings"):
            folder = out / r["kind"]
            folder.mkdir(parents=True, exist_ok=True)
            title = note_title(r["text"], taken)
            taken.add(title)
            front = ["---", f"date: {r['timestamp'][:10]}", *([f"author: {r['author']}"] if r.get("author") else [])]
            (folder / f"{title}.md").write_text("\n".join([*front, "---", r["text"], ""]))


def note_title(text: str, taken: set[str]) -> str:
    base = "-".join(re.findall(r"\w+", text.lower())[:6])[:60] or "note"
    title, n = base, 2
    while title in taken:
        title, n = f"{base}-{n}", n + 1
    return title


def search_files(records: list[dict], out: Path) -> None:
    """One record per file: the line a user would see in the export, with its date, place and author."""
    out.mkdir(parents=True, exist_ok=True)
    for r in records:
        place = r.get("thread") or r["metadata"].get("subject") or r["kind"]
        head = f"{r['timestamp'][:16].replace('T', ' ')} · {r['kind']} · {place} · {r.get('author') or ''}"
        (out / f"{r['id']}.txt").write_text(f"{head}\n{r['text']}\n")


def tokens(texts: list[str]) -> int:
    import tiktoken

    encoding = tiktoken.get_encoding("o200k_base")
    return sum(len(encoding.encode(t)) for t in texts)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("chains", type=Path)
    parser.add_argument("queries", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--noise", type=int, default=250)
    parser.add_argument("--personal", type=Path)
    args = parser.parse_args()
    rng = random.Random(SEED)
    chains = json.loads(args.chains.read_text())
    queries = json.loads(args.queries.read_text())
    owner = chains["owner"]
    hours = hours_by_kind()
    noise = background(rng, owner["name"], args.noise)
    if args.personal:
        noise += personal(args.personal, rng, hours)
    rows = chain_rows(chains, rng, hours)
    for row in [*noise, *rows]:
        row["id"] = opaque(rng)
    rid_to_id = {row["rid"]: row["id"] for row in rows}
    plain = sorted((r for r in [*noise, *rows] if r["kind"] != "memory"), key=lambda r: r["timestamp"])
    records = [as_record(r, rid_to_id) for r in plain]
    memories = [r for r in rows if r["kind"] == "memory"]
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "records.jsonl").open("w") as lines:
        for record in records:
            lines.write(json.dumps(record, ensure_ascii=False) + "\n")
    for state, state_rows in memory_states(memories, rid_to_id).items():
        (args.out / f"memories-{state}.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in state_rows)
        )
    key = {
        "owner": owner,
        "today": "2026-10-20",
        "chains": [
            {**{k: v for k, v in chain.items() if k not in ("records", "lookalikes")},
             "records": {r["rid"]: {"id": rid_to_id[r["rid"]], "role": r["role"], "states": r["states"],
                                    "kind": r["kind"]} for r in chain["records"]},
             "lookalikes": {r["rid"]: rid_to_id[r["rid"]] for r in chain.get("lookalikes", [])}}
            for chain in chains["chains"]
        ],
        "queries": queries["queries"],
    }
    (args.out / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1))
    search_files(records, args.out / "ceiling" / "search")
    export(records, owner, args.out / "ceiling" / "export", random.Random(SEED + 1))
    texts = [r["text"] for r in records] + [m["text"] for m in memories]
    export_text = [p.read_text() for p in (args.out / "ceiling" / "export").rglob("*") if p.is_file()]
    manifest = {
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "harness": harness_version(),
        "seed": SEED,
        "background": {"path": str(BACKGROUND), "work": sum(r.get("origin") != "personal" for r in noise),
                       "personal": sum(r.get("origin") == "personal" for r in noise),
                       "personal_path": str(args.personal) if args.personal else None},
        "records": len(records),
        "memories": len(memories),
        "kinds": Counter(r["kind"] for r in records),
        "sources": Counter(r["source"] for r in [*noise, *rows]),
        "tokens_o200k": {"record_text": tokens(texts), "raw_export": tokens(export_text)},
        "records_sha256": hashlib.sha256((args.out / "records.jsonl").read_bytes()).hexdigest(),
        "key_sha256": hashlib.sha256((args.out / "key.json").read_bytes()).hexdigest(),
    }
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
