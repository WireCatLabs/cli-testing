"""FIND-1 check: the wcat-b `search all` calls whose page held only people, rerun read-only with --json on the real
store, under wcat 3.10.48 (as run) and the current release. Local only, no model calls, no network in the jail.

  python3 -I find1_measure.py extract
  python3 -I find1_measure.py run old|new
  python3 -I find1_measure.py summary

Every file it writes stays under OUT (private). The store is seen through a throwaway overlay, as in the run.
"""
import gzip
import json
import os
import re
import shlex
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
TRIALS = ROOT / "runs/full/full-run/trials/wcat-b"
OUT = ROOT / "reviews/find1"
QUERIES = OUT / "queries.json"
INNER = Path(__file__).resolve().parent / "find1" / "inner.py"
STORE_HOME = ROOT / "stores/full/wcat-gpu/store/home"
AGENT_HOME = ROOT / "stores/full/wcat-gpu/homes/wcat-b"
NODE = Path(os.environ["WCAT_NODE"])
LAUNCHER = ROOT / "tools/launcher"
VERSIONS = {
  "old": {"prefix": ROOT / "tools/wcat-full", "bin": ROOT / "tools/wcat-full-bin"},
  "new": {"prefix": Path(os.environ["WCAT_REAL_R1_SCRATCH"]) / "find1-wcat-3.12.4", "bin": None},
}
INSIDE_HOME = "/home/agent"
SYSTEM_RO = ("/usr", "/etc/ssl", "/etc/ca-certificates", "/etc/hosts", "/etc/nsswitch.conf", "/etc/passwd",
             "/etc/group")
GPU = ("/dev/dri",)
GPU_INFO = ("/sys/dev/char", "/sys/devices")


def calls(db: Path):
  con = sqlite3.connect(db)
  pend = []
  for role, tc, content in con.execute("select role, tool_calls, content from messages order by id"):
    if role == "assistant" and tc:
      pend += json.loads(tc)
    elif role == "tool":
      call = pend.pop(0) if pend else {}
      try:
        cmd = json.loads(call["function"]["arguments"]).get("command", "")
      except Exception:
        cmd = ""
      try:
        out = json.loads(content).get("output", "")
      except Exception:
        out = content or ""
      yield cmd or "", out
  con.close()


def extract() -> None:
  OUT.mkdir(mode=0o700, exist_ok=True)
  tmp = OUT / "tx"
  tmp.mkdir(mode=0o700, exist_ok=True)
  found = []
  try:
    for trial in sorted(TRIALS.iterdir()):
      gz = trial / "transcript.db.gz"
      if "." in trial.name or not gz.exists():
        continue
      db = tmp / f"{trial.name}.db"
      with gzip.open(gz) as src, db.open("wb") as dst:
        shutil.copyfileobj(src, dst)
      per_call = json.loads((trial / "result.json").read_text())["per_call"]
      for n, ((cmd, out), pc) in enumerate(zip(calls(db), per_call), 1):
        if "wcat search all" in cmd and out.startswith("# kind: person"):
          argv = shlex.split(cmd)
          i = argv.index("all")
          query = argv[i + 1]
          extra = [a for a in argv[i + 2:] if a not in ("--compact", "--json")]
          found.append({"idx": len(found) + 1, "qid": trial.name, "call": n, "query": query, "extra": extra,
                        "words": len(query.split()), "seconds_in_run": pc["seconds"]})
      db.unlink()
  finally:
    shutil.rmtree(tmp, ignore_errors=True)
  QUERIES.write_text(json.dumps(found, ensure_ascii=False, indent=1))
  QUERIES.chmod(0o600)
  print(f"{len(found)} calls → {QUERIES}")


