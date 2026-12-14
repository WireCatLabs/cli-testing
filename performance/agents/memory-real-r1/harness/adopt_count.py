"""Owner's point (2026-12-13): a feature the agent never sees or uses is not tested. For each hint feature of the
wcat page, counts per session whether it was shown, noticed and used. Ids, counts and call numbers only, never
message text.

  python3 -I adopt_count.py <run>[,<run>…] [--json out.json]

Features and their tests (a later call = any call after the one whose output showed the line):
- fold: `more_in_chat: N more hits from this chat · <command>`.
  used = a later call runs that command (whitespace-normalised); own = a later `search all` scoped to that chat by
  id or title with other words; noticed = used or own, or a reasoning summary that names more or folded hits.
- thread: `# next: N hits from <chat> … read them as one conversation: wcat messages show <ref> …`.
  used = a later `messages show <ref>`; noticed = used, or a later call opens or searches that chat.
- period: `# next: "<words>" was read as A…B …: wcat search all '… date:[A TO B] …'`.
  used = a later call holds that exact `date:[…]`; noticed = used, or any later call with `date:`.
- later: an indented `later: <ref>` line under a hit.
  used = a later `messages show <ref>` (or `show <ref>`); noticed = used, or the ref's id in a later command or the
  answer.
- key: whether the line pointed at a key (fold: the folded chat holds a key; thread: the window's chat holds a key;
  later: the later ref is a key). U* questions have no keys.
"""
import gzip
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
KEYS = json.loads((ROOT / "reviews/idea6/keys-resolved.json").read_text())
FOLD = re.compile(r"^\s+(?:more_in_chat: (\d+) more hits from this chat · |not_shown: (\d+) more hits of this chat .*?: )"
                  r"(wcat search all .*)$")
THREAD = re.compile(r"^(?:# next: (\d+) hits from .+?|\s+conversation: (\d+) hits of this chat) on \S+ lie within "
                    r".*?: (wcat messages show (msg:\S+).*)$")
PERIOD = re.compile(r"^(?:# next: |\s+period: )\".+?\" was read as .*?: (wcat search all .*)$")
LATER = re.compile(r"^\s+later: (msg:telegram/\d+/(-?\d+)/(\d+)) ")
HIT = re.compile(r"^(msg:telegram/\d+/(-?\d+)/(\d+)) · [^·]+ · ([^·]+?) · ")
CHAT_ID = re.compile(r"(?:chat:\\?\"|--chat '?)telegram/\d+/(-?\d+)")
CHAT_TITLE = re.compile(r'chat:\\?"([^"\\]+)')
WINDOW = re.compile(r"date:\[[^\]]+\]")
MORE_WORDS = re.compile(r"\b(more hits|more results|folded|more in (this|the) chat|additional hits)\b", re.I)


def events(db: Path):
  con = sqlite3.connect(db)
  pend = []
  for role, tc, content, reasoning in con.execute(
      "select role, tool_calls, content, reasoning from messages order by id"):
    if role == "assistant":
      yield "think", (reasoning or "") + " " + (content or ""), ""
      if tc:
        pend += json.loads(tc)
    elif role == "tool":
      call = pend.pop(0) if pend else {}
      try:
        cmd = json.loads(call["function"]["arguments"]).get("command", "")
      except Exception:
        cmd = ""
      try:
        out = json.loads(content).get("output", "")
      except Exception:
        out = content or ""
      yield "call", cmd or "", out
  con.close()


def norm(cmd: str) -> str:
  return " ".join(cmd.replace('\\"', '"').split())


