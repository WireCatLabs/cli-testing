"""Pair files from a msgs pass's dumps (the build's own reranker input), one per question, for score.mjs.

  python3 -I dump_pairs.py <msgs label> <pairs folder name>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dumps  # noqa: E402

label, name = sys.argv[1:3]
target = dumps.OUT / name
target.mkdir(mode=0o700, exist_ok=True)
data = dumps.by_question(label)
for qid, d in data.items():
  (target / f"{qid}.json").write_text(json.dumps(
    {"question": d["text"], "refs": [list(r) for r in d["head_s"]], "passages": d["passages"], "scores": d["scores"]},
    ensure_ascii=False))
  (target / f"{qid}.json").chmod(0o600)
print(f"{len(data)} pair files in {target}")
