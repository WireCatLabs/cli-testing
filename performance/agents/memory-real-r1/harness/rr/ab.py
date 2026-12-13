"""Free reranker check on memory-real-r1's 65 keyed questions (2026-12-13). wcat itself never reranks, so this asks the
product question directly: if Core's mMARCO reranker (top 50, rich input with the parent cut to 300 characters,
mixed 0.3 / 0.7) reordered `search all --only messages`'s hits, would the key messages move up?

  python3 -I ab.py msgs     the p1 build's `search all '<q>' --only messages --json --limit 100`, in idea6's jail
  python3 -I ab.py pairs    Core's pair text for the first 50 hits, from the store copy (sqlite immutable)
  python3 -I ab.py score    mMARCO scores in the jail (network unshared, model bound read-only)
  python3 -I ab.py report   totals only

Per-question files stay in OUT (private scratch, 0700); the report prints totals only.
"""
import json
import os
from datetime import datetime, timezone
import sqlite3
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent.parent / "retrieval-lanes"))
import idea6  # noqa: E402

OUT = Path(os.environ["WCAT_RR_OUT"])
SCORER = HERE / "score.mjs"
STATE = Path(os.environ["WCAT_AUDIT_STORE"]) / "wirecat-state"
MMARCO = STATE / "models/text/mmarco"
ENGINES = STATE / "engines"
BUILD = "p1"
DEPTH, WEIGHT, PARENT_CHARACTERS, RRF_K = 50, 0.7, 300, 60
idea6.OUT = OUT


def jail(inner: list[str], model: bool) -> list[str]:
  args = idea6.jail(BUILD, False, inner)
  i = args.index("--chdir")
  extra = ["--ro-bind", str(SCORER), "/opt/rr/score.mjs"]
  if model:
    extra += ["--ro-bind", str(MMARCO), f"{idea6.INSIDE_MODELS}/text/mmarco"]
    for name in ("@wirecat", "@huggingface"):
      extra += ["--ro-bind", str(ENGINES / name), f"{idea6.INSIDE_MODELS}/../engines/{name}"]
  args[i:i] = extra
  return args


def guarded(argv: list[str]) -> int:
  stat = idea6.STORE_DB.stat()
  before = (stat.st_size, stat.st_mtime_ns)
  code = subprocess.run(argv, text=True).returncode
  stat = idea6.STORE_DB.stat()
  print(f"exit {code}; store {'unchanged' if before == (stat.st_size, stat.st_mtime_ns) else 'CHANGED'}")
  return code


def msgs() -> None:
  for name in ("questions.json", "keys-resolved.json"):
    target = OUT / name
    if not target.exists():
      target.write_bytes((ROOT / "reviews/idea6" / name).read_bytes())
      target.chmod(0o600)
  inner = ["/usr/bin/python3", "-I", "/opt/idea6/idea6_inner.py", "p1-msgs", json.dumps(idea6.MSGS, ensure_ascii=False)]
  guarded(jail(inner, False))


def ref_parts(ref: str) -> tuple[str, str]:
  account, chat, msg = ref.split("/")[1:4]
  return chat, msg