def jail(label: str) -> list[str]:
  v = VERSIONS[label]
  args = ["bwrap", "--die-with-parent", "--new-session", "--unshare-all"]
  for p in SYSTEM_RO:
    if Path(p).exists():
      args += ["--ro-bind", p, p]
  for target, link in (("usr/bin", "/bin"), ("usr/lib", "/lib"), ("usr/lib64", "/lib64")):
    args += ["--symlink", target, link]
  args += ["--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--dir", INSIDE_HOME]
  for d in GPU:
    args += ["--dev-bind-try", d, d]
  for p in GPU_INFO:
    args += ["--ro-bind-try", p, p]
  args += ["--overlay-src", str(AGENT_HOME), "--tmp-overlay", INSIDE_HOME]
  args += ["--overlay-src", str(STORE_HOME / ".local/share/WireCat"), "--tmp-overlay",
           f"{INSIDE_HOME}/.local/share/WireCat"]
  args += ["--ro-bind", str(v["prefix"]), "/opt/wcat"]
  if v["bin"]:
    args += ["--ro-bind", str(v["bin"]), "/opt/wcat/node_modules/.bin"]
  args += ["--ro-bind", str(NODE), "/opt/node/bin/node", "--ro-bind", str(LAUNCHER), "/opt/wcat-bin"]
  args += ["--bind", str(OUT), "/out", "--clearenv"]
  env = {
    "PATH": "/opt/node/bin:/opt/wcat-bin:/opt/wcat/node_modules/.bin:/usr/bin:/bin",
    "HOME": INSIDE_HOME, "TMPDIR": "/tmp", "LANG": "C.UTF-8", "TZ": "Europe/London",
    "DBUS_SESSION_BUS_ADDRESS": "disabled:",
    "XDG_CONFIG_HOME": f"{INSIDE_HOME}/.config", "XDG_STATE_HOME": f"{INSIDE_HOME}/.local/state",
    "XDG_DATA_HOME": f"{INSIDE_HOME}/.local/share", "XDG_CACHE_HOME": f"{INSIDE_HOME}/.cache",
  }
  for k, val in env.items():
    args += ["--setenv", k, val]
  return [*args, "--chdir", INSIDE_HOME, "--", "/usr/bin/python3", "-I", "/out/inner.py", label]


def run(label: str) -> None:
  (OUT / label).mkdir(mode=0o700, exist_ok=True)
  started = time.time()
  proc = subprocess.run(jail(label), capture_output=True, text=True)
  print(f"{label}: exit {proc.returncode} in {time.time() - started:.0f} s")
  print(proc.stdout[-2000:])
  if proc.returncode:
    print(proc.stderr[-2000:])


def summary() -> None:
  queries = json.loads(QUERIES.read_text())
  rows = []
  for q in queries:
    row = {"idx": q["idx"], "qid": q["qid"], "call": q["call"], "words": q["words"], "run_s": q["seconds_in_run"]}
    for label in VERSIONS:
      f = OUT / label / f"{q['idx']}.json"
      if not f.exists():
        continue
      r = json.loads(f.read_text())
      cell = {"s": r["seconds"], "exit": r["exit"], "load": r["load"]}
      try:
        d = json.loads(r["stdout"])
      except Exception:
        cell["parse"] = "failed"
        row[label] = cell
        continue
      items = d.get("items") or []
      kinds = [i.get("kind") for i in items]
      cell["kinds_all"] = {k: kinds.count(k) for k in sorted(set(kinds), key=str)}
      cell["first10_person_only"] = bool(kinds) and all(k == "person" for k in kinds[:10])
      cell["messages_in_first10"] = sum(k == "message" for k in kinds[:10])
      fb = [tuple(i.get("found_by") or ()) for i in items if i.get("kind") == "message"]
      cell["message_found_by"] = {"+".join(k): fb.count(k) for k in set(fb)}
      meta = d.get("meta") or {}
      cell["duration_ms"] = meta.get("duration_ms")
      cell["complete"] = meta.get("complete")
      cell["missing"] = [{"field": m.get("field"), "why": re.sub(r"\d{3,}", "N", str(m.get("why")))[:160]}
                         for m in (d.get("missing") or [])]
      cell["issues"] = meta.get("issues")
      row[label] = cell
    rows.append(row)
  (OUT / "summary.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
  (OUT / "summary.json").chmod(0o600)
  for label in VERSIONS:
    cells = [r[label] for r in rows if label in r and "kinds_all" in r[label]]
    if not cells:
      continue
    secs = sorted(c["s"] for c in cells)
    lane_missing = sum(any(i.get("code") == "timeout" and i.get("source") == "messages" for i in (c["issues"] or []))
                       or any(m["why"].startswith("messages not searched") for m in c["missing"]) for c in cells)
    print(label, "n", len(cells), "person-only first 10:", sum(c["first10_person_only"] for c in cells),
          "| with any message:", sum(c["kinds_all"].get("message", 0) > 0 for c in cells),
          "| complete false:", sum(c["complete"] is False for c in cells),
          "| messages lane not searched:", lane_missing,
          "| median s", secs[len(secs) // 2], "max s", secs[-1],
          "| exit!=0:", sum(c["exit"] != 0 for c in cells))


if __name__ == "__main__":
  cmd = sys.argv[1]
  if cmd == "extract":
    extract()
  elif cmd == "run":
    run(sys.argv[2])
  elif cmd == "summary":
    summary()