def session(run: str, qid: str) -> dict:
  trial = ROOT / "runs/full" / run / "trials/wcat-b" / qid
  keys = {(c, m) for c, m in ((r["chat"], r["msg"]) for r in KEYS.get(qid, []))}
  key_chats = {c for c, _ in keys}
  with tempfile.TemporaryDirectory(prefix="adopt-", dir=ROOT / "tmp") as tmp:
    db = Path(tmp) / "t.db"
    with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
      shutil.copyfileobj(src, out)
    evs = list(events(db))
  calls, thinks = [], []  # thinks[i] = reasoning text seen after call i
  for kind, a, b in evs:
    if kind == "call":
      calls.append((a, b))
      thinks.append("")
    elif thinks:
      thinks[-1] += " " + a
  answer = json.loads((trial / "result.json").read_text()).get("answer") or ""
  titles = {}
  shown = {"fold": [], "thread": [], "period": [], "later": []}
  for i, (cmd, out) in enumerate(calls):
    for line in out.splitlines():
      if m := HIT.match(line):
        titles.setdefault(m[2], m[4].strip())
      if m := FOLD.match(line):
        chat = CHAT_ID.search(m[3])
        shown["fold"].append({"call": i, "cmd": m[3], "chat": chat[1] if chat else None, "n": int(m[1] or m[2])})
      elif m := THREAD.match(line):
        shown["thread"].append({"call": i, "cmd": m[3], "ref": m[4], "chat": m[4].split("/")[-2]})
      elif m := PERIOD.match(line):
        w = WINDOW.search(m[1])
        shown["period"].append({"call": i, "cmd": m[1], "window": w[0] if w else None})
      elif m := LATER.match(line):
        shown["later"].append({"call": i, "ref": m[1], "chat": m[2], "id": m[3]})
  res = {"run": run, "qid": qid, "calls": len(calls), "features": {}}
  for feat, items in shown.items():
    seen_keys = set()
    inst = []
    for it in items:
      key = (feat, it.get("cmd") and norm(it["cmd"]), it.get("ref"))
      if key in seen_keys:
        continue
      seen_keys.add(key)
      later_calls = calls[it["call"] + 1:]
      later_text = " ".join(thinks[it["call"]:])
      used = noticed = own = False
      if feat == "fold":
        title = titles.get(it["chat"], "\0")
        used = any(norm(c) == norm(it["cmd"]) for c, _ in later_calls)
        own = any("search all" in c and (f'/{it["chat"]}"' in c.replace('\\"', '"') or f'chat:"{title}' in c
                                         .replace('\\"', '"') or ("--chat" in c and f'/{it["chat"]}' in c))
                  for c, _ in later_calls) and not used
        noticed = used or own or bool(MORE_WORDS.search(later_text))
        hits_key = it["chat"] in key_chats
      elif feat == "thread":
        used = any(f"messages show {it['ref']}" in c for c, _ in later_calls)
        title = titles.get(it["chat"], "\0")
        noticed = used or any(f"/{it['chat']}/" in c or f'/{it["chat"]}"' in c.replace('\\"', '"')
                              or f'chat:"{title}' in c.replace('\\"', '"') for c, _ in later_calls)
        hits_key = it["chat"] in key_chats
      elif feat == "period":
        used = bool(it["window"]) and any(it["window"] in c for c, _ in later_calls)
        noticed = used or any("date:" in c for c, _ in later_calls)
        hits_key = None
      else:
        used = any(re.search(rf"\b(messages )?show {re.escape(it['ref'])}\b", c) for c, _ in later_calls)
        noticed = used or any(it["id"] in c for c, _ in later_calls) or it["id"] in answer
        hits_key = (it["chat"], it["id"]) in keys
      inst.append({"call": it["call"] + 1, "used": used, "own": own, "noticed": noticed, "key": hits_key,
                   "calls_after": len(later_calls)})
    res["features"][feat] = inst
  # Moves made with or without a hint (skill-variant study, 2026-12-13), so an arm with no hints has a comparison.
  key_refs = [f"/{c}/{m}" for c, m in keys]
  key_chat_refs = [f"/{c}/" for c in key_chats]
  res["moves"] = {
    "searches": sum("search all" in c for c, _ in calls),
    "date_queries": sum("search all" in c and "date:" in c for c, _ in calls),
    "chat_flag": sum("--chat" in c for c, _ in calls),
    "windows": sum("messages show" in c and ("--before-n" in c or "--after-n" in c) for c, _ in calls),
    "opens": sum("messages show" in c for c, _ in calls),
    "key_chat_opens": sum("messages show" in c and any(k in c for k in key_chat_refs) for c, _ in calls),
    "key_in_output": any(key_seen(o, keys, key_refs) for _, o in calls),
    # NEED-76 (2026-12-14): the answer's chat opened by any command: a read or listing that names it by ref
    # (`messages show`, `--chat`, a message ref) or a search scoped to its title (`chat:"<title>`). None when the
    # question has no key chat (unanswerable).
    "key_chat_read": (any(any(f"/{k}/" in c or f"/{k}\"" in c.replace('\\"', '"') or c.rstrip().endswith(f"/{k}")
                              or f'chat:"{titles.get(k, chr(0))}' in c.replace('\\"', '"') for k in key_chats)
                          for c, _ in calls) if key_chats else None),
  }
  return res


GROUP_REF = re.compile(r"^# ref: msg:telegram/\d+/(-?\d+)/<id> ")
GROUP_ID = re.compile(r"^(?:\s+later: )?#(\d+) · ")


def key_seen(out: str, keys: set, key_refs: list[str]) -> bool:
  """A key message printed in one output: as a full reference, or in a one-chat page's grouped layout (a `# ref:`
  header with `<id>`, then `#<id>` lines), which the page scorer once read as absent (2026-12-13)."""
  if any(k + " " in out or k + "\n" in out or k + ")" in out for k in key_refs):
    return True
  group = None
  for line in out.splitlines():
    if m := GROUP_REF.match(line):
      group = m[1]
    elif group and (m := GROUP_ID.match(line)) and (group, m[1]) in keys:
      return True
  return False


def main() -> None:
  runs = sys.argv[1].split(",")
  out_json = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
  rows = []
  for run in runs:
    for trial in sorted((ROOT / "runs/full" / run / "trials/wcat-b").iterdir()):
      if "." in trial.name or not (trial / "transcript.db.gz").exists():
        continue
      rows.append(session(run, trial.name))
  print("run | feature | sessions shown | noticed | used (exact) | own variant | instances shown/noticed/used | "
        "key-pointing instances shown/used")
  for run in runs + ["ALL"]:
    rs = [r for r in rows if run in ("ALL", r["run"])]
    for feat in ("fold", "thread", "period", "later"):
      ss = [r["features"][feat] for r in rs if r["features"][feat]]
      if not ss:
        continue
      inst = [i for s in ss for i in s]
      keyi = [i for i in inst if i["key"]]
      print(f"{run} | {feat} | {len(ss)}/{len(rs)} | {sum(any(i['noticed'] for i in s) for s in ss)} | "
            f"{sum(any(i['used'] for i in s) for s in ss)} | {sum(any(i['own'] for i in s) for s in ss)} | "
            f"{len(inst)}/{sum(i['noticed'] for i in inst)}/{sum(i['used'] for i in inst)} | "
            f"{len(keyi)}/{sum(i['used'] for i in keyi)}")
  print("run | sessions | searches | date: queries | --chat | windows | opens | key-chat opens | key ref in output")
  for run in runs:
    ms = [r["moves"] for r in rows if r["run"] == run]
    tot = lambda k: sum(m[k] for m in ms)  # noqa: E731
    print(f"{run} | {len(ms)} | {tot('searches')} | {tot('date_queries')} | {tot('chat_flag')} | {tot('windows')} | "
          f"{tot('opens')} | {tot('key_chat_opens')} | {tot('key_in_output')}")
  if out_json:
    Path(out_json).write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
  main()
