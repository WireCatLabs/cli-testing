"""Key audit for questions no row answered right (both judges): are the messages the rows cited real answers the key
missed? Private; nothing here is ever published.

1. Each row's answer is resolved to export messages the same way for every row, by every path that applies:
   - ids: `msg:telegram/<acct>/<chat>/<id>` (wcat prints them),
   - chat, day and sender in prose: same date, the chat title (or a private partner's name, also declined) and the
     sender's first name named in the answer,
   - quotes: a quoted fragment of the answer found verbatim in the export (dashes, quote marks and ellipses ignored),
   - qmd citations: `#docid, lines N-M` and `qmd://archive/<chat>/<day>.md:N` mapped through the session transcript
     and the day file, a docid without lines narrowed to the senders the answer names.
   No cap per answer: a pool over 36 candidates is split over several auditor calls. Key messages are left out.
2. All candidates of a question are pooled, deduplicated and shuffled under neutral labels, so the auditor cannot
   tell which row found which; the row mapping goes to a separate file.
3. A fresh bare Claude (`claude -p`, no settings, tools, MCP or slash commands, like judge.py's Claude judge) gets the
   question as the owner typed it, the date it was asked, and each candidate with 3 messages before and after from the
   export, and says per candidate: answers / partly / no. Every context line says whether the owner sent it or it
   replies to the owner, and the auditor is told the owner's name. In a first-person question (я, мне, мой, I, my …)
   only a message about the owner's own case counts: sent by the owner, or addressed to the owner or quoting the owner
   in a conversation about the owner's case (owner's ruling on F1, 2026-12-09: the audit accepted other people's
   cases for a question about the owner's own).

Writes runs/full/full-run/key-audit/{audit.json (id, date, chat id, verdict; no text), rows.json (candidate → rows),
calls/<qid>.json (the auditor's raw reply, private)}. With --only-new, audits only candidates no earlier audit saw
(found 2026-12-09: the old resolver read qmd's and grep's citations less completely than wcat's ids) and writes
audit-extra.json, rows-extra.json and calls-extra/. With --recheck-added, audits again every message key_fix.py
added (key-fixes.json) under the first-person rule and writes audit-recheck.json and calls-recheck/: a message in a
first-person question that the owner did not send goes to the auditor, the rest keep their verdict. With --out=<name>,
audits every candidate the rows cited again, as its own wave: audit-<name>.json, rows-<name>.json, calls-<name>/
(the owner's rule of 2026-12-09 for N9 and N12). Prints totals only.

  $WCAT_REAL_R1_DIR/wcatbench/.venv/bin/python -I key_audit.py [--only-new | --recheck-added] [--dry] [qid,qid,...]
"""
import bisect
import csv
import gzip
import json
import os
import random
import re
import sqlite3
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
RUN = ROOT / "runs" / "full" / "full-run"
RECORDS = ROOT / "data" / "full" / "records.jsonl"
MD = ROOT / "data" / "full" / "md"
MANIFEST = ROOT / "data" / "full" / "md.manifest.json"
EXPORT = ROOT / "data" / "full" / "telegram" / "DataExport" / "result.json"
KEY_FIXES = ROOT / "key-fixes.json"
KEYS = ROOT / "keys.json"
UNANS = ROOT / "unans.json"
OUT = RUN / "key-audit"
EARLIER = (OUT / "audit.before-bug2.json", OUT / "audit.json", OUT / "audit-extra.json")
ROWS = ("wcat-b", "qmd-md", "ceiling")
AS_OF = "Thursday 19 November 2026"
CLAUDE = ["claude", "-p", "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--tools", "",
          "--no-session-persistence", "--output-format", "json", "--model", "opus"]
MONTHS = {"январ": 1, "феврал": 2, "март": 3, "апрел": 4, "ма": 5, "июн": 6, "июл": 7, "август": 8, "сентябр": 9,
          "октябр": 10, "ноябр": 11, "декабр": 12}
