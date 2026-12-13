"""Is a key hidden in a `+N more` chat fold really lost? For each question whose page (idea6.py page pass of <build>)
folds the key's chat, two commands an agent would run, in the idea6.py jail with the same build:

  <qid>-<chat>-chat   the fold line's own command (`search all '<words>' chat:"…" --only messages`), as JSON, limit
                      100: the key's rank inside its chat
  <qid>-<chat>-show   `wcat messages show <the chat's top hit on the page> --compact` (the skill's way to open a hit):
                      whether the conversation it prints holds the key

  python3 -I idea8_fold.py prep <build>       writes OUT/<build>-fold/commands.json
  python3 -I idea8_fold.py run <build>        runs them (store through the overlay, no network)
  python3 -I idea8_fold.py report <build>     counts: folded keys, found by the chat's own search, shown by `show`
"""
import json
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea6  # noqa: E402

INNER = Path(__file__).resolve().parent / "idea8_inner.py"
FOLD_CMD = re.compile(r"^\s+more_in_chat: \d+ more hits from this chat · (wcat search all .*)$")


def folded(build: str) -> list[dict]:
  questions = json.loads((idea6.OUT / "questions.json").read_text())
  resolved = json.loads((idea6.OUT / "keys-resolved.json").read_text())
  rows = []
  for q in questions:
    qid = q["qid"]
    keys = {(r["chat"], r["msg"]) for r in resolved[qid]}
    cell = idea6.page_cell(f"{build}-page", qid, keys)
    if cell["state"] != "chat folded":
      continue
    lines = json.loads((idea6.OUT / f"{build}-page" / f"{qid}.json").read_text())["stdout"].splitlines()
    for chat in sorted({chat for chat, _ in keys}):
      top = next((line.split(" ")[0] for line in lines if (m := idea6.HIT.match(line)) and m[1] == chat), None)
      fold = next((m[1] for line in lines if (m := FOLD_CMD.match(line)) and "telegram/" in m[1]
                   and f"/{chat}" in m[1]), None)
      if top is None or fold is None:
        continue
      rows.append({"qid": qid, "chat": chat, "top": top, "fold": fold, "more": cell["fold_more"],
                   "keys": sorted(msg for c, msg in keys if c == chat)})
  return rows


def prep(build: str) -> None:
  out = idea6.OUT / f"{build}-fold"
  out.mkdir(mode=0o700, exist_ok=True)
  rows = folded(build)
  commands = []
  for row in rows:
    argv = shlex.split(row["fold"])
    argv = [a for a in argv if a != "--compact"] + ["--json", "--limit", "100"]
    commands.append({"id": f"{row['qid']}-{row['chat']}-chat", "argv": argv})
    commands.append({"id": f"{row['qid']}-{row['chat']}-show", "argv": ["wcat", "messages", "show", row["top"],
                                                                        "--compact"]})
  (out / "commands.json").write_text(json.dumps(commands, ensure_ascii=False, indent=1))
  (out / "rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
  print(f"{len(commands)} commands for {len(rows)} folded chats")


def run(build: str) -> None:
  args = idea6.jail(build, False, ["/usr/bin/python3", "-I", "/opt/idea6/idea8_inner.py", f"{build}-fold"])
  at = args.index("--chdir")
  args[at:at] = ["--ro-bind", str(INNER), "/opt/idea6/idea8_inner.py"]
  stat = idea6.STORE_DB.stat()
  before = (stat.st_size, stat.st_mtime_ns)
  started = time.time()
  proc = subprocess.run(args, text=True)
  stat = idea6.STORE_DB.stat()
  print(f"exit {proc.returncode} in {time.time() - started:.0f} s; store size and mtime "
        f"{'unchanged' if before == (stat.st_size, stat.st_mtime_ns) else 'CHANGED'}")


def report(build: str) -> None:
  out = idea6.OUT / f"{build}-fold"
  rows = json.loads((out / "rows.json").read_text())
  in_chat, in_show, failed = 0, 0, 0
  for row in rows:
    base = f"{row['qid']}-{row['chat']}"
    chat = json.loads((out / f"{base}-chat.json").read_text())
    items = []
    if chat["exit"] == 0:
      items = [i for i in (json.loads(chat["stdout"]).get("items") or []) if i.get("kind") == "message"]
    else:
      failed += 1
    in_chat += any(i["ref"].split("/")[3] in row["keys"] for i in items)
    show = json.loads((out / f"{base}-show.json").read_text())
    in_show += bool(set(re.findall(r"^#(\d+) · ", show["stdout"], re.M)) & set(row["keys"]))
  print(json.dumps({"folded_chats": len(rows), "key_in_chat_search_first_100": in_chat,
                    "chat_search_failed": failed, "key_in_show_of_top_hit": in_show}))


if __name__ == "__main__":
  {"prep": prep, "run": run, "report": report}[sys.argv[1]](sys.argv[2])
