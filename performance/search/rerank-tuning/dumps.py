"""Reads the reranker dumps of a msgs pass (OUT/dump-<label>/) with that pass's final lists (OUT/<label>/), by question.

  python3 -I dumps.py <label>      totals: does the final messages list keep the reranker's order?
"""
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out"


def short(ref: str) -> tuple[str, str]:
  return tuple(ref.split("/")[2:4])


def by_question(label: str) -> dict:
  questions = {q["query"].replace("\\", ""): q["qid"] for q in json.loads((OUT / "questions.json").read_text())}
  keys = json.loads((OUT / "keys-resolved.json").read_text())
  found = {}
  for f in sorted((OUT / f"dump-{label}").iterdir()):
    d = json.loads(f.read_text())
    # The CLI escapes query syntax (`\?`) before the search sees the text.
    qid = questions.get(d["text"].replace("\\", ""))
    if qid is None or qid in found:
      continue
    run = json.loads((OUT / label / f"{qid}.json").read_text())
    final = [short(i["ref"]) for i in json.loads(run["stdout"])["items"] if i.get("kind") == "message"]
    found[qid] = d | {
      "qid": qid,
      "head_s": [short(r) for r in d["head"]],
      "list_s": [short(r) for r in d["list"]],
      "final": final,
      "keys": {(k["chat"], k["msg"]) for k in keys[qid]},
    }
  return found


def place(refs: list, keys: set) -> int | None:
  return next((i + 1 for i, r in enumerate(refs) if r in keys), None)


def main(label: str) -> None:
  data = by_question(label)
  agree_top10 = []
  rows = []
  for qid, d in data.items():
    reranked = [d["head_s"][i] for i in d["order"]]
    top = reranked[:10]
    final_top = d["final"][:10]
    agree_top10.append(len(set(top) & set(final_top)))
    rows.append((qid, place(d["list_s"], d["keys"]), place(reranked, d["keys"]), place(d["final"], d["keys"])))
  print(f"questions with a dump: {len(data)}")
  print(f"reranker's own top 10 also in the final messages top 10: mean {sum(agree_top10) / len(agree_top10):.1f} of 10")
  same_first = sum(1 for d in data.values() if d["final"][:1] == [d["head_s"][d["order"][0]]])
  print(f"final first message = reranker's first: {same_first} of {len(data)}")
  moved = [(q, a, b, c) for q, a, b, c in rows if b != c]
  print(f"key place: fused list -> reranker's order -> final list; differs between the last two in {len(moved)}")
  for r in sorted(moved, key=lambda r: r[0]):
    print("  ", r)


if __name__ == "__main__":
  main(sys.argv[1])