WCAT_ID = re.compile(r"msg:telegram/\d+/(-?\d+)/(\d+)")
RU_DATE = re.compile(r"(\d{1,2})\s+(январ|феврал|март|апрел|ма|июн|июл|август|сентябр|октябр|ноябр|декабр)[а-я]*\s+(\d{4})")
ISO_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
QUOTE = re.compile(r"«([^»]{15,})»|“([^”]{15,})”|\"([^\"\n]{15,})\"")
QMD_PATH = re.compile(r"qmd://archive/(-?\d+)/(\d{4}-\d\d-\d\d)\.md(?::(\d+))?")
DOCID_HEAD = re.compile(r"qmd://archive/(-?\d+)/(\d{4}-\d\d-\d\d)\.md[^#\n]{0,40}#([0-9a-f]{6})")
DOCID_REF = re.compile(r"#([0-9a-f]{6})(?:[^#\n]{0,12}?(?:строк[аи]?|lines?)\s+([\d–\-,\s]+))?")
HEADER = re.compile(r"^\d\d:\d\d ")
POOL = 36
MAX_QUOTE_HITS = 20
PROMPT = """You check an answer key for a question about the asker's own Telegram archive. The asker typed the question
below on {as_of}. Below are candidate messages from the archive, each with a few messages around it for context. For
each candidate, decide whether that message (read with its context) answers the question as the asker typed it:
"answers" (it gives what was asked), "partly" (it gives part of it, or answers a narrower or nearby reading of the
question), or "no". Judge only the question's words and the messages; a question may have several right answers.

The asker is the archive's owner, {owner}. Each message line is marked [owner] when the owner sent it and [reply to
owner] when it replies to one of the owner's messages.{first_person}

Reply with JSON only: {{"candidates": [{{"label": "C1", "verdict": "answers|partly|no", "why": "one short sentence"}}]}}

Question: {question}

Candidates:
{candidates}"""
FIRST_PERSON_RULE = """

This question is in the first person: it asks about the owner's own case. A candidate counts only if it is about the
owner: the owner sent it, or it is addressed to the owner or quotes the owner in a conversation about the owner's own
case. A message that describes someone else's experience is "no", even when it matches the topic."""
FIRST_PERSON = re.compile(r"(?<![\w])(я|мне|меня|мной|мною|мой|моя|моё|мое|мои|моего|моей|моему|моим|моих|моем|моём|"
                          r"i|me|my|mine|myself)(?![\w])", re.IGNORECASE)


def first_person(question: str) -> bool:
  return bool(FIRST_PERSON.search(question))


def owner_info() -> tuple[str, set[tuple[int, int]], dict[tuple[int, int], int]]:
  """The owner's name, the ids of the owner's messages, and reply targets, from the raw export."""
  export = json.loads(EXPORT.read_text())
  me = export["personal_information"]
  owner_id = f"user{me['user_id']}"
  name = " ".join(x for x in (me.get("first_name"), me.get("last_name")) if x)
  outgoing, replies = set(), {}
  for chat in export["chats"]["list"]:
    cid = chat_key(chat["id"])
    for m in chat.get("messages", []):
      if m.get("from_id") == owner_id:
        outgoing.add((cid, m["id"]))
      if m.get("reply_to_message_id"):
        replies[(cid, m["id"])] = m["reply_to_message_id"]
  return name, outgoing, replies


def chat_key(chat) -> int:
  chat = str(chat)
  return int(chat[4:] if chat.startswith("-100") else chat.lstrip("-"))


def dates_in(text: str) -> set[str]:
  found = {f"{y}-{int(m):02d}-{int(d):02d}" for y, m, d in ISO_DATE.findall(text)}
  for day, month, year in RU_DATE.findall(text):
    found.add(f"{year}-{MONTHS[month]:02d}-{int(day):02d}")
  return found


def norm(text: str) -> str:
  text = (text or "").lower().replace("ё", "е")
  text = re.sub(r"[«»“”\"'…—–‑]|\.\.\.", " ", text)
  return re.sub(r"\s+", " ", text).strip()


