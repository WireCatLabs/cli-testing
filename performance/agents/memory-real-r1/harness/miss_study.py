"""NEED-81 A (2026-12-14): a free study of the misses where the agent had the answer and did not use it. No model calls.

  python3 -I miss_study.py collect          # mechanical facts per miss → miss-study.json (private)
  python3 -I miss_study.py dump <question>  # question, keys and the misses' answers, for the analyst's own reading
  python3 -I miss_study.py tally            # applies the cause rule to miss-study.json + miss-labels.json

Scope: every session of the tournament (sv1, sv2), the batches (svb*), round x and round y whose verdict is not
"correct" from both judges, on an answerable question, where a key message reached a tool output or the key's chat
was opened. The keys are the judges' keys (keys-v2.json; the page scorer's keys-resolved.json holds the same message
sets for every question in scope, checked 2026-12-14).

Cause rule, first match (written in PILOT before any session was labelled):
  K key questionable: the analyst's reading finds the key does not settle what the question asks.
  T the needed key text never reached the agent whole: ref only, every copy cut, or the context pruned after it.
  W the key's chat was opened, but no output held a key message.
  P partial: the answer uses some key messages and misses others the key requires.
  O other message: the answer is built on a different message, an older record included.
  M mixed up: the key is used, but a date, person or amount is wrong, or messages are merged wrongly.
  S skipped: the key text was shown whole and the answer ignores it (no data, or a generic answer).

As reported (2026-12-15, after review): K is a flag column, like the judge split, not a cause, so every miss keeps
what the agent did (misses are memory failures first). A row whose answer holds the key's facts gets F (one judge
disagreed). The first-match view with K first is printed too.
"""
import gzip
import json
import math
import os
import re
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(os.environ.get("WCAT_REAL_R1_DIR") or Path(__file__).resolve().parent)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import adopt_count  # noqa: E402
import sv_table  # noqa: E402

KEYS = json.loads((ROOT / "keys-v2.json").read_text())
FIXES = json.loads((ROOT / "key-fixes.json").read_text())
TYPES = json.loads((ROOT / "w4-types.json").read_text())
OUT = ROOT / "miss-study.json"
LABELS = ROOT / "miss-labels.json"
RUN = re.compile(r"^sv(1|2|b\d|x|y)-([A-Za-z0-9]+)-s\d$")
HIT = re.compile(r"^msg:telegram/\d+/(-?\d+)/(\d+) · ")
LATER = re.compile(r"^\s+later: msg:telegram/\d+/(-?\d+)/(\d+)\b")
GROUP_REF = re.compile(r"^# ref: msg:telegram/\d+/(-?\d+)/<id> ")
GROUP = re.compile(r"^(?:\s+later: )?#(\d+) · ")
REF = re.compile(r"msg:telegram/\d+/(-?\d+)/(\d+)")
CAUSES = "TWPOMSF"
LEVER = {"K": "key problem", "T": "output format", "W": "output format or skill text", "P": "skill text",
         "O": "skill text or model limit", "M": "model limit", "S": "model limit or skill text", "F": "key or grading"}
NAME = {"K": "key questionable", "T": "key text cut or ref only", "W": "chat opened, no key shown",
        "P": "partial: stopped before the rest of the key", "O": "built on a different message",
        "M": "key used, a detail mixed up", "S": "key shown whole and ignored",
        "F": "answer holds the key facts, one judge disagreed"}


def source(run: str) -> str:
  tag = RUN.match(run)[1]
  return {"1": "tournament", "2": "tournament", "x": "round x", "y": "round y"}.get(tag, "batches")


def norm(text: str) -> str:
  return " ".join(text.split())


def calls_of(trial: Path) -> list[tuple[str, str]]:
  with tempfile.TemporaryDirectory(prefix="miss-", dir=ROOT / "tmp") as tmp:
    db = Path(tmp) / "t.db"
    with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
      shutil.copyfileobj(src, out)
    return [(cmd, out) for kind, cmd, out in adopt_count.events(db) if kind == "call"]


