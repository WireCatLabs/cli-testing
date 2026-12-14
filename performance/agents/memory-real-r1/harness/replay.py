"""NEED-83 A (2026-12-15): replay, with no model, the reads behind the misses where the agent did not read on, on the
pinned build and a throwaway overlay of the bench store copy (never the live store).

  python3 -I replay.py plan <label>     # jobs for the read-on misses → reviews/idea6/<label>/jobs.json
  python3 -I replay.py run <label>      # runs the jobs in the jail (bwrap, no network, store read-only)
  python3 -I replay.py measure <label>  # did the missing later key message appear; how far past the read's end

A session "did not read on" when a key message it never saw sits later in a chat whose key message it was shown
(miss_study.read_on). Jobs per session:
  offered  every read the page printed for a key chat: a `# next:` thread line or a `later:` ref (as `messages show`)
  last     the agent's own last `messages show` in a key chat (none when it never read one)
Commands are deduplicated across sessions; each session maps to its job numbers.
"""
import json
import os
import re
import shlex
import sqlite3
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(os.environ.get("WCAT_REAL_R1_DIR") or Path(__file__).resolve().parent)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import adopt_count  # noqa: E402
import idea6  # noqa: E402
import miss_study  # noqa: E402
import w4_pages  # noqa: E402

INNER = ROOT / "replay_inner.py"
CHAT_OF_REF = re.compile(r"msg:telegram/\d+/(-?\d+)/(\d+)")


def out_dir(label: str) -> Path:
  return idea6.OUT / label


def missing(r: dict) -> list[tuple[str, str, int]]:
  msgs = {str(m["message_id"]): (str(m["chat"]).split("/")[-1], m["sent_at_ms"])
          for m in miss_study.KEYS[r["q"]]["messages"]}
  seen = [msgs[i] for i in r["seen_ids"] if i in msgs]
  last = {c: max(t for cc, t in seen if cc == c) for c, _ in seen}
  return sorted((c, i, t) for i, (c, t) in msgs.items() if i not in r["seen_ids"] and c in last and t > last[c])


def sessions() -> list[dict]:
  rows = json.loads(miss_study.OUT.read_text())
  return [r for r in rows if r["first"] and miss_study.read_on(r)]


def argv_of(cmd: str) -> list[str]:
  parts = shlex.split(cmd)
  return parts[parts.index("wcat"):] if "wcat" in parts else []


def segments(cmd: str) -> list[str]:
  """An agent may chain reads with && or ;: each wcat segment is one read."""
  return [s.strip() for s in re.split(r"&&|;|\|\|", cmd) if s.strip().startswith("wcat ")]


def reads(r: dict) -> dict:
  chats = {c for c, _, _ in missing(r)}
  calls = miss_study.calls_of(ROOT / "runs/full" / r["run"] / "trials/wcat-b" / r["q"])
  offered, last = [], None
  for cmd, out in calls:
    for line in out.splitlines():
      if (m := adopt_count.THREAD.match(line)) and m[4].split("/")[-2] in chats:
        offered.append(m[3])
      elif (m := adopt_count.LATER.match(line)) and m[2] in chats:
        offered.append(f"wcat messages show {m[1]} --compact")
    for seg in segments(cmd):
      ref = CHAT_OF_REF.search(seg)
      if "messages show" in seg and ref and ref[1] in chats:
        last = seg
  return {"offered": list(dict.fromkeys(offered)), "last": last}


