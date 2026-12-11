"""memory-r3 held-out questions and their evidence as store refs, for gate.py.

  python3 r3_keys.py <wirecat.db> <out dir> <dataset view dir> [<dataset view dir> ...]

A view dir is wcatbench's `1x-heldout-N-keys-latest` (questions.json, key.json, corpus.jsonl). A message source is
found in the store by its send time and text, a mail by its send time and subject. Writes `questions.json`
(`[{"qid", "query"}]`) and `keys.json` (`{"<qid>": [{"chat", "msg"}]}`, chat and message external ids; a mail's chat is
its thread) to the out dir, and prints how many sources were found.
"""

import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path


def ms(stamp: str) -> int:
  return int(datetime.fromisoformat(stamp).timestamp() * 1000)


def main() -> None:
  db, out, views = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
  con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
  questions, keys, found, total = [], {}, 0, 0
  for view in map(Path, views):
    corpus = {r["id"]: r for r in map(json.loads, (view / "corpus.jsonl").read_text().splitlines())}
    texts = {q["id"]: q["text"] for q in json.loads((view / "questions.json").read_text())}
    for item in json.loads((view / "key.json").read_text()):
      qid = item["question_id"]
      if qid not in texts or not item.get("answers"):
        continue
      questions.append({"qid": qid, "query": texts[qid]})
      refs = []
      for source in item.get("sources") or []:
        record = corpus.get(source)
        if not record or record["kind"] not in ("message", "mail"):
          continue
        total += 1
        if record["kind"] == "message":
          rows = con.execute(
            "SELECT c.external_id, m.external_id FROM messages m JOIN chats c ON c.id = m.chat_id "
            "WHERE m.sent_at = ? AND m.text = ?", (ms(record["timestamp"]), record["text"])).fetchall()
        else:
          subject = record["text"].split("\n", 1)[0].removeprefix("Subject: ").strip()
          rows = con.execute(
            "SELECT t.external_id, e.external_id FROM emails e JOIN email_threads t ON t.id = e.email_thread_id "
            "WHERE coalesce(e.sent_at, e.received_at) = ? AND (e.subject = ? OR e.body_text LIKE ?)",
            (ms(record["timestamp"]), subject, f"%{record['text'][-60:]}%")).fetchall()
        if len(rows) == 1:
          found += 1
          refs.append({"chat": rows[0][0], "msg": rows[0][1]})
      keys[qid] = refs
  out.mkdir(parents=True, exist_ok=True)
  (out / "questions.json").write_text(json.dumps(questions, indent=1))
  (out / "keys.json").write_text(json.dumps(keys, indent=1))
  print(f"questions {len(questions)}, message and mail sources {total}, found in the store {found}")


if __name__ == "__main__":
  main()
