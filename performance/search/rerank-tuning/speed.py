"""Speed and agreement of reranker models on the build's own pairs (out/pairs-cur, from the current arm's dumps).

  python3 -I speed.py <reference label> <label> […]

Per label: load time, warm scoring time of 50 and of 30 pairs per question (median, p90), and against the reference
model: mean Spearman of the 50 scores, mean overlap of the top 10, and the key's place in the reranked head (mix 0.7,
original top 3 kept within 10) — first / in first 10 — over the questions with a key in the head.
"""
import json
import statistics
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out"


def ranks(values: list[float]) -> list[float]:
  order = sorted(range(len(values)), key=lambda i: values[i])
  r = [0.0] * len(values)
  for n, i in enumerate(order):
    r[i] = n
  return r


def spearman(a: list[float], b: list[float]) -> float:
  ra, rb = ranks(a), ranks(b)
  ma, mb = statistics.mean(ra), statistics.mean(rb)
  num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
  den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
  return num / den if den else 1.0


def head_order(scores: list[float]) -> list[int]:
  n = len(scores)
  own = [1 / (61 + i) for i in range(n)]
  lo, hi = min(own), max(own)
  slo, shi = min(scores), max(scores)
  mixed = [0.3 * (own[i] - lo) / (hi - lo) + 0.7 * ((scores[i] - slo) / (shi - slo) if shi > slo else 1) for i in range(n)]
  order = sorted(range(n), key=lambda i: -mixed[i])
  for i in range(min(3, n)):
    p = order.index(i)
    if p >= 10:
      order.pop(p)
      order.insert(9, i)
  return order


def main(reference: str, labels: list[str]) -> None:
  keys = {q: {(k["chat"], k["msg"]) for k in ks} for q, ks in json.loads((OUT / "keys-resolved.json").read_text()).items()}
  pairs = {f.stem: json.loads(f.read_text()) for f in (OUT / "pairs-cur").glob("*.json")}

  def load(label: str) -> dict:
    return {q: json.loads((OUT / "scores" / label / f"{q}.json").read_text()) for q in pairs}

  ref = load(reference)
  print(f"{'label':14} load s  50 pairs med/p90   30 pairs med/p90  spearman  top10 overlap  key 1st / top10 (n)")
  for label in [reference, *labels]:
    s = load(label)
    meta = json.loads((OUT / "scores" / label / "_load.json").read_text())
    t50 = sorted(sum(x["seconds"][:50]) for x in s.values())
    t30 = sorted(sum(x["seconds"][:30]) for x in s.values())
    rho = statistics.mean(spearman(ref[q]["scores"], s[q]["scores"]) for q in pairs)
    overlap = statistics.mean(
      len(set(sorted(range(len(s[q]["scores"])), key=lambda i: -s[q]["scores"][i])[:10])
          & set(sorted(range(len(ref[q]["scores"])), key=lambda i: -ref[q]["scores"][i])[:10])) for q in pairs)
    first = top10 = n = 0
    for q, p in pairs.items():
      refs = [tuple(r) for r in p["refs"]]
      if not any(r in keys[q] for r in refs):
        continue
      n += 1
      order = [refs[i] for i in head_order(s[q]["scores"])]
      place = next(i + 1 for i, r in enumerate(order) if r in keys[q])
      first += place == 1
      top10 += place <= 10
    print(f"{label:14} {meta['load_s']:5.2f}  {statistics.median(t50):6.2f} / {t50[int(.9 * len(t50))]:5.2f}"
          f"     {statistics.median(t30):6.2f} / {t30[int(.9 * len(t30))]:5.2f}    {rho:6.3f}   {overlap:6.1f}"
          f"          {first} / {top10} ({n})")


if __name__ == "__main__":
  main(sys.argv[1], sys.argv[2:])
