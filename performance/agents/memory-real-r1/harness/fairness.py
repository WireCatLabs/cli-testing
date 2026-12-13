"""Fairness check of the key audit's candidate mapping. Local only, no model calls, prints ids and counts only.

For each audited question and row, maps the answer to export messages four ways and compares with what the audit used:
  id     wcat's `msg:telegram/<acct>/<chat>/<id>` citations (the audit's wcat path)
  heur   date + chat title + sender first word, uncapped (the audit's path for every row, capped at 36 per answer)
  quote  quoted fragments of the answer found verbatim in the export (row-neutral, new)
  lines  qmd's `#docid, lines N-M` and `qmd://archive/<chat>/<date>.md:N` citations, mapped through its transcript
         and the day file (qmd only, new)
Writes runs/full/full-run/key-audit/fairness.json (ids only).

  python3 -I fairness.py
"""
import bisect
import gzip
import json
import os
import re
import sqlite3
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
RUN = ROOT / "runs" / "full" / "full-run"
RECORDS = ROOT / "data" / "full" / "records.jsonl"
MD = ROOT / "data" / "full" / "md"
MANIFEST = ROOT / "data" / "full" / "md.manifest.json"
KEYS = ROOT / "keys.json"
AUDIT_DIR = RUN / "key-audit"
KEY_FIXES = ROOT / "key-fixes.json"
OUT = AUDIT_DIR / "fairness.json"
SCRATCH = Path(os.environ["WCAT_REAL_R1_SCRATCH"])
ROWS = ("wcat-b", "qmd-md", "ceiling")
CAP = 36

WCAT_ID = re.compile(r"msg:telegram/\d+/(-?\d+)/(\d+)")
QUOTE = re.compile(r"«([^»]{15,})»|“([^”]{15,})”|\"([^\"\n]{15,})\"")
QMD_PATH = re.compile(r"qmd://archive/(-?\d+)/(\d{4}-\d\d-\d\d)\.md(?::(\d+))?")
DOCID_HEAD = re.compile(r"qmd://archive/(-?\d+)/(\d{4}-\d\d-\d\d)\.md[^#\n]{0,40}#([0-9a-f]{6})")
DOCID_TITLE = re.compile(r"#([0-9a-f]{6})\\n(?:Title|---)")
LINE_REF = re.compile(r"#([0-9a-f]{6})[^#\n]{0,12}?(?:строк[аи]?|lines?)\s+([\d–\-,\s]+)")
HEADER = re.compile(r"^\d\d:\d\d ")
MONTHS = {"январ": 1, "феврал": 2, "март": 3, "апрел": 4, "ма": 5, "июн": 6, "июл": 7, "август": 8, "сентябр": 9,
          "октябр": 10, "ноябр": 11, "декабр": 12}
RU_DATE = re.compile(r"(\d{1,2})\s+(январ|феврал|март|апрел|ма|июн|июл|август|сентябр|октябр|ноябр|декабр)[а-я]*\s+(\d{4})")
ISO_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def chat_key(chat: str) -> int:
  chat = str(chat)
  return int(chat[4:] if chat.startswith("-100") else chat.lstrip("-"))


def norm(text: str) -> str:
  return re.sub(r"\s+", " ", (text or "").lower().replace("ё", "е")).strip()


def dates_in(text: str) -> set[str]:
  found = {f"{y}-{int(m):02d}-{int(d):02d}" for y, m, d in ISO_DATE.findall(text)}
  for day, month, year in RU_DATE.findall(text):
    found.add(f"{year}-{MONTHS[month]:02d}-{int(day):02d}")
  return found


def transcript_tool_text(path: Path) -> str:
  with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
    db = Path(tmp) / "t.db"
    db.write_bytes(gzip.open(path).read())
    con = sqlite3.connect(db)
    text = "\n".join(c or "" for (c,) in con.execute("select content from messages where role = 'tool'"))
    con.close()
  return text


def line_numbers(spec: str) -> list[tuple[int, int]]:
  spans = []
  for part in re.split(r"[,\s]+", spec):
    nums = [int(n) for n in re.split(r"[–\-]", part) if n.isdigit()]
    if nums:
      spans.append((nums[0], nums[-1]))
  return spans