def plan(label: str) -> None:
  rows = sessions()
  jobs, index, mapping = [], {}, {}
  for r in rows:
    got = reads(r)
    ids = {"offered": [], "last": None}
    for kind, cmds in (("offered", got["offered"]), ("last", [got["last"]] if got["last"] else [])):
      for cmd in cmds:
        argv = argv_of(cmd)
        if not argv:
          continue
        key = json.dumps(argv, ensure_ascii=False)
        if key not in index:
          jobs.append({"id": f"{r['run']}/{r['q']}/{kind}", "argv": argv})
          index[key] = len(jobs)
        if kind == "offered":
          ids["offered"].append(index[key])
        else:
          ids["last"] = index[key]
    mapping[f"{r['run']}/{r['q']}"] = ids | {"missing": missing(r)}
  out_dir(label).mkdir(parents=True, exist_ok=True)
  (out_dir(label) / "jobs.json").write_text(json.dumps(jobs, ensure_ascii=False, indent=1))
  (out_dir(label) / "plan.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=1))
  print(f"{len(rows)} sessions, {len(jobs)} distinct reads; sessions with an offered read "
        f"{sum(bool(v['offered']) for v in mapping.values())}, "
        f"with an own read {sum(bool(v['last']) for v in mapping.values())}")


CHAT_TOKEN = re.compile(r'chat:"[^"]*"|chat:\S+|date:\[[^\]]*\]')


def proof_plan(label: str) -> None:
  """A free proof of the fix idea with today's commands, per read-on session:
  scoped   the search that first showed a key, its own words, narrowed to the chat of the missing key
           (`chat:"<title>"`), 30 hits: is the missing key there, and is it the newest hit of that chat?
  forward  `messages show` of the last key the agent saw in that chat, 30 messages forward."""
  store = Store()
  rows = sessions()
  jobs, index, mapping = [], {}, {}
  for r in rows:
    miss = missing(r)
    calls = miss_study.calls_of(ROOT / "runs/full" / r["run"] / "trials/wcat-b" / r["q"])
    cmd = calls[r["first"]["call"] - 1][0]
    seg = next(s for s in segments(cmd) if "search all" in s)
    argv = argv_of(seg)
    words = CHAT_TOKEN.sub("", argv[3]).strip()
    chat = miss[0][0]
    title = store.con.execute("select title from chats where external_id = ?", (chat,)).fetchone()[0]
    seen = [m for m in miss_study.KEYS[r["q"]]["messages"] if str(m["message_id"]) in r["seen_ids"]
            and str(m["chat"]).split("/")[-1] == chat]
    anchor = max(seen, key=lambda m: m["sent_at_ms"])
    account = CHAT_OF_REF.search(json.dumps(calls[r["first"]["call"] - 1][1]))
    ref = f"msg:telegram/{account.group(0).split('/')[1]}/{chat}/{anchor['message_id']}"
    ids = {}
    for kind, job in (("scoped", ["wcat", "search", "all", f'chat:"{title}" {words}', "--compact", "--limit", "30"]),
                      ("forward", ["wcat", "messages", "show", ref, "--after-n", "30", "--compact"])):
      key = json.dumps(job, ensure_ascii=False)
      if key not in index:
        jobs.append({"id": f"{r['run']}/{r['q']}/{kind}", "argv": job})
        index[key] = len(jobs)
      ids[kind] = index[key]
    mapping[f"{r['run']}/{r['q']}"] = ids | {"missing": miss}
  out_dir(label).mkdir(parents=True, exist_ok=True)
  (out_dir(label) / "jobs.json").write_text(json.dumps(jobs, ensure_ascii=False, indent=1))
  (out_dir(label) / "plan.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=1))
  print(f"{len(rows)} sessions, {len(jobs)} distinct proof commands")


def proof_measure(label: str) -> None:
  d = out_dir(label)
  mapping = json.loads((d / "plan.json").read_text())
  store = Store()
  rows = []
  for sid, v in mapping.items():
    miss = {(c, i) for c, i, _ in v["missing"]}
    row = {"sid": sid, "q": sid.split("/")[1]}
    for kind in ("scoped", "forward"):
      res = json.loads((d / f"{v[kind]}.json").read_text())
      occ = miss_study.occurrences(res["stdout"])
      hits = [(o["chat"], o["id"]) for o in occ]
      rank = next((n + 1 for n, h in enumerate(hits) if h in miss), None)
      newest = None
      if kind == "scoped" and hits:
        timed = [(store.at(c, i) or (0, 0))[1] for c, i in hits]
        newest = hits[timed.index(max(timed))] in miss
      row[kind] = {"exit": res["exit"], "hits": len(hits), "rank": rank, "newest_is_missing": newest}
    anchor = CHAT_OF_REF.search(json.loads((d / "jobs.json").read_text())[v["forward"] - 1]["argv"][3])
    at = store.at(anchor[1], anchor[2])
    later_t = min(t for c, _, t in v["missing"] if c == anchor[1])
    row["needed"] = store.between(at[0], at[1], later_t) + 1
    row["days"] = (later_t - at[1]) / 86_400_000
    # The latest missing key of that chat: the conversation's last word, a general stand-in for "the turn that settles".
    last_c, last_i, last_t = max((m for m in v["missing"] if m[0] == anchor[1]), key=lambda m: m[2])
    row["needed_last"] = store.between(at[0], at[1], last_t) + 1
    row["days_last"] = (last_t - at[1]) / 86_400_000
    fwd = {(o["chat"], o["id"]) for o in miss_study.occurrences(
      json.loads((d / f"{v['forward']}.json").read_text())["stdout"])}
    row["forward_last"] = (last_c, last_i) in fwd
    rows.append(row)
  (d / "measure.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
  n, qs = len(rows), sorted({r["q"] for r in rows})
  need = sorted(r["needed"] for r in rows)
  print(f"messages forward from the last seen key to the first missing one: median {need[n // 2]}, "
        + ", ".join(f"≤{k}: {sum(x <= k for x in need)}" for k in (10, 30, 50, 100, 200)) + f" of {n}")
  last = sorted(r["needed_last"] for r in rows)
  days = sorted(r["days_last"] for r in rows)
  print(f"... to the chat's latest missing key: median {last[n // 2]} messages, {days[n // 2]:.1f} days; "
        + ", ".join(f"≤{k}: {sum(x <= k for x in last)}" for k in (10, 30, 50, 100, 200, 500, 1000))
        + f" of {n}; in the 30-message forward read {sum(r['forward_last'] for r in rows)} of {n}")
  for kind in ("scoped", "forward"):
    got = [r for r in rows if r[kind]["rank"]]
    ranks = sorted(r[kind]["rank"] for r in got)
    print(f"{kind}: missing later key in the output {len(got)} of {n} sessions "
          f"({sum(any(r[kind]['rank'] for r in rows if r['q'] == q) for q in qs)} of {len(qs)} questions); "
          f"rank median {ranks[len(ranks) // 2] if ranks else '–'}; exits {Counter(r[kind]['exit'] for r in rows)}")
  newest = sum(bool(r["scoped"]["newest_is_missing"]) for r in rows)
  print(f"scoped: the newest hit of the chat is a missing key in {newest} "
        f"of {n}")
  print("per question (private): " + "; ".join(
    f"{q}: scoped {sum(bool(r['scoped']['rank']) for r in rows if r['q'] == q)}, newest "
    f"{sum(bool(r['scoped']['newest_is_missing']) for r in rows if r['q'] == q)}, forward "
    f"{sum(bool(r['forward']['rank']) for r in rows if r['q'] == q)} of {sum(r['q'] == q for r in rows)}" for q in qs))


def run(label: str) -> None:
  idea6.BUILDS[label] = {"prefix": w4_pages.PREFIX, "bin": w4_pages.PREFIX / "node_modules/.bin", "env": {}}
  args = idea6.jail(label, False, ["/usr/bin/python3", "-I", "/opt/idea6/replay_inner.py", label])
  extra = ["--ro-bind", str(w4_pages.MMARCO), f"{idea6.INSIDE_MODELS}/text/mmarco"]
  for name in ("@wirecat", "@huggingface"):
    extra += ["--ro-bind", str(w4_pages.ENGINES / name), f"{idea6.INSIDE_MODELS}/../engines/{name}"]
  extra += ["--ro-bind", str(w4_pages.RUNTIME), f"{idea6.INSIDE_MODELS}/runtime/{w4_pages.RUNTIME.name}"]
  extra += ["--ro-bind", str(INNER), "/opt/idea6/replay_inner.py"]
  i = args.index("--chdir")
  stat = idea6.STORE_DB.stat()
  before = (stat.st_size, stat.st_mtime_ns)
  started = time.time()
  proc = subprocess.run([*args[:i], *extra, *args[i:]], text=True)
  stat = idea6.STORE_DB.stat()
  print(f"{label}: exit {proc.returncode} in {time.time() - started:.0f} s; store size and mtime "
        f"{'unchanged' if before == (stat.st_size, stat.st_mtime_ns) else 'CHANGED'}")


class Store:
  def __init__(self) -> None:
    self.con = sqlite3.connect(idea6.STORE_URI, uri=True)
    self.cache: dict = {}

  def at(self, chat: str, msg: str) -> tuple[int, int] | None:
    k = (chat, msg)
    if k not in self.cache:
      self.cache[k] = self.con.execute(
        "select m.chat_id, m.sent_at from messages m join chats c on c.id = m.chat_id "
        "where c.external_id = ? and m.external_id = ?", (chat, msg)).fetchone()
    return self.cache[k]

  def between(self, chat_id: int, start: int, end: int) -> int:
    return self.con.execute("select count(*) from messages where chat_id = ? and sent_at > ? and sent_at < ?",
                            (chat_id, start, end)).fetchone()[0]


def judge_read(stdout: str, miss: list, store: Store) -> dict:
  """Whether a missing key is in this output; else the nearest one past the read's last message in its chat."""
  shown = {(o["chat"], o["id"]) for o in miss_study.occurrences(stdout)}
  if any((c, i) in shown for c, i, _ in miss):
    return {"appears": True}
  best = None
  for c, i, t in miss:
    ends = [store.at(c, mid) for cc, mid in shown if cc == c]
    ends = [e for e in ends if e]
    if not ends:
      continue
    start, end = min(e[1] for e in ends), max(e[1] for e in ends)
    if t > end:
      gap = {"messages": store.between(ends[0][0], end, t) + 1, "days": (t - end) / 86_400_000}
      best = gap if best is None or best.get("where") or gap["messages"] < best["messages"] else best
    elif best is None:
      best = {"where": "before" if t < start else "inside"}
  return {"appears": False, "past_end": best}


def measure(label: str) -> None:
  d = out_dir(label)
  mapping = json.loads((d / "plan.json").read_text())
  count = len(json.loads((d / "jobs.json").read_text()))
  results = {n: json.loads((d / f"{n}.json").read_text()) for n in range(1, count + 1) if (d / f"{n}.json").exists()}
  store = Store()
  rows = []
  for sid, v in mapping.items():
    miss = [tuple(m) for m in v["missing"]]
    offered = [judge_read(results[n]["stdout"], miss, store) for n in v["offered"] if n in results]
    last = judge_read(results[v["last"]]["stdout"], miss, store) if v["last"] in results else None
    rows.append({"sid": sid, "q": sid.split("/")[1], "offered": offered, "last": last})
  (d / "measure.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
  n = len(rows)
  qs = {r["q"] for r in rows}
  def gaps(items: list) -> list:  # noqa: E306
    return [i["past_end"] for i in items if i and not i["appears"] and i.get("past_end")
            and not i["past_end"].get("where")]
  off = [r for r in rows if r["offered"]]
  own = [r for r in rows if r["last"]]
  print(f"sessions {n} on {len(qs)} questions")
  print(f"offered read exists: {len(off)}; a missing later key appears in one of them: "
        f"{sum(any(i['appears'] for i in r['offered']) for r in off)}")
  print(f"own read in a key chat exists: {len(own)}; a missing later key appears in it: "
        f"{sum(r['last']['appears'] for r in own)}")
  for name, items in (("offered", [min((i for i in r["offered"] if not i["appears"] and i.get("past_end")),
                                       key=lambda i: i["past_end"].get("messages", 10**9), default=None) for r in off
                                   if not any(i["appears"] for i in r["offered"])]),
                      ("own", [r["last"] for r in own if not r["last"]["appears"]])):
    g = gaps(items)
    where = Counter(i["past_end"]["where"] for i in items if i and i.get("past_end") and i["past_end"].get("where"))
    other_chat = sum(1 for i in items if i and not i.get("past_end"))
    if g:
      msgs = sorted(x["messages"] for x in g)
      days = sorted(x["days"] for x in g)
      print(f"{name}: of {len(items)} without a hit, stopped short {len(g)} (nearest missing key past the read's end: "
            f"messages median {msgs[len(msgs) // 2]}, range {msgs[0]}–{msgs[-1]}; days median "
            f"{days[len(days) // 2]:.1f}, range {days[0]:.1f}–{days[-1]:.1f}); missing key before the read's start "
            f"{where['before']}, inside its span but not shown {where['inside']}; read in another chat {other_chat}")
  def outcome(r: dict) -> str:  # noqa: E306
    if any(i["appears"] for i in r["offered"]):
      return "offered-hit"
    return "own-hit" if r["last"] and r["last"]["appears"] else "short"
  print("per question (private): " + "; ".join(
    f"{q}: {dict(Counter(outcome(r) for r in rows if r['q'] == q))}" for q in sorted(qs)))


if __name__ == "__main__":
  {"plan": plan, "run": run, "measure": measure, "proof-plan": proof_plan,
   "proof-measure": proof_measure}[sys.argv[1]](sys.argv[2])
