"""YARN synsets → the synonym file cli-core ships (IDEA-9, 2026-12-10). Reads the downloaded CSV as data only.

  python3 -I yarn_synsets.py <yarn-synsets.csv> <out synsets.txt.gz>

Keeps one-word Cyrillic entries of 3+ letters, ё read as е, and synsets left with 2 to MOST words; a larger synset
mixes senses («рука; жанр; стиль»). Identical synsets once. One synset a line, words separated by spaces.
"""
import csv
import gzip
import re
import sys

MOST = 8
WORD = re.compile(r"[а-я]{3,}")

source, target = sys.argv[1], sys.argv[2]
seen, kept, read = set(), [], 0
with open(source, encoding="utf-8", newline="") as handle:
  for row in csv.DictReader(handle):
    read += 1
    words = sorted({w.strip().lower().replace("ё", "е") for w in row["words"].split(";")})
    words = [w for w in words if WORD.fullmatch(w)]
    if not 2 <= len(words) <= MOST:
      continue
    line = " ".join(words)
    if line in seen:
      continue
    seen.add(line)
    kept.append(line)
with gzip.open(target, "wt", encoding="utf-8", compresslevel=9) as out:
  out.write("\n".join(kept) + "\n")
print(f"read {read} synsets, kept {len(kept)}, words {len({w for line in kept for w in line.split()})}")
