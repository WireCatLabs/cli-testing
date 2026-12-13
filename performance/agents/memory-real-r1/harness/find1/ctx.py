"""Print a message with 3 before and after from records.jsonl, for a reading by hand. Usage: ctx.py chat:id ..."""
import json
import os
import sys
from collections import defaultdict

RECORDS = os.path.join(os.environ["WCAT_REAL_R1_DIR"], "data/full/records.jsonl")
want = [tuple(int(x) for x in a.split(":")) for a in sys.argv[1:]]
chats = {c for c, _ in want}
order = defaultdict(list)
texts = {}
with open(RECORDS) as handle:
  for line in handle:
    m = json.loads(line)
    if m["chat"] in chats:
      order[m["chat"]].append((m["date"], m["id"]))
      texts[(m["chat"], m["id"])] = m
for chat, mid in want:
  ids = [i for _, i in sorted(order[chat])]
  at = ids.index(mid)
  print(f"=== {chat}:{mid} {texts[(chat, mid)]['chat_title']}")
  for i in ids[max(0, at - 3): at + 4]:
    m = texts[(chat, i)]
    print(">>" if i == mid else "  ", m["date"], m["sender"], "|", (m["text"] or "")[:400].replace("\n", " "))