def shown_text(line: str, kind: str) -> str:
  parts = line.strip().split(" · ")
  if kind == "hit":
    return " · ".join(parts[4:])
  if kind == "later":
    return " · ".join(parts[2:])
  arrow = next((i for i, p in enumerate(parts) if "→" in p), None)
  return " · ".join(parts[arrow + 1:]) if arrow is not None else ""


def occurrences(out: str) -> list[dict]:
  """Every message line of one output, in order: its chat, id, kind and shown text."""
  rows, group = [], None
  for line in out.splitlines():
    if m := GROUP_REF.match(line):
      group = m[1]
      continue
    if m := HIT.match(line):
      rows.append({"chat": m[1], "id": m[2], "kind": "hit", "text": shown_text(line, "hit")})
    elif m := LATER.match(line):
      rows.append({"chat": m[1], "id": m[2], "kind": "later", "text": shown_text(line, "later")})
    elif group and (m := GROUP.match(line)):
      rows.append({"chat": group, "id": m[1], "kind": "window", "text": shown_text(line, "window")})
  return rows


def whole(shown: str, full: str) -> bool:
  s, f = norm(shown), norm(full)
  return not f or f in s or len(s) >= len(f) - 3


def session(run: str, q: str, letters: str) -> dict:
  trial = ROOT / "runs/full" / run / "trials/wcat-b" / q
  keys = {(str(m["chat"]).split("/")[-1], str(m["message_id"])): m.get("text") or "" for m in KEYS[q]["messages"]}
  calls = calls_of(trial)
  result = json.loads((trial / "result.json").read_text())
  seen_text, seen_whole, seen_ref, first = set(), set(), set(), None
  for i, (cmd, out) in enumerate(calls):
    occ = occurrences(out)
    for rank, o in enumerate(occ):
      k = (o["chat"], o["id"])
      if k not in keys:
        continue
      if o["text"]:
        seen_text.add(k)
        if whole(o["text"], keys[k]):
          seen_whole.add(k)
      else:
        seen_ref.add(k)
      if first is None:
        kind = "search" if "search all" in cmd else "show" if "messages show" in cmd else "other"
        first = {"call": i + 1, "kind": kind, "rank": rank + 1, "of": len(occ),
                 "edge": o["kind"] == "window" and rank in (0, len(occ) - 1),
                 "whole": bool(o["text"]) and whole(o["text"], keys[k])}
    for m in REF.finditer(out):
      if (m[1], m[2]) in keys and (m[1], m[2]) not in seen_text:
        seen_ref.add((m[1], m[2]))
  answer = result.get("answer") or ""
  cited = {(m[1], m[2]) for m in REF.finditer(answer)}
  moves = adopt_count.session(run, q)["moves"]
  return {"run": run, "q": q, "arm": RUN.match(run)[2], "source": source(run), "type": TYPES[q], "v": letters,
          "split": letters.count("R") == 1, "calls": len(calls),
          # result.json's `pruned` is the state folder's size before and after the run, not context pruning.
          "input": result["usage"]["input_tokens"] or 0,
          "capped": bool(result.get("turns_capped")), "keys": len(keys), "seen_text": len(seen_text),
          "seen_whole": len(seen_whole), "ref_only": len(seen_ref - seen_text), "first": first,
          "seen_ids": sorted(i for _, i in seen_text), "cited_ids": sorted(i for _, i in cited & set(keys)),
          "after_first": len(calls) - first["call"] if first else None, "chat_opened": moves["key_chat_read"],
          "cited_key": len(cited & set(keys)), "cited_other": len(cited - set(keys)), "fixed_key": q in FIXES}


