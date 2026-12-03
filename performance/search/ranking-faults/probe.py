"""Best rank of a question's key records for a few queries: probe.py <size> <keys,comma> <query>... (LIMIT, TAG)."""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
size, keys, queries = sys.argv[1], sys.argv[2].split(","), sys.argv[3:]
for query in queries:
    proc = subprocess.run([str(HERE / "ww"), "search", "all", query, "--json", "--limit", os.environ.get("LIMIT", "50")],
                          capture_output=True, text=True, timeout=600)
    refs = [i["ref"] for i in json.loads(proc.stdout)["items"]]
    ranks = [refs.index(k) + 1 if k in refs else None for k in keys]
    print(os.environ.get("TAG", ""), ranks, "|", query)
