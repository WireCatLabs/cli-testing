"""Summarise a hook.mjs profile: phases, statements grouped by the cli-core function that ran them, and gaps."""
import json, sys
from collections import defaultdict

rows = [json.loads(l) for l in open(sys.argv[1])]
top = int(sys.argv[2]) if len(sys.argv) > 2 else 25
ev = [r for r in rows if "pid" not in r]
sql = [r for r in ev if r["ev"] in ("sql", "exec")]
hook = next(r for r in ev if r["ev"] == "hook")
end = next(r for r in ev if r["ev"] == "exit")
launch = [r for r in rows if r.get("ev") == "launcher-hook"]
shift = (hook["origin"] - launch[0]["origin"]) if launch else 0
print(f"launcher->program start {shift:.0f} ms; hook at {hook['t']:.0f} ms; first sql {sql[0]['t']:.0f} ms;"
      f" last sql end {sql[-1]['t'] + sql[-1]['dt']:.0f} ms; exit {end['t']:.0f} ms")
tot_dt = sum(r["dt"] for r in sql)
tot_rb = sum(r.get("rb", 0) for r in sql)
print(f"statements {len(sql)}; sql time {tot_dt:.0f} ms; sql disk {tot_rb / 1e6:.0f} MB; process disk "
      f"{end['proc']['rb'] / 1e6:.0f} MB; main thread disk {end['io']['rb'] / 1e6:.0f} MB; rchar {end['proc']['rchar'] / 1e6:.0f} MB")
for t in end["threads"]:
  if t["rb"] or t["rchar"] > 1e6:
    print(f"  thread {t['comm']}: disk {t['rb'] / 1e6:.0f} MB rchar {t['rchar'] / 1e6:.0f} MB")


LANES = ["inPersonRecords", "personMail", "searchNotes", "searchEvents", "nearestCrmActivities", "copyViewers",
         "trackerLane", "codeLane", "searchBusiness", "searchRecordLane", "meetingLane", "withMeetingDocuments",
         "heldPeriodsOf", "withDirections", "withLater", "notIndexed", "taskPage", "suspiciousRefs", "tasksHolding",
         "scopedAccounts", "groupScoped", "viewersOf", "crmViewers", "messagesOf", "searchMessages", "sourceScope",
         "openStore", "unifiedSearch", "searchEverywhere"]


def lane(r):
  at = r.get("at") or []
  names = [a.split("@")[0] for a in at]
  for n in names:
    for l in LANES:
      if n == l or n.endswith("." + l):
        if l == "messagesOf" and any(x.startswith("knn") or x == "searchVectors" for x in names):
          return "messagesOf:meaning"
        return l
  return "other:" + "/".join(names[1:4])


def lane_old(r):
  at = r.get("at") or []
  # the frame just under searchAll / searchEverywhere names the lane; fall back to the outermost core frame
  names = [a.split("@")[0] for a in at]
  for i, n in enumerate(names):
    if n in ("searchAll", "searchEverywhere", "unifiedSearch") and i > 0:
      return "/".join(names[max(0, i - 2):i])
  return "/".join(names[:3]) or "(no frame)"


by = defaultdict(lambda: [0, 0.0, 0, set()])
for r in sql:
  k = lane(r)
  by[k][0] += 1
  by[k][1] += r["dt"]
  by[k][2] += r.get("rb", 0)
print(f"\n{'ms':>8} {'MB':>7} {'n':>5}  caller chain")
for k, (n, dt, rb, _) in sorted(by.items(), key=lambda kv: -kv[1][1])[:top]:
  print(f"{dt:8.0f} {rb / 1e6:7.1f} {n:5d}  {k}")
print("\ntimeline (consecutive statements of one lane merged; wall = until the next segment starts)")
segs = []
for r in sql:
  k = lane(r) if r["ev"] == "sql" else "exec:" + r["sql"][:20]
  if segs and segs[-1]["k"] == k:
    s = segs[-1]
  else:
    s = {"k": k, "t": r["t"], "n": 0, "dt": 0.0, "rb": 0}
    segs.append(s)
  s["n"] += 1
  s["dt"] += r["dt"]
  s["rb"] += r.get("rb", 0)
for i, s in enumerate(segs):
  nxt = segs[i + 1]["t"] if i + 1 < len(segs) else end["t"]
  wall = nxt - s["t"]
  if wall > 30 or s["rb"] > 5e6:
    print(f"  t={s['t']:7.0f} wall {wall:6.0f} ms sql {s['dt']:6.0f} ms {s['rb'] / 1e6:7.1f} MB n={s['n']:4d}  {s['k']}")
print("\nslowest statements")
for r in sorted(sql, key=lambda r: -r["dt"])[:top]:
  print(f"{r['dt']:8.0f} ms {r.get('rb', 0) / 1e6:7.1f} MB rows={r.get('rows', '-')} t={r['t']:.0f} {r['sql'][:160]}\n           {' < '.join((r.get('at') or [])[:4])}")
print("\ngaps > 60 ms between statements (JS work or awaits)")
prev = hook["t"]
prev_r = None
for r in sql + [end]:
  gap = r["t"] - prev
  if gap > 60:
    print(f"  {prev:7.0f} -> {r['t']:7.0f}  {gap:6.0f} ms  after: {' < '.join((prev_r or {}).get('at', [])[:3])}\n"
          f"{'':30}before: {' < '.join(r.get('at', [])[:3])}")
  prev = r["t"] + r.get("dt", 0)
  prev_r = r
