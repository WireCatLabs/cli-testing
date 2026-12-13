"""Fold rules, simulated: the order a messages pass printed (`search all --only messages --json
--limit 100`) is cut into a page of LIMIT hits by each fold rule, as search-all-page.ts's pageOf cuts it (no stretch, no
own slots). Per rule: questions whose page shows a key, whose key the fold hides (its chat folded while the key is in
the order), the chats a page shows, and the lines the dominant chat takes.

  python3 -I idea7_fold.py <label of a msgs pass> [limit]

The order from a limit-100 pass is itself cut by the fold at 100 hits, so ranks past ~100 are not the full order:
this compares rules on the head of the list, where a page is cut. Prints counts only.
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea6  # noqa: E402

OUT = idea6.OUT
CHAT, TOP = 3, 5


def page(order: list[tuple[str, str]], limit: int, rule: str) -> tuple[list[tuple[str, str]], set[str]]:
  head = order[:limit]
  counts: dict[str, int] = {}
  for chat, _ in head:
    counts[chat] = counts.get(chat, 0) + 1
  top = order[0][0] if order else None

  def cap(chat: str) -> int:
    base = TOP if chat == top else CHAT
    if rule == "R0":
      return base
    if rule == "nofold-head":
      return max(base, counts.get(chat, 0))
    if rule == "dominant":
      # A chat that holds half or more of the first `limit` hits keeps all of those.
      return max(base, counts.get(chat, 0)) if counts.get(chat, 0) * 2 >= limit else base
    if rule == "dominant-leave3":
      return max(base, min(counts.get(chat, 0), limit - CHAT)) if counts.get(chat, 0) * 2 >= limit else base
    raise SystemExit(f"unknown rule {rule}")

  items, shown = [], {}
  at = 0
  for at, (chat, msg) in enumerate(order):
    if len(items) >= limit:
      break
    if shown.get(chat, 0) < cap(chat):
      items.append((chat, msg))
      shown[chat] = shown.get(chat, 0) + 1
  else:
    at = len(order)
  if len(items) < limit:
    on = set(items)
    back = [h for h in order[:at] if h not in on][: limit - len(items)]
    rank = {h: i for i, h in enumerate(order)}
    items = sorted(items + back, key=lambda h: rank[h])
  on = set(items)
  folded = {chat for chat, msg in order if (chat, msg) not in on and shown.get(chat, 0) >= cap(chat)}
  return items, folded


def main() -> None:
  label = sys.argv[1]
  limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10
  questions = json.loads((OUT / "questions.json").read_text())
  resolved = json.loads((OUT / "keys-resolved.json").read_text())
  orders = {}
  for q in questions:
    r = json.loads((OUT / label / f"{q['qid']}.json").read_text())
    items = json.loads(r["stdout"]).get("items") or [] if r["exit"] == 0 else []
    orders[q["qid"]] = [tuple(i["ref"].split("/")[2:4]) for i in items if i.get("kind") == "message"]
  print(f"| rule ({label}, page {limit}) | key on page | fold hid key | chats per page (median) | most lines one chat (median) |")
  print("|---|---:|---:|---:|---:|")
  for rule in ("R0", "dominant", "dominant-leave3", "nofold-head"):
    shown = hid = 0
    chats, most = [], []
    for qid, order in orders.items():
      keys = {(r["chat"], r["msg"]) for r in resolved[qid]}
      items, folded = page(order, limit, rule)
      if keys & set(items):
        shown += 1
      elif any(h in keys for h in order) and any(h[0] in folded for h in order if h in keys):
        hid += 1
      per = {}
      for chat, _ in items:
        per[chat] = per.get(chat, 0) + 1
      chats.append(len(per))
      most.append(max(per.values(), default=0))
    print(f"| {rule} | {shown} | {hid} | {statistics.median(chats)} | {statistics.median(most)} |")


if __name__ == "__main__":
  main()