def pairs() -> None:
  con = sqlite3.connect(idea6.STORE_URI, uri=True)
  chats = {ext: (pk, title) for pk, ext, title in con.execute("SELECT id, external_id, title FROM chats WHERE account_id = 1")}
  (OUT / "pairs").mkdir(mode=0o700, exist_ok=True)
  questions = {q["qid"]: q["query"] for q in json.loads((OUT / "questions.json").read_text())}

  def row(chat_pk: int, ext: str):
    return con.execute("SELECT sender_name, sent_at, text, reply_to_external_id FROM messages "
                       "WHERE chat_id = ? AND external_id = ?", (chat_pk, ext)).fetchone()

  missing = 0
  for qid, question in questions.items():
    r = json.loads((OUT / "p1-msgs" / f"{qid}.json").read_text())
    items = json.loads(r["stdout"])["items"] if r["exit"] == 0 else []
    refs, passages = [], []
    for item in items[:DEPTH]:
      chat, msg = ref_parts(item["ref"])
      chat_pk, title = chats.get(chat, (None, None))
      hit = row(chat_pk, msg) if chat_pk else None
      if not hit:
        missing += 1
        hit = (item.get("sender_name"), item.get("timestamp"), item.get("excerpt", ""), None)

      def line(m) -> str:
        v = m[1]
        if isinstance(v, (int, float)):
          v = datetime.fromtimestamp(v / 1000 if v > 1e11 else v, timezone.utc).isoformat()
        sent = (v or "")[:10] or "undated"
        return f"[{title or chat} · {m[0] or 'unknown'} · {sent}] {m[2] or ''}"

      parent = row(chat_pk, hit[3]) if chat_pk and hit[3] else None
      passages.append("\n".join([line(parent)[:PARENT_CHARACTERS], line(hit)] if parent else [line(hit)]))
      refs.append([chat, msg])
    target = OUT / "pairs" / f"{qid}.json"
    target.write_text(json.dumps({"question": question, "refs": refs, "passages": passages}, ensure_ascii=False))
    target.chmod(0o600)
  print(f"pairs for {len(questions)} questions; hits not found in the store: {missing}")


def score() -> None:
  guarded(jail(["/opt/node/bin/node", "/opt/rr/score.mjs"], True))


def scaled(values: list[float]) -> list[float]:
  low, high = min(values), max(values)
  return [(v - low) / (high - low) if high > low else 1.0 for v in values]


def report() -> None:
  keys = json.loads((OUT / "keys-resolved.json").read_text())
  rows, seconds = [], []
  for qid, ks in keys.items():
    p = json.loads((OUT / "pairs" / f"{qid}.json").read_text())
    s = json.loads((OUT / "scores" / f"{qid}.json").read_text())
    refs = [tuple(r) for r in p["refs"]]
    keyset = {(k["chat"], k["msg"]) for k in ks}
    seconds.append(s["seconds"])
    if not refs:
      rows.append((qid, None, None))
      continue
    fused = scaled([1 / (RRF_K + i + 1) for i in range(len(refs))])
    read = scaled(s["scores"])
    order = sorted(range(len(refs)), key=lambda i: -((1 - WEIGHT) * fused[i] + WEIGHT * read[i]))
    before = next((i + 1 for i, r in enumerate(refs) if r in keyset), None)
    after = next((rank + 1 for rank, i in enumerate(order) if refs[i] in keyset), None)
    rows.append((qid, before, after))

  def within(col: int, n: int) -> int:
    return sum(1 for r in rows if r[col] is not None and r[col] <= n)

  inpool = sum(1 for r in rows if r[1] is not None)
  better = sum(1 for r in rows if r[1] and r[2] < r[1])
  worse = sum(1 for r in rows if r[1] and r[2] > r[1])
  print(f"questions {len(rows)}; a key in the first {DEPTH} hits: {inpool}")
  for n in (1, 3, 5, 10, 20):
    gained = sum(1 for r in rows if r[1] and r[2] <= n < r[1])
    lost = sum(1 for r in rows if r[1] and r[1] <= n < r[2])
    print(f"key in top {n}: search all {within(1, n)}, reranked {within(2, n)} (gained {gained}, lost {lost})")
  print(f"best key moved up {better}, down {worse}, same {inpool - better - worse}")
  mrr = lambda col: sum(1 / r[col] for r in rows if r[col]) / len(rows)  # noqa: E731
  print(f"MRR over all {len(rows)} questions (no key in 50 = 0): search all {mrr(1):.3f}, reranked {mrr(2):.3f}")
  print(f"scoring 50 pairs, warm, WebAssembly: median {statistics.median(seconds):.2f} s, "
        f"p90 {sorted(seconds)[int(0.9 * len(seconds))]:.2f} s, max {max(seconds):.2f} s")
  (OUT / "rows.json").write_text(json.dumps(rows))
  (OUT / "rows.json").chmod(0o600)


if __name__ == "__main__":
  {"msgs": msgs, "pairs": pairs, "score": score, "report": report}[sys.argv[1]]()