def collect() -> None:
  rows = []
  for path in sorted((ROOT / "runs/full").iterdir()):
    if not RUN.match(path.name):
      continue
    verdicts = sv_table.verdicts(path.name)
    for trial in sorted((path / "trials/wcat-b").iterdir()):
      q = trial.name
      if q.startswith("U") or not (trial / "transcript.db.gz").exists():
        continue
      v = verdicts.get(q, {})
      letters = v.get("claude", "?") + v.get("gpt", "?")
      if letters == "RR":
        continue
      moves = adopt_count.session(path.name, q)["moves"]
      if moves["key_in_output"] or moves["key_chat_read"]:
        rows.append(session(path.name, q, letters))
  OUT.write_text(json.dumps(rows, indent=1, ensure_ascii=False))
  print(f"{len(rows)} misses → {OUT}")


def dump(q: str) -> None:
  rows = [r for r in json.loads(OUT.read_text()) if r["q"] == q]
  print("QUESTION:", KEYS[q]["question"])
  for m in KEYS[q]["messages"]:
    print(f"KEY {m['message_id']} {m.get('sender')} {m.get('sent_at_ms')}: {norm(m.get('text') or '')[:300]}")
  if q in FIXES:
    print("FIX:", norm(str(FIXES[q].get("reason")))[:400])
  for r in rows:
    trial = ROOT / "runs/full" / r["run"] / "trials/wcat-b" / q
    answer = norm(json.loads((trial / "result.json").read_text()).get("answer") or "")
    facts = {k: r[k] for k in ("v", "seen_text", "seen_whole", "ref_only", "first", "after_first", "cited_key",
                               "cited_other", "input")}
    print(f"\n== {r['run']} {facts}\n{answer[:700]}")
    for judge in ("claude", "gpt"):
      note = ROOT / "runs/full" / r["run"] / "judging-newkeys" / judge / f"{q}.json"
      if note.exists():
        v = json.loads(note.read_text())["verdicts"][0]
        print(f"  {judge}: {v['verdict']} · {norm(v.get('note') or '')[:300]}")


def wilson(k: int, n: int) -> str:
  if not n:
    return "–"
  z, p = 1.96, k / n
  d = 1 + z * z / n
  c = (p + z * z / (2 * n)) / d
  h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
  return f"{100 * max(0, c - h):.0f}–{100 * min(1, c + h):.0f}%"


def cause(r: dict, label: dict, key_first: bool = False) -> str:
  if key_first and label.get("key_questionable"):
    return "K"
  if r["seen_text"] == 0 and r["ref_only"] or r["seen_text"] and not r["seen_whole"] or label.get("pruned_after"):
    return "T"
  if r["seen_text"] == 0:
    return "W"
  return "F" if label["next"] == "-" else label["next"]


def read_on(r: dict) -> bool:
  """An unseen key message sits later, at any distance, in a chat whose key message the agent was shown."""
  msgs = {str(m["message_id"]): (str(m["chat"]), m["sent_at_ms"]) for m in KEYS[r["q"]]["messages"]}
  seen = [msgs[i] for i in r["seen_ids"] if i in msgs]
  last = {c: max(t for cc, t in seen if cc == c) for c, _ in seen}
  return any(c in last and t > last[c] for i, (c, t) in msgs.items() if i not in r["seen_ids"])


def hint_lines(r: dict) -> dict:
  """On the current page: did a fold, thread or later line point at a key chat or key message, and was it run."""
  feats = adopt_count.session(r["run"], r["q"])["features"]
  pointed = [i for f in ("fold", "thread", "later") for i in feats[f] if i["key"]]
  return {"pointed": bool(pointed), "used": any(i["used"] for i in pointed)}