def failed_questions() -> list[str]:
  by = defaultdict(dict)
  for v in csv.DictReader((RUN / "judging" / "verdicts.csv").open()):
    by[v["question"]][(v["judge"], v["row"])] = v["verdict"]
  return [q for q, v in by.items()
          if not any(v.get(("claude", r)) == v.get(("gpt", r)) == "correct" for r in ROWS)]


def transcript_tool_text(path: Path) -> str:
  with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
    db = Path(tmp) / "t.db"
    db.write_bytes(gzip.open(path).read())
    con = sqlite3.connect(db)
    text = "\n".join(c or "" for (c,) in con.execute("select content from messages where role = 'tool'"))
    con.close()
  return text


def day_file_ids(chat, day: str, manifest: dict) -> tuple[list[tuple[int, int]], list[int]]:
  rel = f"{chat_key(chat)}/{day}.md"
  path = MD / rel
  if rel not in manifest or not path.exists():
    return [], []
  ids = [tuple(int(x) for x in item.split(":")) for item in manifest[rel]]
  lines = path.read_text().splitlines()
  start = lines.index("---", 1) + 1 if lines and lines[0] == "---" else 0
  headers = [n for n, line in enumerate(lines, 1) if n > start and HEADER.match(line)]
  return ids, headers


def at_lines(chat, day: str, spans: list[tuple[int, int]], manifest: dict) -> set[tuple[int, int]]:
  ids, headers = day_file_ids(chat, day, manifest)
  out = set()
  for lo, hi in spans:
    for k, first in enumerate(headers[: len(ids)]):
      last = headers[k + 1] - 1 if k + 1 < len(headers) else 10**9
      if first <= hi and last >= lo:
        out.add(ids[k])
  return out


def spans_in(spec: str) -> list[tuple[int, int]]:
  spans = []
  for part in re.split(r"[,\s]+", spec or ""):
    nums = [int(n) for n in re.split(r"[–\-]", part) if n.isdigit()]
    if nums:
      spans.append((nums[0], nums[-1]))
  return spans


def named_chat(m: dict, low: str) -> bool:
  title = m["chat_title"] or ""
  if len(title) >= 4 and title[:20].lower() in low:
    return True
  if m["type"] != "personal_chat" or not title:
    return False
  first = title.split()[0].lower()
  return title.lower() in low or (len(first) >= 5 and re.search(rf"\b{re.escape(first[:len(first) - 1])}", low))


def sender_named(m: dict, text: str) -> bool:
  sender = (m.get("sender") or "").split()
  return bool(sender) and sender[0] in text


