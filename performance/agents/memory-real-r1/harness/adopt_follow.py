"""Hint adoption (2026-12-13), free check: follow each printed hint once, as an agent that obeys it would. For every
keyed question's page of a build (idea6 `<build>-page`), runs the command on each `not_shown:` and `conversation:`
line in idea6's jail and records whether a key message is in its output and how long the output is. Ids, counts and
characters only.

  python3 -I adopt_follow.py <build>      writes reviews/idea6/<build>-follow/<qid>.json, prints totals
"""
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea6  # noqa: E402

LINE = re.compile(r"^\s+(not_shown|conversation): .*?: (wcat (?:search all|messages show) .*)$")
REF = re.compile(r"msg:telegram/\d+/(-?\d+)/(\d+)")
SHORT = re.compile(r"^#(\d+) · ", re.M)

build = sys.argv[1]
out_dir = idea6.OUT / f"{build}-follow"
out_dir.mkdir(mode=0o700, exist_ok=True)
questions = json.loads((idea6.OUT / "questions.json").read_text())
resolved = json.loads((idea6.OUT / "keys-resolved.json").read_text())
stat = idea6.STORE_DB.stat()
before = (stat.st_size, stat.st_mtime_ns)
for q in questions:
  path = out_dir / f"{q['qid']}.json"
  if path.exists():
    continue
  page = json.loads((idea6.OUT / f"{build}-page" / f"{q['qid']}.json").read_text())["stdout"]
  keys = {(r["chat"], r["msg"]) for r in resolved[q["qid"]]}
  rows = []
  for line in page.splitlines():
    if not (m := LINE.match(line)):
      continue
    argv = shlex.split(m[2])
    chat = (REF.search(m[2]) or re.search(r"--chat '?telegram/\d+/(-?\d+)", m[2]))[1]
    run = subprocess.run(idea6.jail(build, False, ["/opt/wcat-bin/wcat", *argv[1:]]), capture_output=True, text=True,
                         timeout=600)
    got = {(c, i) for c, i in REF.findall(run.stdout)} | {(chat, i) for i in SHORT.findall(run.stdout)}
    rows.append({"kind": m[1], "chat_has_key": chat in {c for c, _ in keys}, "key_reached": bool(got & keys),
                 "chars": len(run.stdout), "exit": run.returncode})
  path.write_text(json.dumps(rows))
  print(q["qid"], [(r["kind"][0], r["key_reached"], r["chars"]) for r in rows], flush=True)
stat = idea6.STORE_DB.stat()
print("store unchanged" if (stat.st_size, stat.st_mtime_ns) == before else "STORE CHANGED")
tot = {}
for q in questions:
  for r in json.loads((out_dir / f"{q['qid']}.json").read_text()):
    t = tot.setdefault(r["kind"], {"lines": 0, "pages": set(), "on_key_chat": 0, "key_reached": 0, "chars": [],
                                   "errors": 0})
    t["lines"] += 1
    t["pages"].add(q["qid"])
    t["on_key_chat"] += r["chat_has_key"]
    t["key_reached"] += r["key_reached"]
    t["chars"].append(r["chars"])
    t["errors"] += r["exit"] != 0
for kind, t in tot.items():
  chars = sorted(t["chars"])
  print(f"{kind}: {t['lines']} lines on {len(t['pages'])} pages; on a key's chat {t['on_key_chat']}; key in the "
        f"command's output {t['key_reached']}; output chars median {chars[len(chars) // 2]} max {chars[-1]}; "
        f"errors {t['errors']}")