def tally() -> None:
  rows = json.loads(OUT.read_text())
  labels = json.loads(LABELS.read_text())
  for r in rows:
    label = labels[f"{r['run']}/{r['q']}"]
    r["cause"], r["key_q"], r["first_k"] = cause(r, label), bool(label.get("key_questionable")), cause(r, label, True)
  n, qs = len(rows), {r["q"] for r in rows}
  print("Intervals treat sessions as independent; sessions cluster on few questions, so the real spread is wider.\n")
  print(f"| cause | lever | sessions (of {n}) | 95% CI | questions (of {len(qs)}) | key questioned | "
        "judge split decided |")
  print("|---|---|---:|---:|---:|---:|---:|")
  for c in CAUSES:
    rs = [r for r in rows if r["cause"] == c]
    print(f"| {NAME[c]} | {LEVER[c]} | {len(rs)} | {wilson(len(rs), n)} | {len({r['q'] for r in rs})} | "
          f"{sum(r['key_q'] for r in rs)} | {sum(r['split'] for r in rs)} |")
  kq = [r for r in rows if r["key_q"]]
  print(f"\nkey questioned: {len(kq)} of {n} sessions, {len({r['q'] for r in kq})} of {len(qs)} questions. "
        f"First-match view with K first (the rule as written): "
        f"{dict(Counter(r['first_k'] for r in rows))}")
  ro = [r for r in rows if r["first"] and read_on(r)]
  print(f"did not read on (an unseen key message later in a chat whose key was shown, any distance): {len(ro)} of "
        f"{n} sessions, {len({r['q'] for r in ro})} of {len(qs)} questions; "
        f"by cause {dict(Counter(r['cause'] for r in ro))}")
  cur = [r for r in rows if r["source"] in ("round x", "round y") and r["arm"] != "X2a" and r["cause"] in "POMS"]
  hl = [hint_lines(r) for r in cur]
  print(f"current page, hints on, causes P/O/M/S: {len(cur)} sessions; a fold, thread or later line pointed at a key "
        f"chat or message in {sum(h['pointed'] for h in hl)}, and was run in {sum(h['used'] for h in hl)}")
  srcs = ["tournament", "batches", "round x", "round y"]
  print("\nby source (sessions):\n| cause | " + " | ".join(srcs) + " |\n|---|" + "---:|" * len(srcs))
  for c in CAUSES:
    print(f"| {c} | " + " | ".join(str(sum(r["cause"] == c and r["source"] == s for r in rows)) for s in srcs) + " |")
  print("| all | " + " | ".join(str(sum(r["source"] == s for r in rows)) for s in srcs) + " |")
  print("\nwhere a key first appeared (sessions with a key in output):")
  print("| cause | first page rank median | key in the page's top 5 | calls after, median |")
  print("|---|---:|---:|---:|")
  for c in CAUSES:
    rs = [r for r in rows if r["cause"] == c and r["first"]]
    if not rs:
      continue
    ranks = sorted(r["first"]["rank"] for r in rs)
    after = sorted(r["after_first"] for r in rs)
    print(f"| {NAME[c]} | {ranks[len(ranks) // 2]} | {sum(x <= 5 for x in ranks)} of {len(rs)} | "
          f"{after[len(after) // 2]} |")
  cut = sum(r["seen_text"] and not r["seen_whole"] for r in rows)
  part = sum(r["seen_whole"] < r["seen_text"] for r in rows)
  print(f"\nkey text cut on every copy: {cut} of {n}; some key cut, another whole: {part} of {n}; "
        f"key as a bare ref only: {sum(r['seen_text'] == 0 and r['ref_only'] > 0 for r in rows)} of {n}; "
        f"share of the key's messages shown, median: "
        f"{sorted(r['seen_text'] / r['keys'] for r in rows)[n // 2]:.2f}")
  by_q = defaultdict(Counter)
  for r in rows:
    by_q[r["q"]][r["cause"]] += 1
  print("\nper question (private): " + "; ".join(f"{q} {TYPES[q]}: {dict(c)}" for q, c in sorted(by_q.items())))
  print(f"\njudge split on {sum(r['split'] for r in rows)} of {n}; "
        f"largest session input {max(r['input'] for r in rows)}")


if __name__ == "__main__":
  {"collect": collect, "dump": lambda: dump(sys.argv[2]), "tally": tally}[sys.argv[1]]()