def main() -> None:
  only_new = "--only-new" in sys.argv
  recheck = "--recheck-added" in sys.argv
  dry = "--dry" in sys.argv
  # --out=<name>: a separate audit wave (every candidate the rows cited, earlier verdicts ignored), its own files.
  wave = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--out=")), "")
  args = [a for a in sys.argv[1:] if not a.startswith("--")]
  keys = json.loads(KEYS.read_text()) | json.loads(UNANS.read_text())
  added = {q: {(chat_key(a["chat"]), int(a["id"])) for a in fix["added"]}
           for q, fix in json.loads(KEY_FIXES.read_text()).items()} if recheck else {}
  qids = args[0].split(",") if args else (sorted(added) if recheck else failed_questions())
  qids = [q for q in qids if keys[q].get("messages")]  # unanswerable items have no key messages to audit
  answers = {(q, r): json.loads((RUN / "trials" / r / q / "result.json").read_text())["answer"] for q in qids for r in ROWS}
  manifest = json.loads(MANIFEST.read_text())
  seen = set()
  if only_new:
    for path in EARLIER:
      if path.exists():
        seen |= {(q, chat_key(c["chat"]), int(c["id"])) for q, cs in json.loads(path.read_text()).items() for c in cs}

  docids: dict[str, tuple[str, str]] = {}
  for q in qids:
    tool = transcript_tool_text(RUN / "trials" / "qmd-md" / q / "transcript.db.gz")
    docids |= {doc: (chat, day) for chat, day, doc in DOCID_HEAD.findall(tool)}

  wanted_dates = {d for a in answers.values() for d in dates_in(a)}
  wanted_dates |= {day for _, day in docids.values()}
  by_id, by_date, order = {}, defaultdict(list), defaultdict(list)
  starts, owners, chunks, pos = [], [], [], 0
  with RECORDS.open() as handle:
    for line in handle:
      m = json.loads(line)
      key = (chat_key(m["chat"]), int(m["id"]))
      m["key"] = key
      order[key[0]].append((m["date"], key[1]))
      if m["date"][:10] in wanted_dates:
        by_date[m["date"][:10]].append(m)
      text = norm(m.get("text"))
      if text:
        starts.append(pos)
        owners.append(key)
        chunks.append(text)
        pos += len(text) + 1
      by_id[key] = {"chat": m["chat"], "date": m["date"], "sender": m.get("sender"), "text": m.get("text"),
                    "chat_title": m["chat_title"]}
  corpus = "\x00".join(chunks)
  del chunks
  positions = {}
  for chat, items in order.items():
    items.sort()
    positions[chat] = [i for _, i in items]

  def quoted(text: str) -> set[tuple[int, int]]:
    out = set()
    for groups in QUOTE.findall(text):
      for piece in re.split(r"\s*(?:…|\.\.\.)\s*", next(g for g in groups if g)):
        piece = norm(piece)
        if len(piece) < 15:
          continue
        hits, at = [], corpus.find(piece)
        while at != -1 and len(hits) <= MAX_QUOTE_HITS:
          hits.append(owners[bisect.bisect_right(starts, at) - 1])
          at = corpus.find(piece, at + 1)
        if len(hits) <= MAX_QUOTE_HITS:
          out.update(hits)
    return out

  def resolve(text: str) -> set[tuple[int, int]]:
    low = text.lower()
    hits = {(chat_key(c), int(i)) for c, i in WCAT_ID.findall(text)}
    for day in dates_in(text):
      hits |= {m["key"] for m in by_date.get(day, []) if named_chat(m, low) and sender_named(m, text)}
    hits |= quoted(text)
    for doc, spec in DOCID_REF.findall(text):
      if doc not in docids:
        continue
      chat, day = docids[doc]
      if spec:
        hits |= at_lines(chat, day, spans_in(spec), manifest)
      else:
        hits |= {m["key"] for m in by_date.get(day, []) if m["key"][0] == chat_key(chat) and sender_named(m, text)}
    for chat, day, line in QMD_PATH.findall(text):
      if line:
        hits |= at_lines(chat, day, [(int(line), int(line))], manifest)
    return hits

  calls_dir = OUT / (f"calls-{wave}" if wave else "calls-extra" if only_new else "calls-recheck" if recheck else "calls")
  OUT.mkdir(mode=0o700, exist_ok=True)
  calls_dir.mkdir(mode=0o700, exist_ok=True)
  owner, outgoing, replies = owner_info()

  def marks(chat: int, mid: int) -> str:
    tags = (["owner"] if (chat, mid) in outgoing else []) + (["reply to owner"] if (chat, replies.get((chat, mid))) in outgoing else [])
    return "".join(f" [{t}]" for t in tags)

  audit, mapping, totals = {}, {}, {"questions": 0, "candidates": 0, "answers": 0, "partly": 0, "no": 0}
  for q in qids:
    key_ids = {(chat_key(m["chat"]), int(m["message_id"])) for m in keys[q]["messages"]}
    fp = first_person(keys[q]["question"])
    found: dict[tuple[int, int], set[str]] = defaultdict(set)
    audit[q] = []
    if recheck:
      # Only a first-person question's messages from someone else need the auditor; the rest keep their verdict.
      for hit in sorted(added.get(q, ())):
        kept = not fp or hit in outgoing
        if kept:
          audit[q].append({"label": "-", "chat": by_id[hit]["chat"], "id": hit[1], "date": by_id[hit]["date"][:10],
                           "verdict": "answers", "first_person": fp, "owner_sent": hit in outgoing,
                           "checked": "kept without a call: " + ("sent by the owner" if fp else "not a first-person question")})
        else:
          found[hit].add("added")
    else:
      for r in ROWS:
        for hit in resolve(answers[(q, r)]):
          if hit in by_id and hit not in key_ids and (q, *hit) not in seen:
            found[hit].add(r)
    if dry:
      per_row = {r: sum(r in rows for rows in found.values()) for r in ROWS}
      print(q, "first person", fp, "candidates", len(found), "per row", per_row, "calls", -(-len(found) // POOL),
            "kept without a call", len(audit[q]))
      continue
    if not found:
      continue
    pool = sorted(found)
    random.Random(f"audit/{q}").shuffle(pool)
    labels = {f"C{n + 1}": hit for n, hit in enumerate(pool)}
    items = list(labels.items())
    for part, start in enumerate(range(0, len(items), POOL)):
      rendered = []
      for label, (chat, mid) in items[start: start + POOL]:
        ids = positions[chat]
        at = ids.index(mid)
        lines = []
        for i in ids[max(0, at - 3): at + 4]:
          m = by_id.get((chat, i))
          if m:
            mark = ">>" if i == mid else "  "
            lines.append(f"{mark} [{m['date']}] {m.get('sender') or '?'}{marks(chat, i)}: "
                         f"{(m.get('text') or '')[:600]}")
        rendered.append(f"{label} (chat: {by_id[(chat, mid)]['chat_title']}; the candidate is marked >>)\n"
                        + "\n".join(lines))
      prompt = PROMPT.format(as_of=AS_OF, owner=owner, first_person=FIRST_PERSON_RULE if fp else "",
                             question=keys[q]["question"], candidates="\n\n".join(rendered))
      with tempfile.TemporaryDirectory(dir="/var/tmp") as cwd:
        done = subprocess.run(CLAUDE, input=prompt, capture_output=True, text=True, cwd=cwd, timeout=900, check=False)  # noqa: S603
      (calls_dir / f"{q}-{part + 1}.json").write_text(done.stdout)
      reply = json.loads(done.stdout)
      body = str(reply.get("result", ""))
      for v in json.loads(body[body.find("{"): body.rfind("}") + 1])["candidates"]:
        chat, mid = labels[v["label"]]
        audit[q].append({"label": v["label"], "chat": by_id[(chat, mid)]["chat"], "id": mid,
                         "date": by_id[(chat, mid)]["date"][:10], "verdict": v["verdict"], "first_person": fp,
                         "owner_sent": (chat, mid) in outgoing})
        mapping[f"{q}/{v['label']}"] = sorted(found[(chat, mid)])
        totals[v["verdict"]] = totals.get(v["verdict"], 0) + 1
        totals["candidates"] += 1
    totals["questions"] += 1
  if dry:
    return
  # Merged into earlier runs' files (one audit per wave), never overwriting other questions.
  names = ((f"audit-{wave}.json", f"rows-{wave}.json") if wave else
           ("audit-extra.json", "rows-extra.json") if only_new else
           ("audit-recheck.json", "rows-recheck.json") if recheck else ("audit.json", "rows.json"))
  for name, new in zip(names, (audit, mapping), strict=True):
    path = OUT / name
    merged = (json.loads(path.read_text()) if path.exists() else {}) | new
    path.write_text(json.dumps(merged, indent=1))
    path.chmod(0o600)
  per_q = {q: {"candidates": len(v), "answers": sum(x["verdict"] == "answers" for x in v),
               "partly": sum(x["verdict"] == "partly" for x in v)} for q, v in audit.items()}
  print(json.dumps({"totals": totals, "per_question": per_q, "files": str(OUT)}, indent=1))


if __name__ == "__main__":
  main()
