"""Sum statement time and disk bytes by named functions anywhere in the stack (a statement may count under several)."""
import json, sys

names = sys.argv[2].split(",")
rows = [json.loads(l) for l in open(sys.argv[1])]
tot = {n: [0, 0.0, 0] for n in names}
for r in rows:
  if r.get("ev") != "sql":
    continue
  fs = [a.split("@")[0] for a in r.get("at", [])]
  for n in names:
    if any(f == n or f.endswith("." + n) for f in fs):
      tot[n][0] += 1
      tot[n][1] += r["dt"]
      tot[n][2] += r.get("rb", 0)
for n, (c, dt, rb) in tot.items():
  print(f"{n:24} n={c:5d} {dt:8.0f} ms {rb / 1e6:8.1f} MB")
