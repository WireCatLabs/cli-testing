"""idea6.py's passes of any builds side by side, read with idea6's own cell readers. Prints Markdown totals; writes
nothing.

  python3 -I idea7_report.py <build> [<build> …]

Per build: the messages list (`search all --only messages --json --limit 100`, model on) and the words lane alone
(model hidden), each as how many questions have a key in the top 1/10/25/100, how many returned no message at all,
time-limit cuts and seconds; the page (`--compact`): key as a hit line, in the first 10 hit lines, as a later line,
hidden in a folded chat, absent; seconds.
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea6  # noqa: E402


def cells(build: str) -> dict:
  questions = json.loads((idea6.OUT / "questions.json").read_text())
  resolved = json.loads((idea6.OUT / "keys-resolved.json").read_text())
  out = {}
  for q in questions:
    qid = q["qid"]
    keys = {(r["chat"], r["msg"]) for r in resolved[qid]}
    row = {}
    for kind in ("msgs", "words"):
      if (idea6.OUT / f"{build}-{kind}" / f"{qid}.json").exists():
        row[kind] = idea6.json_cell(f"{build}-{kind}", qid, keys)
    if (idea6.OUT / f"{build}-page" / f"{qid}.json").exists():
      row["page"] = idea6.page_cell(f"{build}-page", qid, keys)
    out[qid] = row
  return out


def lane_row(build: str, kind: str, rows: dict) -> str:
  got = [r[kind] for r in rows.values() if kind in r]
  if not got:
    return f"| {build} {kind} | – | – | – | – | – | – | – |"
  within = [sum(c["rank"] is not None and c["rank"] <= n for c in got) for n in (1, 10, 25, 100)]
  empty = sum(c.get("items") == 0 for c in got)
  secs = [c.get("seconds", 0) for c in got]
  cut = sum(bool(c.get("time_cut")) for c in got)
  return (f"| {build} {kind} ({len(got)}) | " + " | ".join(map(str, within)) +
          f" | {empty} | {cut} | {statistics.median(secs):.1f} / {max(secs):.1f} |")


def page_row(build: str, rows: dict) -> str:
  got = [r["page"] for r in rows.values() if "page" in r]
  if not got:
    return f"| {build} | – | – | – | – | – | – |"
  secs = [c.get("seconds", 0) for c in got]
  return (f"| {build} ({len(got)}) | {sum(c['state'] == 'hit' for c in got)} | "
          f"{sum(c['state'] == 'hit' and c['place'] <= 10 for c in got)} | {sum(c['state'] == 'later' for c in got)} | "
          f"{sum(c['state'] == 'chat folded' for c in got)} | {sum(c['state'] == 'absent' for c in got)} | "
          f"{statistics.median(secs):.1f} / {max(secs):.1f} |")


def main() -> None:
  builds = sys.argv[1:]
  table = {b: cells(b) for b in builds}
  print("| Lane | top 1 | top 10 | top 25 | top 100 | no hits | time-limit cut | s median / max |")
  print("|---|---:|---:|---:|---:|---:|---:|---|")
  for b in builds:
    for kind in ("msgs", "words"):
      print(lane_row(b, kind, table[b]))
  print("\n| Page | key as hit line | hit line in top 10 | later line | fold hid it | absent | s median / max |")
  print("|---|---:|---:|---:|---:|---:|---|")
  for b in builds:
    print(page_row(b, table[b]))


if __name__ == "__main__":
  main()