def messages_at_lines(chat: str, day: str, spans: list[tuple[int, int]], manifest: dict) -> list[tuple[int, int]]:
  rel = f"{chat_key(chat)}/{day}.md"
  ids = manifest.get(rel)
  path = MD / rel
  if not ids or not path.exists():
    return []
  headers = []
  in_front = False
  for n, line in enumerate(path.read_text().splitlines(), 1):
    if n == 1 and line == "---":
      in_front = True
      continue
    if in_front:
      in_front = line != "---"
      continue
    if HEADER.match(line):
      headers.append(n)
  out = []
  for lo, hi in spans:
    for k, start in enumerate(headers):
      end = headers[k + 1] - 1 if k + 1 < len(headers) else 10**9
      if start <= hi and end >= lo and k < len(ids):
        c, i = ids[k].split(":")
        out.append((int(c), int(i)))
  return out


def main() -> None:
  audit = json.loads((AUDIT_DIR / "audit.json").read_text())
  audit_old = json.loads((AUDIT_DIR / "audit.before-bug2.json").read_text())
  rows_map = json.loads((AUDIT_DIR / "rows.json").read_text())
  rows_old = json.loads((AUDIT_DIR / "rows.before-bug2.json").read_text())
  keys = json.loads(KEYS.read_text())
  fixes = json.loads(KEY_FIXES.read_text())
  qids = sorted(set(audit) | set(audit_old))
  answers = {(q, r): json.loads((RUN / "trials" / r / q / "result.json").read_text())["answer"] for q in qids for r in ROWS}
  manifest = json.loads(MANIFEST.read_text())

  audited = defaultdict(set)
  for a, rm in ((audit_old, rows_old), (audit, rows_map)):
    for q, cands in a.items():
      for n, c in enumerate(cands):
        for r in rm.get(f"{q}/C{n + 1}", []):
          audited[(q, r)].add((chat_key(c["chat"]), int(c["id"])))
  verdict = {}
  for a in (audit_old, audit):
    for q, cands in a.items():
      for c in cands:
        verdict[(q, chat_key(c["chat"]), int(c["id"]))] = c["verdict"]

  wanted_dates = {d for a in answers.values() for d in dates_in(a)}
  by_date = defaultdict(list)
  starts, owners, chunks, pos = [], [], [], 0
  meta = {}
  with RECORDS.open() as handle:
    for line in handle:
      m = json.loads(line)
      key = (chat_key(m["chat"]), int(m["id"]))
      if m["date"][:10] in wanted_dates:
        by_date[m["date"][:10]].append(m)
      t = norm(m.get("text"))
      if t:
        starts.append(pos)
        owners.append(key)
        chunks.append(t)
        pos += len(t) + 1
      meta[key] = (m["date"][:10], m.get("chat_title") or "")
  corpus = "\x00".join(chunks)
  del chunks

  def find_quote(fragment: str) -> list[tuple[int, int]]:
    hits, at = [], corpus.find(fragment)
    while at != -1 and len(hits) <= 20:
      hits.append(owners[bisect.bisect_right(starts, at) - 1])
      at = corpus.find(fragment, at + 1)
    return hits if 0 < len(hits) <= 20 else []

  docids: dict[str, tuple[str, str]] = {}
  for q in qids:
    tool = transcript_tool_text(RUN / "trials" / "qmd-md" / q / "transcript.db.gz")
    for chat, day, doc in DOCID_HEAD.findall(tool):
      docids[doc] = (chat, day)
    for m in re.finditer(r"#([0-9a-f]{6})\\nTitle: [^\\]*? — (\d{4}-\d\d-\d\d)", tool):
      near = QMD_PATH.findall(tool[max(0, m.start() - 200): m.start()])
      if near and m.group(1) not in docids:
        docids[m.group(1)] = (near[-1][0], m.group(2))

  report, per_row = {}, {r: defaultdict(int) for r in ROWS}
  for q in qids:
    key_ids = {(chat_key(m["chat"]), int(m["message_id"])) for m in keys[q]["messages"]}
    report[q] = {}
    for r in ROWS:
      text = answers[(q, r)]
      paths = defaultdict(set)
      ordered = []
      for c, i in WCAT_ID.findall(text):
        paths["id"].add((chat_key(c), int(i)))
        ordered.append((chat_key(c), int(i)))
      for day in dates_in(text):
        for m in by_date.get(day, []):
          title = m["chat_title"] or ""
          named = (len(title) >= 4 and title[:20] in text) or (m["type"] == "personal_chat" and title and title in text)
          sender = (m.get("sender") or "").split()
          if named and sender and sender[0] in text:
            paths["heur"].add((chat_key(m["chat"]), int(m["id"])))
            ordered.append((chat_key(m["chat"]), int(m["id"])))
      paths["capped_out"] = set(ordered[CAP:]) - set(ordered[:CAP])
      for groups in QUOTE.findall(text):
        frag = norm(next(g for g in groups if g))
        for piece in re.split(r"\s*(?:…|\.\.\.)\s*", frag):
          if len(piece) >= 15:
            paths["quote"].update(find_quote(piece))
      if r == "qmd-md":
        for doc, spec in LINE_REF.findall(text):
          if doc in docids:
            paths["lines"].update(messages_at_lines(*docids[doc], line_numbers(spec), manifest))
        for chat, day, line in QMD_PATH.findall(text):
          if line:
            paths["lines"].update(messages_at_lines(chat, day, [(int(line), int(line))], manifest))
      fair = (paths["id"] | paths["heur"] | paths["quote"] | paths["lines"]) - key_ids
      missed = fair - audited[(q, r)]
      key_cited = (paths["id"] | paths["heur"] | paths["quote"] | paths["lines"]) & key_ids
      report[q][r] = {
        "dates_named": len(dates_in(text)),
        **{p: len(paths[p] - key_ids) for p in ("id", "heur", "quote", "lines", "capped_out")},
        "audited": len(audited[(q, r)]),
        "key_cited": sorted(key_cited),
        "missed": sorted(missed),
        "missed_by_path": {p: sorted((paths[p] - key_ids) & missed) for p in ("heur", "quote", "lines")},
      }
      for p in ("id", "heur", "quote", "lines", "capped_out", "audited"):
        per_row[r][p] += report[q][r][p]
      per_row[r]["missed"] += len(missed)
      per_row[r]["questions_with_missed"] += bool(missed)

  added = {}
  for q, fix in fixes.items():
    if not isinstance(fix, dict):
      continue
    for m in fix.get("added", []):
      mk = (chat_key(m["chat"]), int(m.get("message_id") or m.get("id")))
      by = {}
      for r in ROWS:
        srcs = []
        if mk in audited[(q, r)]:
          srcs.append("audited")
        rr = report[q][r]
        for p in ("missed_by_path",):
          for path, items in rr[p].items():
            if list(mk) in [list(x) for x in items]:
              srcs.append(f"unmapped-{path}")
        day, title = meta.get(mk, ("", ""))
        same_day = sum(1 for x in audited[(q, r)] if meta.get(x, ("",))[0] == day and x[0] == mk[0])
        by[r] = {"sources": srcs, "same_chat_day_audited": same_day,
                 "answer_names_day": day in dates_in(answers[(q, r)])}
      added[f"{q}:{mk[0]}/{mk[1]}"] = {"day": meta.get(mk, ("",))[0], "rows": by}

  OUT.write_text(json.dumps({"per_row": per_row, "questions": report, "added": added,
                             "docids_mapped": len(docids)}, indent=1, default=list))
  OUT.chmod(0o600)
  print("docids mapped from qmd transcripts:", len(docids))
  for r in ROWS:
    print(r, dict(per_row[r]))
  print()
  for q in qids:
    print(q, {r: {k: (len(v) if isinstance(v, list) else v) for k, v in report[q][r].items() if k != "missed_by_path"}
              for r in ROWS})
  print()
  for k, v in added.items():
    print(k, v["day"], {r: (x["sources"], x["same_chat_day_audited"], x["answer_names_day"]) for r, x in v["rows"].items()})


if __name__ == "__main__":
  main()
