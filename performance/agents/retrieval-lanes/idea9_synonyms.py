"""Offline: can a synonym of a question's words move anything? Store read with sqlite immutable=1, no network, no model
call. Input: OUT/idea9-terms.json (each content term's synonyms and stems, from idea9_terms.mjs).

Fired: some synonym's stem is a word or the start of one in the message word index (as knownTerms reads it). Gain:
a key message's stems hold a synonym's stem and not the term's own.

  python3 -I idea9_synonyms.py        prints counts; per-question rows go to OUT/idea9-synonyms.json
"""
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea6  # noqa: E402

OUT = idea6.OUT
STORE_URI = idea6.STORE_URI
RESULT = OUT / "idea9-synonyms.json"


def main() -> None:
  terms = json.loads((OUT / "idea9-terms.json").read_text())
  resolved = json.loads((OUT / "keys-resolved.json").read_text())
  con = sqlite3.connect(STORE_URI, uri=True)

  def held(stem: str) -> bool:
    return con.execute("SELECT 1 FROM message_words_vocab WHERE col = 'normalized_text' AND term >= ? AND term <= ? "
                       "LIMIT 1", (stem, stem + "\U0010ffff")).fetchone() is not None

  def keys_with(stem: str, pks: list[int]) -> set[int]:
    match = 'stems : "' + stem.replace('"', '""') + '"'
    return {pk for (pk,) in con.execute(
      "SELECT rowid FROM message_stems WHERE message_stems MATCH ? AND rowid IN (SELECT value FROM json_each(?))",
      (match, json.dumps(pks)))}

  rows, fired, gain, with_dict = {}, [], [], 0
  for qid, items in terms.items():
    pks = [r["pk"] for r in resolved[qid]]
    kept, helps = {}, []
    for item in items:
      stems = [s for s in item["stems"] if held(s)]
      if not stems:
        continue
      kept[item["term"]] = len(stems)
      own = keys_with(item["stem"], pks)
      if any(keys_with(s, pks) - own for s in stems):
        helps.append(item["term"])
    with_dict += any(item["synonyms"] for item in items)
    rows[qid] = {"terms_expanded": kept, "key_holds_only_synonym": helps}
    fired += [qid] if kept else []
    gain += [qid] if helps else []
  RESULT.write_text(json.dumps(rows, ensure_ascii=False, indent=1))
  RESULT.chmod(0o600)
  print(f"questions with a dictionary synonym for some term: {with_dict} of {len(terms)}; with a held one (fires): "
        f"{len(fired)}; expanded terms in all: {sum(len(r['terms_expanded']) for r in rows.values())}")
  print(f"questions where a key message holds a synonym but not the term: {len(gain)}")


if __name__ == "__main__":
  main()
