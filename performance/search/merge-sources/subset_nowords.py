"""Writes the queries whose dumped lists hold no hit found by words: the only ones an any-word retry can change.

python3 subset_nowords.py <size> <in.json> <out.json>
"""
import hashlib
import json
import sys
from pathlib import Path

size, src, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
DUMP = Path(f"/var/tmp/wcat-merge/stores/{size}/store/home/dump")
keep = []
for item in json.loads(src.read_text()):
    f = DUMP / (hashlib.sha1(item["query"].encode()).hexdigest() + ".json")
    if not f.exists():
        continue
    d = json.loads(f.read_text())
    if not any(x["by"] and any(b != "meaning" for b in x["by"]) for lst in d["lists"] for x in lst):
        keep.append(item)
out.write_text(json.dumps(keep, ensure_ascii=False, indent=0))
print(out, len(keep))
