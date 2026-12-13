"""One export of the owner's Telegram (store copy src/wirecat.db, read-only) for every contestant of a slice:

  telegram/DataExport/result.json   Telegram Desktop's JSON export layout; wcat imports it, the grep row reads it
  md/<chat id>/<YYYY-MM-DD>.md      one file per chat per local day, rendered from result.json (not from the store)
  records.jsonl                     one line per exported message (chat, id, date, sender, text, md file)
  setup/telegram-account.json       the exporting account, for `tg <profile> store import` before `tg import`
  export.json                       window, counts and sha256 of each output

A slice is every chat's messages inside the windows (all chats, so the noise is real), deleted messages left out.
Private: the folder is mode 700. Prints counts only.

  .venv/bin/python -I export.py <name> <from YYYY-MM-DD> <to YYYY-MM-DD> [<from> <to> ...]
"""
import hashlib
import json
import os
import re
import sqlite3
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
STORE = ROOT / "src" / "wirecat.db"
TZ = ZoneInfo("Europe/Madrid")
URL = re.compile(r"https?://\S+")


def write(path: Path, text: str) -> str:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(text)
  return hashlib.sha256(text.encode()).hexdigest()


def entities(text: str) -> list[dict[str, str]]:
  out, last = [], 0
  for match in URL.finditer(text):
    if match.start() > last:
      out.append({"type": "plain", "text": text[last:match.start()]})
    out.append({"type": "link", "text": match.group(0)})
    last = match.end()
  if last < len(text) or not out:
    out.append({"type": "plain", "text": text[last:]})
  return out


def flat(parts: list[dict[str, str]]):
  if len(parts) == 1 and parts[0]["type"] == "plain":
    return parts[0]["text"]
  return [p["text"] if p["type"] == "plain" else p for p in parts]


def bare(external: str) -> int:
  """Telegram Desktop writes a supergroup's or channel's id without -100 and a basic group's without the sign."""
  s = str(external)
  return int(s[4:]) if s.startswith("-100") else abs(int(s))


def chat_type(kind: str, external: str, username: str | None) -> str:
  if kind == "saved":
    return "saved_messages"
  if kind == "dialog":
    return "personal_chat"
  if kind == "channel":
    return "public_channel" if username else "private_channel"
  if str(external).startswith("-100"):
    return "public_supergroup" if username else "private_supergroup"
  return "private_group"


