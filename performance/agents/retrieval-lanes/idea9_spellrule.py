"""Offline: on how many questions a narrower spelling rule (spellings only for words written like a name: a Latin
letter, all capitals, or a capital first letter not at the start) still lets an other-alphabet spelling fire, read
from idea8_translit.py's rows. An approximation of the CLI: the terms and stop words are idea7_sim.py's, not the
question plan's own.

  python3 -I idea9_spellrule.py        prints counts only
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea6  # noqa: E402

WORD = re.compile(r"[^\W_]+")


def norm(word: str) -> str:
  return unicodedata.normalize("NFKC", word).lower().replace("ё", "е")


def name_like(text: str) -> set[str]:
  out = set()
  for at, word in enumerate(WORD.findall(text)):
    latin = any("a" <= c.lower() <= "z" for c in word)
    caps = len(word) >= 2 and all(c.isupper() for c in word if c.isalpha()) and any(c.isalpha() for c in word)
    capital = at > 0 and word[0].isupper()
    if latin or caps or capital:
      out.add(norm(word))
  return out


questions = {q["qid"]: q["query"] for q in json.loads((idea6.OUT / "questions.json").read_text())}
rows = json.loads((idea6.OUT / "idea8-translit.json").read_text())
before = [qid for qid, row in rows.items() if row["variants"]]
after = [qid for qid, row in rows.items() if set(row["variants"]) & name_like(questions[qid])]
gainers = [qid for qid, row in rows.items() if row["key_holds_only_variant"]]
kept = [qid for qid in gainers if set(rows[qid]["key_holds_only_variant"]) & name_like(questions[qid])]
print(json.dumps({"fires_before": len(before), "fires_after": len(after), "questions": len(rows),
                  "key_only_in_variant": len(gainers), "still_covered": len(kept)}))
