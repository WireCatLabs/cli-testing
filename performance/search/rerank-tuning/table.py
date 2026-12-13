"""Variant table for the reranker study (totals plus the ids of questions that moved; no question text).

  python3 -I table.py <off page label> <variant page label> [<variant page label> …]

Each label is a page pass in OUT (pages.py … page). Counts over the 65 keyed questions:
shown = a key on the agent's page (hit line or later line); first = a key is the first hit; top10 = a key in the
first 10 hits; lost/gained = on the page in one arm and not in the other; seconds = median wall time of one
one-shot `search all` call in the jail.
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, "/home/leemour/.cache/wcat-real-r1")
import idea6  # noqa: E402

idea6.OUT = Path(__file__).resolve().parent / "out"
WATCH = ("H17", "H4", "F3", "4", "F13")


def cells(label: str) -> dict:
  keys = json.loads((idea6.OUT / "keys-resolved.json").read_text())
  return {qid: idea6.page_cell(label, qid, {(k["chat"], k["msg"]) for k in ks}) for qid, ks in keys.items()}


def shown(c: dict) -> bool:
  return c["state"] in ("hit", "later")


def place(c: dict) -> str:
  return str(c["place"]) if c["state"] == "hit" else c["state"]


def main(off: str, variants: list[str]) -> None:
  base = cells(off)
  print(f"{'pass':22} shown first top10  gained/lost on page          first gained/lost   median s  p90 s  "
        + " ".join(f"{w:>6}" for w in WATCH))
  for label in [off, *variants]:
    c = cells(label)
    first = sum(1 for x in c.values() if x["state"] == "hit" and x["place"] == 1)
    top10 = sum(1 for x in c.values() if x["state"] == "hit" and x["place"] <= 10)
    gained = sorted(q for q in c if shown(c[q]) and not shown(base[q]))
    lost = sorted(q for q in c if shown(base[q]) and not shown(c[q]))
    f_gain = sum(1 for q in c if c[q].get("place") == 1 and c[q]["state"] == "hit" and base[q].get("place") != 1)
    f_lost = sorted(q for q in c if base[q].get("place") == 1 and base[q]["state"] == "hit" and c[q].get("place") != 1)
    secs = sorted(x.get("seconds", 0) for x in c.values())
    print(f"{label:22} {sum(map(shown, c.values())):5} {first:5} {top10:5}  +{','.join(gained) or '-'} / "
          f"-{','.join(lost) or '-':18} +{f_gain} / -{','.join(f_lost) or '-':10} {statistics.median(secs):6.1f} "
          f"{secs[int(0.9 * len(secs))]:6.1f}  " + " ".join(f"{place(c[w]):>6}" for w in WATCH))


if __name__ == "__main__":
  main(sys.argv[1], sys.argv[2:])
