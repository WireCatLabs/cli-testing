"""The replaced-facts pilot's queries and the records that hold each current fact, as store refs, for gate.py.

  python3 sf_keys.py <wirecat.db> <dataset dir> <out dir>

The dataset dir is the pilot's (`key.json` with `chains` and `queries`, `records.jsonl`). A key is a chain record whose
role is `new`: the record that replaced the old fact. A message is found in the store by its send time and text, a mail
by its send time. Writes `questions.json` and `keys.json` as r3_keys.py does, and prints how many were found.
"""

import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path


def ms(stamp: str) -> int:
  return int(datetime.fromisoformat(stamp).timestamp() * 1000)


def main() -> None:
  db, dataset, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
  con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
  key = json.loads((dataset / "key.json").read_text())
  records = {r["id"]: r for r in map(json.loads, (dataset / "records.jsonl").read_text().splitlines())}
  chains = {c["id"]: c for c in key["chains"]}
  questions, keys, found, total = [], {}, 0, 0
  for q in key["queries"]:
    questions.append({"qid": q["qid"], "query": q["text"]})
    refs = []
    for role in chains[q["chain"]]["records"].values():
      record = records.get(role["id"])
      if role["role"] != "new" or not record or record["kind"] not in ("message", "mail"):
        continue
      total += 1
      if record["kind"] == "message":
        rows = con.execute(
          "SELECT c.external_id, m.external_id FROM messages m JOIN chats c ON c.id = m.chat_id "
          "WHERE m.sent_at = ? AND m.text = ?", (ms(record["timestamp"]), record["text"])).fetchall()
      else:
        rows = con.execute(
          "SELECT t.external_id, e.external_id FROM emails e JOIN email_threads t ON t.id = e.email_thread_id "
          "WHERE coalesce(e.sent_at, e.received_at) = ?", (ms(record["timestamp"]),)).fetchall()
      if len(rows) == 1:
        found += 1
        refs.append({"chat": rows[0][0], "msg": rows[0][1]})
    keys[q["qid"]] = refs
  out.mkdir(parents=True, exist_ok=True)
  (out / "questions.json").write_text(json.dumps(questions, indent=1))
  (out / "keys.json").write_text(json.dumps(keys, indent=1))
  print(f"questions {len(questions)}, message and mail keys {total}, found in the store {found}")


if __name__ == "__main__":
  main()
