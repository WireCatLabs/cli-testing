"""W4 refinement (owner ruling 2026-12-14): question types, by a rule written before any outcome was looked at.
Reads only the question text and its key (keys-v2.json, unans.json). Prints ids, types and counts only.

  python3 -I w4_types.py      writes w4-types.json

Rule, first match wins:
  e  unanswerable       the question is in unans.json (no key message)
  d  spread             the key messages sit in two or more chats
  b  period or date     the question names a period or asks for a date (PERIOD below)
  a  read on            two or more key messages, all in one chat
  c  direct lookup      one key message
"""
import json
import os
import re
from pathlib import Path

ROOT = Path(os.environ.get("WCAT_REAL_R1_DIR") or Path(__file__).resolve().parent)
KEYS = ROOT / "keys-v2.json"
UNANS = ROOT / "unans.json"
OUT = ROOT / "w4-types.json"
PERIOD = re.compile(
  r"\b(когда|какого числа|в како[йм] (день|месяц|год)|дат[аеуы]|вчера|сегодня|позавчера|завтра"
  r"|на (этой|прошлой|той) неделе|(в|на) выходн|недел[юие]|месяц[ае]?|"
  r"январ|феврал|март|апрел|ма[йея]\b|июн|июл|август|сентябр|октябр|ноябр|декабр|"
  r"осень|осенью|весн|лет(ом|о)\b|зим|\b20\d\d\b|"
  r"when|what date|which day|yesterday|today|last (week|month|year)|this (week|month|year)|"
  r"january|february|march|april|may|june|july|august|september|october|november|december)",
  re.I)


def type_of(item: dict) -> str:
  if item.get("set") == "unans" or not item.get("messages"):
    return "e"
  if len({m["chat"] for m in item["messages"]}) >= 2:
    return "d"
  if PERIOD.search(item["question"]):
    return "b"
  return "a" if len(item["messages"]) >= 2 else "c"


def main() -> None:
  items = json.loads(KEYS.read_text()) | json.loads(UNANS.read_text())
  types = {q: type_of(item) for q, item in items.items()}
  OUT.write_text(json.dumps(types, indent=1))
  for t in "abcde":
    ids = [q for q, v in types.items() if v == t]
    print(t, len(ids), " ".join(ids))


if __name__ == "__main__":
  main()
