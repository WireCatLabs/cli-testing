"""Free checks after the pilot builds (no model, no network): does each store hold the same messages as the export,
and the pilot keys' text? Read-only on every store. Prints counts only; writes stores/<slice>/parity.json.

  .venv/bin/python -I parity.py <slice> <qid,qid>
"""
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
sys.path.insert(0, str(ROOT / "wcatbench" / "src"))
from wcatbench.pipeline import memory_r3_local as local_  # noqa: E402


def squash(text: str) -> str:
  return re.sub(r"\s+", " ", text or "").strip().lower()


def bare(external: str) -> int:
  s = str(external)
  return int(s[4:]) if s.startswith("-100") else abs(int(s))


slice_, qids = sys.argv[1], sys.argv[2].split(",")
data = ROOT / "data" / slice_
stores = ROOT / "stores" / slice_
records = [json.loads(line) for line in (data / "records.jsonl").open()]
with_text = [r for r in records if r["md"]]
keys = json.loads((ROOT / "keys.json").read_text())
report: dict = {"export": {"messages": len(records), "with_text": len(with_text)}}

db = sqlite3.connect(f"file:{stores / 'wcat-gpu/store/home/.local/share/WireCat/wirecat.db'}?mode=ro&immutable=1", uri=True)
held = {(bare(c), int(m)): t for c, m, t in db.execute(
  "select c.external_id, m.external_id, m.text from messages m join chats c on c.id = m.chat_id where m.deleted_at is null")}
want = {(r["chat"], r["id"]): r["text"] for r in records}
# Who wrote it matters as much as the text: an answer to "who said X" is only as right as the sender the store shows.
exported = json.loads((data / "telegram/DataExport/result.json").read_text())
owner = f"user{exported['personal_information']['user_id']}"
from_id = {(c["id"], m["id"]): m.get("from_id") for c in exported["chats"]["list"] for m in c["messages"]}
senders = {(bare(c), int(m)): (name or "", bool(out)) for c, m, name, out in db.execute(
  "select c.external_id, m.external_id, m.sender_name, m.outgoing from messages m join chats c on c.id = m.chat_id "
  "where m.deleted_at is null")}
by_key = {(r["chat"], r["id"]): r for r in records}
report["wcat"] = {
  "messages": len(held), "missing": sum(1 for k in want if k not in held), "extra": sum(1 for k in held if k not in want),
  "text_differs": sum(1 for k, t in want.items() if k in held and squash(held[k]) != squash(t)),
  "sender_differs": sum(1 for k, r in by_key.items() if k in senders and senders[k][0] != (r["sender"] or "")),
  "outgoing_differs": sum(1 for k in by_key if k in senders and senders[k][1] != (from_id[k] == owner)),
  "chats": db.execute("select count(distinct chat_id) from messages").fetchone()[0],
  "conversations": db.execute("select count(*) from conversations").fetchone()[0],
  "chunks": db.execute("select count(*) from chunks").fetchone()[0],
  "embeddings": db.execute("select count(*) from embeddings").fetchone()[0],
}
texts = {"wcat": " ".join(squash(t) for t in held.values())}
manifest = json.loads((data / "md.manifest.json").read_text())
for name, tool in local_.LOCAL_TOOLS.items():
  root = stores / tool.row
  if not (root / "build.json").exists():
    report[name] = "not built"
    continue
  got = tool.export(root, root / local_.VIEW)
  report[name] = {"md_files": len(manifest), "md_files_with_text": sum(1 for f in manifest if got.get(f, "").strip()),
                  "characters": sum(len(t) for t in got.values())}
  texts[name] = squash(" ".join(got.values()))
grep = (stores / "ceiling" / "archive" / "DataExport" / "result.json")
exported = json.loads(grep.read_text())["chats"]["list"]
texts["ceiling"] = squash(" ".join(
  m["text"] if isinstance(m["text"], str) else "".join(p if isinstance(p, str) else p["text"] for p in m["text"])
  for chat in exported for m in chat["messages"]))
coverage = {}
for qid in qids:
  msgs = [m for m in keys[qid]["messages"] if (m["text"] or "").strip()]
  coverage[qid] = {store: sum(1 for m in msgs if squash(m["text"])[:60] in text) for store, text in texts.items()}
  coverage[qid]["key_messages"] = len(msgs)
report["key_coverage"] = coverage
(stores / "parity.json").write_text(json.dumps(report, indent=1))
print(json.dumps(report, indent=1))
