"""NEED-51 free check (2026-12-11): the 65 keyed questions' `search all --compact` pages, r2 (full-r2's build) against
p1 (the P-changes build), both from idea6's jail. Prints totals only: keys shown, cut hit texts, which `# next:` steps
fired and where the thread step points. Per-question rows go to reviews/idea6/p-pages.json (private).

  python3 -I p_pages.py [old] [new]
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "retrieval-lanes"))
import idea6  # noqa: E402

OUT = ROOT / "reviews/idea6"
ROWS = OUT / "p-pages.json"
NEXT = re.compile(r"^# next: (.*)$")
THREAD = re.compile(r"hits from .* lie within .*wcat messages show msg:telegram/\d+/(-?\d+)/(\d+) ")
CUT = re.compile(r"…\(\+\d+")
BOT = re.compile(r"^msg:\S+ .*\bbot\b")


def page(label: str, qid: str) -> dict:
  r = json.loads((OUT / label / f"{qid}.json").read_text())
  lines = r["stdout"].splitlines()
  nexts = [m[1] for line in lines if (m := NEXT.match(line))]
  thread = next((THREAD.search(n) for n in nexts if THREAD.search(n)), None)
  return {"exit": r["exit"], "cut": sum(bool(CUT.search(line)) for line in lines),
          "bot_rows": sum(bool(BOT.match(line)) for line in lines),
          "period": any("was read as" in n for n in nexts), "thread": thread and [thread[1], thread[2]],
          "missing": sum(line.startswith("# missing:") for line in lines), "chars": len(r["stdout"])}


def main() -> None:
  old, new = (sys.argv[1:3] if len(sys.argv) > 2 else ("r2-page", "p1-page"))
  resolved = json.loads((OUT / "keys-resolved.json").read_text())
  rows, shown = {}, {old: 0, new: 0}
  for qid in sorted(resolved):
    keys = {(k["chat"], k["msg"]) for k in resolved[qid]}
    cells = {label: idea6.page_cell(label, qid, keys) | page(label, qid) for label in (old, new)}
    for label, cell in cells.items():
      shown[label] += cell["state"] in ("hit", "later")
    rows[qid] = cells | {"thread_on_key_chat": bool(cells[new]["thread"]) and cells[new]["thread"][0] in
                         {c for c, _ in keys}, "key_chats": sorted({c for c, _ in keys})}
  ROWS.write_text(json.dumps(rows, indent=1, ensure_ascii=False))
  ROWS.chmod(0o600)
  total = len(rows)

  def count(label: str, field: str) -> int:
    return sum(bool(r[label][field]) for r in rows.values())

  print(f"questions {total}; keys shown (hit or later line): {old} {shown[old]}, {new} {shown[new]}")
  lost = [q for q, r in rows.items() if r[old]["state"] in ("hit", "later") and r[new]["state"] not in ("hit", "later")]
  won = [q for q, r in rows.items() if r[new]["state"] in ("hit", "later") and r[old]["state"] not in ("hit", "later")]
  print(f"keys lost {lost}; keys gained {won}")
  moved = [(q, r[old].get("place"), r[new].get("place")) for q, r in rows.items()
           if r[old].get("place") != r[new].get("place") and r[old]["state"] == r[new]["state"] == "hit"]
  print(f"key place moved: {moved}")
  for field in ("cut", "bot_rows", "period", "thread", "missing"):
    print(f"pages with {field}: {old} {count(old, field)}, {new} {count(new, field)}")
  threads = [q for q, r in rows.items() if r[new]["thread"]]
  print(f"thread step on {len(threads)} pages; on a key's chat: {[q for q in threads if rows[q]['thread_on_key_chat']]}")
  print(f"page chars total: {old} {sum(r[old]['chars'] for r in rows.values())}, "
        f"{new} {sum(r[new]['chars'] for r in rows.values())}")
  print(f"exits not 0: {[q for q, r in rows.items() if r[old]['exit'] or r[new]['exit']]}")


if __name__ == "__main__":
  main()