def main() -> None:
  name, bounds = sys.argv[1], sys.argv[2:]
  if not bounds or len(bounds) % 2:
    sys.exit(__doc__)
  windows = [(bounds[i], bounds[i + 1]) for i in range(0, len(bounds), 2)]
  out = ROOT / "data" / name
  if out.exists():
    sys.exit(f"{out} exists: remove it by its path first")
  out.mkdir(parents=True)
  out.chmod(0o700)
  ms = [(int(datetime.fromisoformat(a).replace(tzinfo=TZ).timestamp() * 1000),
         int(datetime.fromisoformat(b).replace(tzinfo=TZ).timestamp() * 1000)) for a, b in windows]
  where = " or ".join("(m.sent_at >= ? and m.sent_at < ?)" for _ in ms)
  db = sqlite3.connect(f"file:{STORE}?mode=ro&immutable=1", uri=True)
  owner_id = db.execute("select external_id from accounts where provider = 'telegram'").fetchone()[0]
  owner_name = db.execute(
    "select sender_name, count(*) n from messages where outgoing = 1 group by 1 order by n desc limit 1"
  ).fetchone()[0]
  rows = db.execute(
    "select c.external_id, c.kind, c.title, c.username, m.external_id, m.sent_at, m.edited_at, m.sender_name, "
    "i.external_id, m.sender_chat_external_id, m.outgoing, m.reply_to_external_id, m.text "
    "from messages m join chats c on c.id = m.chat_id left join identities i on i.id = m.sender_identity_id "
    f"where m.deleted_at is null and ({where}) order by c.external_id, m.sent_at, cast(m.external_id as integer)",
    [x for pair in ms for x in pair],
  ).fetchall()
  chats: dict[str, dict] = {}
  for chat, kind, title, username, mid, sent, edited, sender, ident, sender_chat, outgoing, reply, text in rows:
    entry = chats.setdefault(chat, {"kind": kind, "title": title, "username": username, "messages": []})
    when = datetime.fromtimestamp(sent / 1000, TZ)
    if outgoing:
      from_id = f"user{owner_id}"
    elif sender_chat:
      from_id = f"channel{bare(sender_chat)}"
    elif ident:
      from_id = f"user{ident}"
    else:
      from_id = None
    msg = {
      "id": int(mid), "type": "message", "date": when.strftime("%Y-%m-%dT%H:%M:%S"),
      "date_unixtime": str(sent // 1000), "from": sender, "from_id": from_id,
    }
    if edited:
      e = datetime.fromtimestamp(edited / 1000, TZ)
      msg["edited"], msg["edited_unixtime"] = e.strftime("%Y-%m-%dT%H:%M:%S"), str(edited // 1000)
    if reply:
      msg["reply_to_message_id"] = int(reply)
    parts = entities(text or "")
    msg["text"] = flat(parts) if text else ""
    msg["text_entities"] = parts if text else []
    entry["messages"].append(msg)
  listing = []
  for chat, entry in sorted(chats.items(), key=lambda kv: max(m["date_unixtime"] for m in kv[1]["messages"]),
                            reverse=True):
    item = {"name": entry["title"], "type": chat_type(entry["kind"], chat, entry["username"]), "id": bare(chat),
            "messages": sorted(entry["messages"], key=lambda m: (int(m["date_unixtime"]), m["id"]))}
    if item["type"] == "saved_messages":
      item.pop("name")
    listing.append(item)
  first, _, last = owner_name.partition(" ")
  export = {
    "about": "Here is the data you requested. Remember: Telegram is ad free, it doesn't sell your data.",
    "personal_information": {"user_id": int(owner_id), "first_name": first, "last_name": last, "phone_number": "",
                             "username": "", "bio": ""},
    "profile_pictures": [],
    "chats": {"about": "This is the list of all chats with their messages.", "list": listing},
    "left_chats": {"about": "This is the list of chats you left or were removed from.", "list": []},
  }
  hashes = {"result.json": write(out / "telegram" / "DataExport" / "result.json",
                                 json.dumps(export, ensure_ascii=False, indent=1))}
  account = {"synthetic": True, "account": {"id": str(owner_id), "name": owner_name, "username": None},
             "chats": [{"id": str(owner_id), "title": "Saved Messages", "kind": "saved"}]}
  hashes["telegram-account.json"] = write(out / "setup" / "telegram-account.json", json.dumps(account))
  # Markdown from the export itself, so every Markdown tool reads exactly what wcat and the grep row read.
  data = json.loads((out / "telegram" / "DataExport" / "result.json").read_text())
  records, days = [], defaultdict(list)
  for item in data["chats"]["list"]:
    title = item.get("name") or "Saved Messages"
    by_id = {m["id"]: m for m in item["messages"]}
    for m in item["messages"]:
      text = m["text"] if isinstance(m["text"], str) else "".join(
        p if isinstance(p, str) else p["text"] for p in m["text"])
      day = m["date"][:10]
      md = f"{item['id']}/{day}.md"
      records.append({"chat": item["id"], "chat_title": title, "type": item["type"], "id": m["id"],
                      "date": m["date"], "sender": m.get("from"), "text": text, "md": md if text.strip() else None})
      if text.strip():
        replied = by_id.get(m.get("reply_to_message_id"))
        who = f"{m.get('from')} ↪ {replied.get('from')}" if replied else f"{m.get('from')}"
        days[(item["id"], title, day)].append((m["date"][11:16], who, text, m["id"]))
  manifest, md_hash = {}, hashlib.sha256()
  for (chat, title, day), lines in sorted(days.items()):
    authors = sorted({w.split(" ↪ ")[0] for _, w, _, _ in lines if w and w != "None"})
    head = ["---", f"date: {json.dumps(day)}", 'kind: "telegram chat"', f"source: {json.dumps(title, ensure_ascii=False)}",
            f"authors: {json.dumps(authors, ensure_ascii=False)}", "---", "", f"# {title} — {day}", ""]
    body = [f"{t} {w}: {x}" for t, w, x, _ in lines]
    rel = f"{chat}/{day}.md"
    md_hash.update(write(out / "md" / rel, "\n".join(head + body) + "\n").encode())
    manifest[rel] = [f"{chat}:{mid}" for _, _, _, mid in lines]
  write(out / "md.manifest.json", json.dumps(manifest, ensure_ascii=False))
  hashes["md"] = md_hash.hexdigest()
  with (out / "records.jsonl").open("w") as handle:
    for r in records:
      handle.write(json.dumps(r, ensure_ascii=False) + "\n")
  summary = {
    "windows": windows, "chats": len(listing), "messages": len(records),
    "messages_with_text": sum(1 for r in records if r["md"]), "text_chars": sum(len(r["text"]) for r in records),
    "md_files": len(manifest), "sha256": hashes, "store": str(STORE), "timezone": str(TZ),
  }
  write(out / "export.json", json.dumps(summary, indent=1))
  for path in out.rglob("*"):
    os.chmod(path, 0o700 if path.is_dir() else 0o600)
  print(json.dumps({k: v for k, v in summary.items() if k != "sha256"}))


main()
