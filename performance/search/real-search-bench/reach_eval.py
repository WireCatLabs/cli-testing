"""NEED-96 A (2026-12-17): scores reach_sim.py's variants (imported unchanged) on one set of questions. No model calls.

  SB_KEYS=v5.1 python3 -I reach_eval.py dev   [variant,variant,…]   the 63 dev questions
  SB_KEYS=v5.1 python3 -I reach_eval.py new17 <variant>             the 17 held-out questions: run once, after the
                                                                     arm is written in reach-prereg.md
Pages: wcat-main3 (cli-core c0c9c16 + wirecat c84dcc6). Per variant: L1 pass by accept rule, questions gained and lost
against `ship` (main as it is), valid messages reached of all valid, and page tokens (median, p90). Question ids are
printed for the private report only. Output: reviews/search-bench-v5/reach-eval-<set>.json.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import reach_sim as rs  # noqa: E402
import search_bench as sb  # noqa: E402

PAGES = "wcat-main3"


def main(which: str, names: list[str]) -> None:
  store = rs.Store()
  qs = {q: v for q, v in sb.questions().items() if (v.get("set") == "new17") == (which == "new17")}
  pages = {q: json.loads((sb.OUT / PAGES / f"{q}.json").read_text()) for q in qs}
  parsed = {q: rs.page_hits(p) for q, p in pages.items()}
  base_tok = sb.tokens({q: p["stdout"] for q, p in pages.items()})
  variants = {n: rs.VARIANTS[n] for n in names if n in rs.VARIANTS}
  for n in names:
    if "+" in n:
      a, b = n.split("+")
      variants[n] = {**rs.VARIANTS[a], **{k: rs.VARIANTS[b][k] for k in ("chats", "next", "newest_small")}}
  out = {}
  for name, v in variants.items():
    rows, texts = {}, {}
    for q, item in qs.items():
      hits, shown = parsed[q]
      reached, lines = rs.simulate(store, hits, shown, rs.query_stems(item["question"]), v)
      texts[q] = "\n".join(lines)
      refs = {f"{x['chat']}/{x['message_id']}" for x in item["valid"]}
      rows[q] = {"rule": item["accept"], "L1": sb.rule_pass(q, item["accept"], item["valid"], reached),
                 "reached": len(refs & reached), "valid": len(refs), "lines": len(lines)}
    tok = sb.tokens(texts)
    for q in rows:
      rows[q]["tokens"] = base_tok[q] + tok[q]
    out[name] = rows
  base = out.get("ship")
  print(f"| variant ({which}, {len(qs)}) | L1 | gained | lost | list | latest | one | any | expl | valid reached | "
        "median tok | p90 tok |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
  for name, rows in out.items():
    def k(r):
      return f"{sum(x['L1'] for x in rows.values() if sb.kind(x['rule']) == r)}"
    t = sorted(x["tokens"] for x in rows.values())
    gained = [q for q in rows if base and rows[q]["L1"] and not base[q]["L1"]]
    lost = [q for q in rows if base and base[q]["L1"] and not rows[q]["L1"]]
    print(f"| {name} | {sum(x['L1'] for x in rows.values())} | {len(gained)} {gained} | {len(lost)} {lost} | "
          f"{k('list')} | {k('latest')} | {k('one')} | {k('any')} | {k('explanations')} | "
          f"{sum(x['reached'] for x in rows.values())} of {sum(x['valid'] for x in rows.values())} | "
          f"{t[len(t) // 2]:,} | {t[int(len(t) * 0.9)]:,} |")
  (sb.OUT / f"reach-eval-{which}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
  main(sys.argv[1], sys.argv[2].split(",") if len(sys.argv) > 2 else list(rs.VARIANTS))
