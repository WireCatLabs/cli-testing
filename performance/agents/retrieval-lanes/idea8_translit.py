"""Offline: can a Latin or Cyrillic spelling of a question's words move anything? Store read with sqlite immutable=1,
no network, no model call.

For each question's content terms (stop words dropped, as idea7_sim.py does): the spellings cli-core's respell.ts
makes (latinSpellings for a Cyrillic word, cyrillicSpellings for a Latin one), only those the message word index
holds (as a word or the beginning of one, as knownTerms reads it). Then per question: does a key message hold a
spelling while it holds no word beginning with the term itself? Only those questions can gain.

  RETRIEVAL_EMBED=<build>-embed python3 -I idea8_translit.py    prints counts; per-question rows go to
                                                                 OUT/idea8-translit.json
"""
import json
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea6  # noqa: E402

OUT = idea6.OUT
STORE_URI = idea6.STORE_URI
RESULT = OUT / "idea8-translit.json"

LATIN = dict(zip("абвгдежзиклмнопрстуфхцчшщъыьэюя",
                 ["a", "b", "v", "g", "d", "e", "zh", "z", "i", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f",
                  "h", "ts", "ch", "sh", "sch", "", "y", "", "e", "yu", "ya"]))
CYRILLIC = [("shch", "щ"), ("sch", "щ"), ("zh", "ж"), ("kh", "х"), ("ts", "ц"), ("ch", "ч"), ("sh", "ш"), ("yu", "ю"),
            ("ya", "я"), ("yo", "е"), ("y", "ы")] + list(zip("abcdefghijklmnopqrstuvwxz",
                                                              ["а", "б", "к", "д", "е", "ф", "г", "х", "и", "дж", "к",
                                                               "л", "м", "н", "о", "п", "к", "р", "с", "т", "у", "в",
                                                               "в", "кс", "з"]))


def normalize(text: str) -> str:
  text = unicodedata.normalize("NFKD", text)
  text = "".join(c for c in text if not unicodedata.category(c).startswith("M"))
  return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text).lower()).strip()


def latin_spellings(word: str) -> list[str]:
  if not re.search(r"[а-яё]", word):
    return []
  plain = "".join(LATIN.get(c, c) for c in normalize(word))
  return list(dict.fromkeys([plain, plain.replace("ks", "x")]))


def cyrillic_spellings(word: str) -> list[str]:
  latin = normalize(word)
  if not re.fullmatch(r"[a-z]+", latin) or latin.count("y") > 3:
    return []
  out = [""]
  at = 0
  while at < len(latin):
    frm, to = next(((a, b) for a, b in CYRILLIC if latin.startswith(a, at)), (latin[at], latin[at]))
    letters = ["и", "и", "ы"] if frm == "y" else [to]
    out = [s + l for s in out for l in letters]
    at += len(frm)
  return list(dict.fromkeys(out))


def main() -> None:
  questions = json.loads((OUT / "questions.json").read_text())
  resolved = json.loads((OUT / "keys-resolved.json").read_text())
  stop = json.loads((OUT / "stopflags.json").read_text())
  con = sqlite3.connect(STORE_URI, uri=True)

  def held(term: str) -> int:
    row = con.execute("SELECT sum(doc) FROM message_words_vocab WHERE col = 'normalized_text' AND term >= ? AND term <= ?",
                      (term, term + "\U0010ffff")).fetchone()
    return row[0] or 0

  rows, any_variant, gain = {}, 0, []
  for q in questions:
    qid = q["qid"]
    embed = json.loads((idea6.embeds_dir() / f"{qid}.json").read_text())
    terms = [t for t in dict.fromkeys(embed["terms"]) if not stop.get(t) and len(t) >= 2]
    variants = {}
    for t in terms:
      vs = [v for v in latin_spellings(t) + cyrillic_spellings(t) if len(v) >= 2 and v != t]
      kept = {v: held(v) for v in vs}
      kept = {v: n for v, n in kept.items() if n}
      if kept:
        variants[t] = kept
    texts = [normalize(t or "") for (t,) in con.execute(
      "SELECT normalized_text FROM messages WHERE id IN (SELECT value FROM json_each(?))",
      (json.dumps([r["pk"] for r in resolved[qid]]),))]
    tokens = [set(re.findall(r"\w+", t)) for t in texts]
    helps = []
    for t, kept in variants.items():
      for toks in tokens:
        if any(w.startswith(v) for v in kept for w in toks) and not any(w.startswith(t[:max(3, len(t) - 2)]) for w in toks):
          helps.append(t)
          break
    rows[qid] = {"variants": variants, "key_holds_only_variant": helps}
    any_variant += bool(variants)
    if helps:
      gain.append(qid)
  RESULT.write_text(json.dumps(rows, ensure_ascii=False, indent=1))
  RESULT.chmod(0o600)
  print(f"questions with a held variant of some term: {any_variant} of {len(questions)}; "
        f"variant terms in all: {sum(len(r['variants']) for r in rows.values())}")
  print(f"questions where a key message holds a variant but not the term: {len(gain)}")


if __name__ == "__main__":
  main()
