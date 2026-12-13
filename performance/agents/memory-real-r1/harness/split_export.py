"""tg imports a Telegram Desktop export of up to 256 MB at once and asks for the large chats one at a time or a shorter
date range (tg-cli 0.144.7, telegram/desktop-export.js). This splits a slice's result.json the way that advice reads:
whole chats packed into parts under the cap, and a chat too large for one part cut into consecutive date ranges. Each
part keeps the export's header (about, personal_information) and Desktop's layout (indent 1, UTF-8), so tg reads it as
the same export. Writes data/<slice>/native-split/ (parts, setup file, imports.json) and checks that the parts hold
every message exactly once.

  /usr/bin/python3 -I split_export.py full
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
CAP = 240 * 1024 * 1024
PROFILE = "personal"

name = sys.argv[1]
data = ROOT / "data" / name
out = data / "native-split"
if out.exists():
  raise SystemExit(f"{out} exists")
export = json.loads((data / "telegram/DataExport/result.json").read_text())
header = {k: export[k] for k in ("about", "personal_information") if k in export}
dump = lambda value: json.dumps(value, ensure_ascii=False, indent=1)
size = lambda value: len(dump(value).encode())

pieces = []
for chat in export["chats"]["list"]:
  if size(chat) + 4096 <= CAP:
    pieces.append(chat)
    continue
  messages, start = chat["messages"], 0
  while start < len(messages):
    end = len(messages)
    while size({**chat, "messages": messages[start:end]}) + 4096 > CAP:
      end = start + (end - start) * 3 // 4
    pieces.append({**chat, "messages": messages[start:end]})
    start = end

parts: list[list[dict]] = []
sizes: list[int] = []
for piece in sorted(pieces, key=size, reverse=True):
  weight = size(piece)
  for i, used in enumerate(sizes):
    if used + weight + 4096 <= CAP:
      parts[i].append(piece)
      sizes[i] += weight
      break
  else:
    parts.append([piece])
    sizes.append(weight)

out.mkdir(mode=0o700)
(out / "telegram").mkdir()
(out / "setup").mkdir()
os.link(data / "setup/telegram-account.json", out / "setup/telegram-account.json")
records = [json.loads(line) for line in (data / "records.jsonl").open()]
wanted = {(r["chat"], r["id"]) for r in records}
seen: set = set()
imports = [
  {"kind": "setup", "account": "telegram", "profile": PROFILE, "path": None, "records": [],
   "command": ["tg", "{profile}", "config", "set", "limit", "20"]},
  {"kind": "setup", "account": "telegram", "profile": PROFILE, "path": "setup/telegram-account.json", "records": [],
   "command": ["tg", "{profile}", "store", "import", "{path}", "--yes"]},
]
report = []
for n, part in enumerate(parts, 1):
  rel = f"telegram/part-{n:02d}.json"
  text = dump({**header, "chats": {"about": export["chats"].get("about", ""), "list": part}})
  (out / rel).write_text(text)
  keys = [(c["id"], m["id"]) for c in part for m in c["messages"]]
  if seen.intersection(keys):
    raise SystemExit(f"{rel}: a message is in two parts")
  seen.update(keys)
  imports.append({"kind": "telegram", "account": "telegram", "profile": PROFILE, "path": rel,
                  "records": [f"{c}:{m}" for c, m in keys if (c, m) in wanted],
                  "command": ["tg", "{profile}", "import", "{path}", "--yes"]})
  report.append({"part": rel, "mb": round(len(text.encode()) / 2**20), "chats": len(part), "messages": len(keys)})
if seen != {(c["id"], m["id"]) for c in export["chats"]["list"] for m in c["messages"]}:
  raise SystemExit("the parts do not hold the export's messages")
(out / "imports.json").write_text(json.dumps(imports))
print(json.dumps({"parts": report, "messages": len(seen), "records_in_parts": sum(len(i["records"]) for i in imports),
                  "records": len(records)}, indent=1))
