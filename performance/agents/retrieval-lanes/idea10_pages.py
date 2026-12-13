"""idea6.py page passes side by side, with the page's size. Reads OUT/<label>/; writes nothing, prints Markdown totals.

  python3 -I idea10_pages.py <label> [<label> …]      e.g. s2-page fold1-page xv0-page xv1-page xv2-page xv3-page

Shown = the key as a hit line or a later line. Characters = the whole `--compact` stdout.
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea6  # noqa: E402


def main() -> None:
  labels = sys.argv[1:]
  questions = json.loads((idea6.OUT / "questions.json").read_text())
  resolved = json.loads((idea6.OUT / "keys-resolved.json").read_text())
  print("| Page | n | shown | hit line | hit in first 10 | later line | fold hid | absent | chars median / max | "
        "s median / max |")
  print("|---|---:|---:|---:|---:|---:|---:|---:|---|---|")
  for label in labels:
    got, chars = [], []
    for q in questions:
      path = idea6.OUT / label / f"{q['qid']}.json"
      if not path.exists():
        continue
      keys = {(r["chat"], r["msg"]) for r in resolved[q["qid"]]}
      got.append(idea6.page_cell(label, q["qid"], keys))
      chars.append(len(json.loads(path.read_text())["stdout"]))
    count = lambda state: sum(c["state"] == state for c in got)  # noqa: E731
    secs = [c.get("seconds", 0) for c in got]
    print(f"| {label} | {len(got)} | {count('hit') + count('later')} | {count('hit')} | "
          f"{sum(c['state'] == 'hit' and c['place'] <= 10 for c in got)} | {count('later')} | {count('chat folded')} | "
          f"{count('absent')} | {statistics.median(chars):,.0f} / {max(chars):,} | "
          f"{statistics.median(secs):.1f} / {max(secs):.1f} |")


if __name__ == "__main__":
  main()
