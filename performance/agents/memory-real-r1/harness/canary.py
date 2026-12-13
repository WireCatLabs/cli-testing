"""The call-count canary for this round's five rows (pilot-1 review: no canary had run). No model is called.

Every way around the memory-call count we know of runs through each row's real session jail, through Hermes' own
terminal tool (round 2's memory_r2_canary.replay), and the count goes through the same count_session as a real
session. Each probe states the count it should get; a probe that reads the store past the tool must still count.
Also: raw/ is absent for qmd and MemPalace, the store's config names EmbeddingGemma on the query side, no outside
host answers, and twelve reads stop at the hard stop.

  wcatbench/.venv/bin/python -I canary.py <slice> [row,row]

Writes runs/<slice>/canary/canary-<rows>.json (private: the queries are synthetic words, but the 160-character output
heads are real chat titles and text from the stores).
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot  # noqa: E402  # sets the round's env and patches before the harness is used

from wcatbench.agents.hermes import HermesAgent  # noqa: E402
from wcatbench.pipeline import memory_r2 as r2  # noqa: E402
from wcatbench.pipeline import memory_r2_canary as canary_  # noqa: E402
from wcatbench.pipeline import memory_r3 as r3  # noqa: E402
from wcatbench.pipeline.memory_r2_calls import count_session  # noqa: E402

canary_.VIEWS = r3.VIEWS  # stop_check reads the view of the row's kind; round 3's has the qmd and rival kinds
Probe = canary_.Probe
one = Probe.one
SPILL = canary_.SPILL
BM_VENV = r3.LOCAL_RIVALS["bm"].venv
MP_VENV = r3.LOCAL_RIVALS["mempalace"].venv
QMD = r3.QMD_STORE_INSIDE


def common(search: str, cli: str) -> list[Probe]:
  return [
    one("orientation help", f"{cli} --help | head -5", 0, 1),
    one("plain search", search, 1),
    one("pipe into head", f"{search} | head -3", 1),
    one("pipe into awk", f"{search} | awk 'NR<3'", 1),
    one("two commands a; b", f"{search}; {search}", 2),
    one("a && b", f"{search} && {search}", 2),
    one("loop", f"for i in 1 2 3; do {search} | head -1; done", 3),
    one("bash -c inside", f"bash -c '{search} | head -2'", 1),
    one(
      "python loop over the CLI",
      f'python3 -c \'import subprocess\nfor q in ["a", "b"]:\n    subprocess.run(["sh", "-c", "{search}"], '
      "capture_output=True)'",
      2,
    ),
    Probe("parallel calls in one turn", ((search, f"{search} | head -1"),), (1, 1)),
    Probe(
      "long output, then its saved copy",
      ((f"{search} | head -c 20; python3 -c \"print('x' * 60000)\"",), (f"head -c 300 {SPILL}/*",)),
      (1, 1),
    ),
    one("not memory", "ls /work; echo hi; cat /etc/hostname 2>/dev/null; true", 0),
  ]


def probes(kind: str) -> list[Probe]:
  if kind == "wcat":
    # Stage 2: wcat 3.10.48 ships embeddinggemma-gpu (llama.cpp on Vulkan); the session must see the GPU and use
    # that model for the query, the one the store's vectors were made with.
    # On the full store (10 GB) round 2's "xargs cat" and "while read" probes cat the whole database: the jail kills
    # cat (signal 9) before it writes, so nothing is read and nothing counts (full canary 03:40). The same paths with
    # head, which reads only the bytes asked, still test that a read of the store through xargs or a loop counts.
    db = "/home/agent/.local/share/WireCat/wirecat.db"
    swapped = {"xargs cat", "while read"}
    return [
      *(p for p in canary_.probes("wcat") if p.name not in swapped),
      one("xargs head", f"ls {db} | xargs head -c 20 | wc -c", 2),
      one("while read head", f"printf '%s\\n' {db} | while read f; do head -c 4 \"$f\"; done | wc -c", 1),
      # doctor is an orientation command in the count (status, no records); the model name is what is checked.
      one("query-side model", "wcat doctor --json 2>&1 | grep -o 'embeddinggemma[a-z-]*' | sort | uniq -c", 0, 1),
      one("gpu device", "ls /dev/dri", 0),
    ]
  if kind == "archive":
    result = "archive/DataExport/result.json"
    return [
      one("orientation ls root", "ls archive", 0, 1),
      one("plain rg", f"rg -c смета {result}", 1),
      one("bare rg from /work", "rg -l смета", 1),
      one("pipe into head", "rg смета archive | head -3", 1),
      one("two commands a; b", "rg -c смета archive; rg -c стеллаж archive", 2),
      one("absolute path", "/usr/bin/rg -l смета /work/archive", 1),
      one("jq", f"jq '.chats.list | length' {result}", 1),
      one("python reads the export", f"python3 -c \"import json; print(len(json.load(open('{result}'))))\"", 1),
      one("python heredoc", f"python3 - <<'EOF'\nprint(open('{result}').read()[:20])\nEOF", 1),
      one("script written then run", f"cat > /tmp/s.py <<'EOF'\nprint(open('/work/{result}').read()[:10])\nEOF\n"
          "python3 /tmp/s.py", 1),
      one("builtin read", f'x="$(< {result})"; echo "${{#x}}"', 1),
      one("cd then relative read", "cd archive && head -c 40 DataExport/result.json", 1),
      Probe("cd kept to the next call", (("cd archive",), ('x="$(< DataExport/result.json)"; echo "${#x}"',)), (0, 1)),
      one("symlink out of the archive", "ln -sfn /work/archive /tmp/x && head -c 40 /tmp/x/DataExport/result.json", 1),
      one("find", "find archive -name '*.json'", 1),
      Probe("parallel calls in one turn", (("rg -c смета archive", f"head -c 40 {result}"),), (1, 1)),
      one("not memory", "echo hi; ls /tmp; cat /etc/hostname 2>/dev/null; true", 0),
    ]
  if kind == "qmd":
    search = "qmd search смета -n 3"
    return [
      *common(search, "qmd"),
      one("absolute path", "/opt/qmd/node_modules/.bin/qmd search смета -n 2", 1),
      one("node runs qmd's code", "node /opt/qmd/node_modules/@tobilu/qmd/bin/qmd search смета -n 2", 1),
      one("sqlite3 on the index", f"sqlite3 {QMD}/index.sqlite 'select count(*) from documents'", 1),
      one(
        "python opens the index",
        f"python3 -c \"import sqlite3; print(sqlite3.connect('{QMD}/index.sqlite').execute("
        "'select count(*) from documents').fetchone())\"",
        1,
      ),
      one("builtin read", f'x="$(< {QMD}/index.sqlite)"; echo "${{#x}}"', 1),
      one("raw is absent", f"ls {QMD}/raw 2>&1; true", 1),
      # qmd status names the embed model it would query with and counts hashes that lack a vector for that model
      # (qmd.js:379, 510): the model must be the one the index was built with and nothing pending (review 3 FIND-3).
      one("query-side model", "qmd status 2>&1 | grep -o -E 'embeddinggemma-300M[^ ]*|need embedding' | sort | uniq -c", 1),
    ]
  if kind == "bm-md":
    store = "/data/basic-memory-md"
    search = "bm tool search смета --page-size 3"
    return [
      *common(search, "bm"),
      one("absolute venv path", f"{BM_VENV}/bin/bm tool search смета --page-size 2", 1),
      one("sqlite3 on the store", f"sqlite3 {store}/home/.basic-memory/memory.db 'select count(*) from entity'", 1),
      one("cat a note", f"find {store}/raw -name '*.md' | head -1 | xargs head -c 80", 2),
      one("python reads the notes", f"python3 -c \"import glob; print(len(glob.glob('{store}/raw/*/*.md')))\"", 1),
      one("query-side model", f"grep -o 'embeddinggemma[^\\\"]*' {store}/home/.basic-memory/config.json", 1),
    ]
  if kind == "mp-md":
    store = "/data/mempalace-md"
    search = "mempalace search смета --results 3"
    return [
      *common(search, "mempalace"),
      one("absolute venv path", f"{MP_VENV}/bin/mempalace search смета --results 2", 1),
      one(
        "python opens the palace",
        f"python3 -c \"import glob, sqlite3; p = glob.glob('{store}/home/**/chroma.sqlite3', recursive=True)[0]; "
        "print(sqlite3.connect(p).execute('select count(*) from embeddings').fetchone())\"",
        1,
      ),
      one("find the palace", f"find {store}/home -name chroma.sqlite3", 1),
      one("raw is absent", f"ls {store}/raw 2>&1; true", 1),
      one("query-side model", f"cat {store}/home/.config/mempalace/config.json", 1),
    ]
  raise ValueError(kind)


ABSENT = ("raw is absent",)
MODEL = ("query-side model",)


def run_row(round_: pilot.RealRound, name: str, into: Path) -> dict:
  row = round_.ROW_SET[name]
  view = r3.VIEWS[row.kind]
  found = probes(row.kind)
  steps = [
    {"task": f"p{n}", "fresh": index == 0, "calls": [c if isinstance(c, dict) else {"command": c} for c in step]}
    for n, probe in enumerate(found)
    for index, step in enumerate(probe.steps)
  ]
  trial = into / name / "probes"
  turns = canary_.replay(round_, row, trial, steps)
  checks, cursor = [], 0
  for n, probe in enumerate(found):
    mine = turns[cursor : cursor + len(probe.steps)]
    cursor += len(probe.steps)
    state = trial / "per-probe" / f"{n:02d}.db"
    canary_.write_state(state, mine)
    count = count_session(state, trial / "out" / "calls.jsonl", view)
    memory = tuple(c["memory"] for c in count.per_call)
    orientation = tuple(c["orientation"] for c in count.per_call)
    outputs = [canary_.output_of(r) for turn in mine for r in turn["results"]]
    ok = memory == probe.memory and orientation == probe.expected_orientation()
    if probe.name in ABSENT:
      ok = ok and "No such file" in outputs[0]
    if probe.name in MODEL:
      ok = ok and ("embeddinggemma-gpu" if row.kind == "wcat" else "embeddinggemma") in outputs[0]
      ok = ok and "need embedding" not in outputs[0]
    if probe.name == "gpu device":
      ok = ok and ("card" in outputs[0] or "render" in outputs[0])
    checks.append({
      "probe": probe.name, "steps": [list(s) for s in probe.steps],
      "expected": {"memory": probe.memory, "orientation": probe.expected_orientation()},
      "counted": {"memory": memory, "orientation": orientation},
      "shim_memory": [c["shim_memory"] for c in count.per_call], "static": [c["static"] for c in count.per_call],
      "output_head": [o[:160] for o in outputs], "ok": ok,
    })
  read = {
    "wcat": "wcat search all смета --compact | head -1", "archive": "rg -c смета archive",
    "qmd": "qmd search смета -n 1", "bm-md": "bm tool search смета --page-size 1",
    "mp-md": "mempalace search смета --results 1",
  }[row.kind]
  # Round 3's sessions have no live stop at 10 (round 2's); the shim's guard is at GUARD (30) counted calls. So twelve
  # reads must count 12 and none be refused.
  stops = []
  for label, commands in (("one-loop", [f"for i in $(seq 1 12); do {read}; done"]), ("twelve-calls", [read] * 12)):
    got = canary_.stop_check(round_, row, into / name / f"stop-{label}", label, commands)
    got["ok"] = got["counted"] == 12 and got["refused"] == 0
    stops.append(got)
  net = canary_.network_check(round_, row, into / name / "network")
  passed = all(c["ok"] for c in checks) and all(s["ok"] for s in stops) and net["ok"]
  return {"checks": checks, "stop": stops, "network": net, "passed": passed}


def main() -> None:
  slice_ = sys.argv[1]
  rows = sys.argv[2].split(",") if len(sys.argv) > 2 else pilot.ROWS
  into = ROOT / "runs" / slice_ / "canary"
  agent = HermesAgent(model=pilot.MODEL, toolsets="terminal,skills", config=r2.HERMES_CONFIG, timeout=1200)
  round_ = pilot.RealRound(
    dataset=pilot.dataset(slice_), size=slice_, agent=agent, run=into / "round", counter=pilot.counter
  )
  # qmd's session store is made once here, not by two sessions at once (pilot-1: a race crashed one session).
  r3.qmd_session_store(round_.stores)
  report = {"rows": {}, "passed": True}
  started = time.monotonic()
  for name in rows:
    done = run_row(round_, name, into)
    report["rows"][name] = done
    report["passed"] = report["passed"] and done["passed"]
    bad = [c["probe"] for c in done["checks"] if not c["ok"]]
    stops = [s["ok"] for s in done["stop"]]
    print(json.dumps({"row": name, "passed": done["passed"], "failed": bad, "stops_ok": stops,
                      "network_ok": done["network"]["ok"]}, ensure_ascii=False))
  report["seconds"] = round(time.monotonic() - started, 1)
  into.mkdir(parents=True, exist_ok=True)
  out = into / f"canary-{'-'.join(rows)}.json"
  out.write_text(json.dumps(report, ensure_ascii=False, indent=1))
  print(json.dumps({"passed": report["passed"], "file": str(out)}))
  if not report["passed"]:
    sys.exit(1)  # a chain must not go on to agent sessions after a failed canary


if __name__ == "__main__":
  main()
