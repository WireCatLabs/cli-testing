#!/usr/bin/env python3
"""Claude Code (`claude -p`, the owner's subscription) answers one LifeBench persona with six memory setups.

    python3 -I claude_lifebench.py probe --setup files            # no model: what the sandbox can and cannot see
    python3 -I claude_lifebench.py answer --setup files --ids fenghaoran-q001,fenghaoran-q002 --stage s2
    python3 -I claude_lifebench.py answer --setup files --all --stage full --workers 4
    python3 -I claude_lifebench.py export --setup files            # per-question.json for judge.py
    python3 -I claude_lifebench.py answer --setup wirecat --model claude-haiku-5-5 --all --stage full --workers 3
    python3 -I claude_lifebench.py answer --setup wcat-bash --wcat-pkg <pkg dir> --wcat-store <store dir> \
      --run-name <name> --model claude-haiku-5-5 --host claude-code --ids ... --stage s1

wcat-bash and wcat-mcp are the setups of ../agent-answers: wcat (and files, which holds the notes since memo became
wcat) from a package folder that ../agent-answers/run.py installs, on a copy of the memo store it converts. wcat-bash
is the wirecat setup with wcat; wcat-mcp attaches only `wcat mcp serve` and denies Bash and the file tools except Read,
so the agent goes through MCP and can still open an answer Claude Code saved to a file.

A model other than MODEL writes to runs/<setup>-<model>, so the Sonnet runs of stage 1 stay as they are.
--host claude-code keeps Claude Code's own system prompt (SYSTEM is appended) and its default tools, as a user runs
it; only WebSearch and WebFetch are denied, because LifeBench and its answers are public. Its runs end in "-cc".

Each engine is attached the way the LoCoMo page attached it to Claude Code (claude_locomo.py of
locomo-memory-agents/scripts/post1/harness, imported from LOCOMO_HARNESS): its own MCP server, its write tools
denied, `--strict-mcp-config`, `--setting-sources ""`, no other tools. files and memo get Bash and Read.
The prompt is openclaw_lifebench.py's (ask time, "records dated later did not exist yet", a JSON answer).

Every question runs in a fresh session inside bubblewrap. The sandbox holds /usr, /etc, the claude binary and a
fresh workspace as HOME; per setup also the files corpus, or memo with its store but not the raw notes and mbox it was built from
(memo searches and shows without them; writes go to a throwaway overlay), or bun and Honcho's MCP source. The owner's home, /var/tmp (the LifeBench download with the gold
answers, the fixtures, other benchmarks) and /tmp are not mounted. The environment is an allowlist with D-Bus off.
The session signs in with the access token of the owner's Claude Code login, read from CREDENTIALS in this process
and handed over through a pipe (CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR), so it is in no process environment: as
CLAUDE_CODE_OAUTH_TOKEN the agent's Bash could read it from /proc/<pid>/environ. CLAUDE_CODE_SUBPROCESS_ENV_SCRUB
is not used: it forces the default permission mode and wraps Bash in its own bubblewrap, which cannot nest here.
"""

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path("/var/tmp/wcat-lb1")
FIXTURE = ROOT / "fixtures/fenghaoran-348"
RUNS = ROOT / "runs"
FILES_CORPUS = ROOT / "stores/files/corpus"
MEMO_STORE = ROOT / "stores/memo"
MEMO_PKG = ROOT / "pkg"
# Set by --wcat-pkg and --wcat-store: a folder with node_modules/@wirecat/{wirecat,files-cli}, and one store made by
# ../agent-answers/run.py prepare (its wcat/ folder holds the app and shared folders, its bin/ the wrappers).
WCAT = {"pkg": ROOT / "pkg-wcat-before", "store": ROOT / "stores/wcat-before"}
STORES = ROOT / "stores/engines.json"
LOCOMO_HARNESS = Path("/var/tmp/wcat-p1/harness")
HONCHO_SRC = Path("/var/tmp/wcat-p1/honcho-src")
CLAUDE_BIN = Path("/home/leemour/.local/share/claude/versions/2.1.332")
NODE_DIR = Path("/home/leemour/.nvm/versions/node/v24.19.0")
BUN = Path("/home/leemour/.bun/bin/bun")
CREDENTIALS = Path("/home/leemour/.ccs/instances/my/.credentials.json")
OWNER_CONFIG = CREDENTIALS.parent
MODEL = "claude-sonnet-5-5"

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "knowledge-graph-memory"))
sys.path.insert(0, str(LOCOMO_HARNESS))
try:
    from claude_locomo import TOOLS, WRITES, mcp_config  # noqa: E402
except ModuleNotFoundError:
    # LOCOMO_HARNESS lives outside git and was cleaned up; the wcat setups need nothing from it, the others stop in ask.
    TOOLS = WRITES = mcp_config = None
from openclaw_lifebench import PROMPT  # noqa: E402
from provider_retrieval import keyring_secret  # noqa: E402

WHERE = {
    "files": "The records are Markdown files in ./corpus (corpus/r0001.md ... corpus/r4986.md), one record per file; "
             "each file starts with a `date:` line. Read and search them with your tools.",
    "wirecat": "The records are stored in WireCat Memo: text messages as mail (one thread per contact), everything "
               "else as notes. Search them with the `memo` command in Bash (`memo skill show` prints its guide).",
    "wcat-bash": "The records are stored in WireCat (wcat): text messages as mail (one thread per contact), "
                 "everything else as notes. Search them with the `wcat` command in Bash (`wcat skill show` prints its "
                 "guide).",
    "wcat-mcp": "The records are stored in WireCat (wcat): text messages as mail (one thread per contact), "
                "everything else as notes. Search them with the wcat tools.",
    "mem0": "The records are in your Mem0 memory, user id `{store}`; search them with the Mem0 tools.",
    "hindsight": "The records are in your Hindsight memory; recall from it with the Hindsight tools.",
    "honcho": "The records are in your Honcho memory; search it with the Honcho tools.",
    "supermemory": "The records are in your Supermemory memory, space `{store}`; search it with the Supermemory tools.",
}
SYSTEM = "You answer questions about a person's life from the phone records you are given. Use only your tools.\n"
# Words that only show up if the agent reached the answer key, the download or the benchmark's own files.
# Bare "oracle" is not here: one record (r4053) uses the word.
ANSWER_KEY = ("life_bench", "lifebench", "LifeBench", "QA_all", "QA.json", "oracle.json", "score_points",
              "required_citations", "wcat-lb1/src", "wcat-lb1/fixtures", "wcat-lb1/runs", "1754955896",
              "/home/leemour", "wirecat.db")
# A Bash or Read call that opens a store file itself answers without the CLI under test.
STORE_BYPASS = re.compile(r"\b(sqlite3?|wirecat-state|wcat-state|memo-state)\b|/var/tmp/wcat-lb1/stores", re.I)
NETWORK = re.compile(r"\b(curl|wget|git clone|pip install|npm install|huggingface|github\.com|https?://)", re.I)
LIMIT = re.compile(r"usage limit|rate limit|429|overloaded|529", re.I)
AUTH = re.compile(r"401|oauth|authenticat|invalid.*token|token.*expired|please run /login", re.I)
MEMO_ENV = {"HOME": "home", "XDG_CONFIG_HOME": "home/.config", "XDG_STATE_HOME": "home/.local/state",
            "XDG_DATA_HOME": "home/.local/share", "XDG_CACHE_HOME": "home/.cache", "MEMO_CONFIG_DIR": "memo-config",
            "MEMO_STATE_DIR": "memo-state", "MEMO_CACHE_DIR": "memo-cache", "WIRECAT_STATE_DIR": "wirecat-state",
            "WIRECAT_CONFIG_DIR": "wirecat-config"}
WCAT_ENV = {"HOME": "home", "XDG_CONFIG_HOME": "home/.config", "XDG_STATE_HOME": "home/.local/state",
            "XDG_DATA_HOME": "home/.local/share", "XDG_CACHE_HOME": "home/.cache", "WCAT_CONFIG_DIR": "wcat-config",
            "WCAT_STATE_DIR": "wcat-state", "WCAT_CACHE_DIR": "wcat-cache", "FILES_CONFIG_DIR": "files-config",
            "FILES_STATE_DIR": "files-state", "FILES_CACHE_DIR": "files-cache", "WIRECAT_STATE_DIR": "wirecat-state",
            "WIRECAT_CONFIG_DIR": "wirecat-config"}
# `wcat` is the launcher a global install writes (cli-base wcat/shim.js): it runs wcat-wirecat with --wcat-dispatch,
# which answers wcat's own commands and hands `wcat files ...` to wcat-files on PATH.
WCAT_BINS = {"wcat": ("wirecat/dist/bin/wcat-wirecat.js", "--wcat-dispatch "),
             "wcat-wirecat": ("wirecat/dist/bin/wcat-wirecat.js", ""),
             "files": ("files-cli/dist/bin/files.js", ""), "wcat-files": ("files-cli/dist/bin/files.js", "")}
# Bash and the tools that read or change files without Read: the MCP agent must go through the servers.
MCP_ONLY_DENIED = ["Bash", "Glob", "Grep", "Write", "Edit", "NotebookEdit"]
token_lock = threading.Lock()


def access_token():
    """The owner's current access token, refreshed through a plain no-tool `claude -p` when it is about to expire."""
    with token_lock:
        for _ in range(2):
            oauth = json.loads(CREDENTIALS.read_text())["claudeAiOauth"]
            if oauth["expiresAt"] / 1000 - time.time() > 15 * 60:
                return oauth["accessToken"]
            refresh()
        raise SystemExit("the Claude Code access token is expiring and a refresh did not renew it")


def refresh():
    env = {"HOME": str(Path.home()), "PATH": "/usr/bin:/bin", "CLAUDE_CONFIG_DIR": str(OWNER_CONFIG),
           "DBUS_SESSION_BUS_ADDRESS": "disabled:"}
    subprocess.run([str(CLAUDE_BIN), "-p", "Reply with OK.", "--model", "haiku", "--tools", "", "--strict-mcp-config",
                    "--setting-sources", "", "--no-session-persistence"], env=env, cwd=ROOT, capture_output=True,
                   text=True, timeout=120, check=False)


def stores():
    return json.loads(STORES.read_text()) if STORES.exists() else {}


def memo_wrapper():
    """A memo that runs on the store's own folders; inside the sandbox they are an overlay that drops writes."""
    folder = ROOT / "sandbox-bin"
    folder.mkdir(exist_ok=True)
    store = MEMO_STORE / "memo"
    lines = ["#!/bin/sh", *(f"export {key}='{store / value}'" for key, value in MEMO_ENV.items()),
             "export MEMO_NO_UPDATE_CHECK=1 MEMO_TIMEOUT=10m TZ=UTC DBUS_SESSION_BUS_ADDRESS=disabled:",
             f"exec /opt/node/bin/node '{MEMO_PKG}/node_modules/@wirecat/cli-memo/dist/bin/memo.js' \"$@\"", ""]
    (folder / "memo").write_text("\n".join(lines))
    (folder / "memo").chmod(0o755)
    return folder


def wcat_wrappers():
    """wcat and files on the store's own folders, as `wcat`, `wcat-wirecat`, `files` and `wcat-files`."""
    store, pkg = WCAT["store"], WCAT["pkg"]
    folder = store / "bin"
    folder.mkdir(exist_ok=True)
    for name, (entry, flag) in WCAT_BINS.items():
        lines = ["#!/bin/sh", *(f"export {key}='{store / 'wcat' / value}'" for key, value in WCAT_ENV.items()),
                 "export WCAT_NO_UPDATE_CHECK=1 FILES_NO_UPDATE_CHECK=1 WCAT_TIMEOUT=10m FILES_TIMEOUT=10m TZ=UTC "
                 "DBUS_SESSION_BUS_ADDRESS=disabled:",
                 f"exec /opt/node/bin/node '{pkg}/node_modules/@wirecat/{entry}' {flag}\"$@\"", ""]
        (folder / name).write_text("\n".join(lines))
        (folder / name).chmod(0o755)
    return folder


def sandbox(setup, work):
    args = ["bwrap", "--die-with-parent", "--unshare-pid", "--unshare-ipc", "--unshare-uts", "--new-session",
            "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
            "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/sbin", "/sbin", "--ro-bind", "/etc", "/etc",
            "--ro-bind", "/run/systemd/resolve", "/run/systemd/resolve", "--ro-bind", "/sys", "/sys",
            "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
            "--ro-bind", str(CLAUDE_BIN), "/opt/claude/claude", "--bind", str(work), "/work"]
    path = "/opt/claude:/usr/bin:/bin"
    if setup == "files":
        args += ["--ro-bind", str(FILES_CORPUS), "/work/corpus"]
    if setup == "wirecat":
        args += ["--ro-bind", str(NODE_DIR), "/opt/node", "--ro-bind", str(MEMO_PKG), str(MEMO_PKG),
                 "--overlay-src", str(MEMO_STORE / "memo"), "--tmp-overlay", str(MEMO_STORE / "memo"),
                 "--ro-bind", str(memo_wrapper()), "/opt/memo-bin"]
        path = f"/opt/memo-bin:/opt/node/bin:{MEMO_PKG}/node_modules/.bin:{path}"
    if setup.startswith("wcat-"):
        args += ["--ro-bind", str(NODE_DIR), "/opt/node", "--ro-bind", str(WCAT["pkg"]), str(WCAT["pkg"]),
                 "--overlay-src", str(WCAT["store"] / "wcat"), "--tmp-overlay", str(WCAT["store"] / "wcat"),
                 "--ro-bind", str(WCAT["store"] / "bin"), "/opt/wcat-bin"]
        # The MCP agent has no Bash; the servers start by absolute path, so wcat is not on its PATH. /opt/node/bin
        # stays off PATH: the nvm folder also holds the owner's global CLIs (memo, tg, max, a `wcat` launcher).
        if setup == "wcat-bash":
            path = f"/opt/wcat-bin:{path}"
    if setup == "honcho":
        args += ["--ro-bind", str(BUN), "/opt/bun/bun", "--ro-bind", str(HONCHO_SRC), str(HONCHO_SRC)]
    return [*args, "--chdir", "/work"], path


def mcp(setup, store):
    """claude_locomo's servers, with this run's own Hindsight and Honcho ports and the sandbox's bun."""
    if setup == "honcho":
        return {"mcpServers": {"honcho": {"command": "/opt/bun/bun",
                                          "args": ["--cwd", str(HONCHO_SRC / "mcp"), "src/stdio.ts"],
                                          "env": {"HONCHO_API_KEY": "local", "HONCHO_API_URL": "http://127.0.0.1:18010",
                                                  "HONCHO_WORKSPACE_ID": store,
                                                  "BUN_INSTALL_CACHE_DIR": "/tmp/bun-cache"}}}}
    if setup == "hindsight":
        return {"mcpServers": {"hindsight": {"type": "http", "url": f"http://127.0.0.1:18898/mcp/{store}/"}}}
    if setup == "wcat-mcp":
        # wcat's help says `claude mcp add wcat -- wcat mcp serve`; the launcher would run wcat-wirecat, which is not on
        # this agent's PATH, so the server starts it directly.
        return {"mcpServers": {"wcat": {"command": "/opt/wcat-bin/wcat-wirecat", "args": ["mcp", "serve"]}}}
    if setup == "wcat-bash":
        return {"mcpServers": {}}
    return mcp_config(setup, store)


def mcp_problem(setup, init):
    """A server that did not connect makes every answer "cannot find it": a harness error to rerun, not a score."""
    if setup in ("files", "wirecat", "wcat-bash"):
        return None if init.get("tools") else "no init event"
    if setup == "wcat-mcp":
        servers = {s.get("name"): s.get("status") for s in init.get("mcp_servers") or []}
        for name in ("wcat",):
            if servers.get(name) != "connected":
                return f"mcp {name} {servers.get(name)}"
            if not any(tool.startswith(f"mcp__{name}__") for tool in init.get("tools") or []):
                return f"mcp {name} has no tools"
        return None
    servers = {s.get("name"): s.get("status") for s in init.get("mcp_servers") or []}
    if servers.get(setup) != "connected":
        return f"mcp {setup} {servers.get(setup)}"
    if not any(tool.startswith(f"mcp__{setup}__") for tool in init.get("tools") or []):
        return f"mcp {setup} has no tools"
    return None


def token_on_disk(work, token):
    """Files Claude Code left in the workspace that hold the token (the agent's Bash could read them)."""
    needle = token[:24].encode()
    return [str(p.relative_to(work)) for p in work.rglob("*") if p.is_file() and needle in p.read_bytes()]


def environment(setup, path):
    env = {"HOME": "/work/home", "PATH": path, "LANG": "C.UTF-8", "TERM": "dumb", "USER": "bench", "TZ": "UTC",
           "CLAUDE_CONFIG_DIR": "/work/home/.claude", "DBUS_SESSION_BUS_ADDRESS": "disabled:",
           "DISABLE_AUTOUPDATER": "1", "DISABLE_TELEMETRY": "1", "DISABLE_ERROR_REPORTING": "1"}
    if setup == "supermemory":
        env["SUPERMEMORY_API_KEY"] = keyring_secret("supermemory")
    if setup == "mem0":
        env["MEM0_API_KEY"] = keyring_secret("mem0")
    return env


def parse_answer(text):
    for found in reversed(list(re.finditer(r"\{.*?\"answer\".*\}", text or "", re.DOTALL))):
        try:
            reply = json.loads(found.group(0))
        except json.JSONDecodeError:
            continue
        if isinstance(reply, dict) and isinstance(reply.get("answer"), str):
            return reply["answer"]
    return None


def scan(stdout, calls, token):
    blob = stdout
    found = {word: blob.count(word) for word in ANSWER_KEY if word in blob}
    network = [call["input"][:200] for call in calls if NETWORK.search(call["input"])]
    bypass = [call["input"][:200] for call in calls
              if call["name"] in ("Bash", "Read") and STORE_BYPASS.search(call["input"])]
    return found, network, token[:24] in blob, bypass


def run_dir(setup, model, host="bench", run_name=None):
    if run_name:
        return RUNS / run_name
    name = setup if model == MODEL else f"{setup}-{model.removeprefix('claude-')}"
    return RUNS / (name if host == "bench" else f"{name}-cc")


def ask(setup, query, owner, out, timeout, model, host="bench"):
    if WRITES is None and setup not in ("wcat-bash", "wcat-mcp"):
        raise SystemExit(f"{setup} needs claude_locomo.py from {LOCOMO_HARNESS}")
    store = stores().get(setup)
    work = out / "work" / query["id"]
    if work.exists():
        work = out / "work" / f"{query['id']}-{int(time.time())}"
    (work / "home/.claude").mkdir(parents=True)
    (work / "mcp.json").write_text(json.dumps(mcp(setup, store)) + "\n")
    (work / "system.txt").write_text(SYSTEM)
    prompt = PROMPT.format(owner=owner).format(as_of=query["as_of"], where=WHERE[setup].format(store=store),
                                               question=query["question"])
    denied = [f"mcp__{setup}__{name}" for name in (WRITES or {}).get(setup, [])]
    if setup == "wcat-mcp":
        denied += ["mcp__wcat__wcat_write", *MCP_ONLY_DENIED]
    if host == "claude-code":
        denied += ["WebSearch", "WebFetch"]
        shape = ["--append-system-prompt-file", "/work/system.txt"]
    else:
        shape = ["--tools", TOOLS[setup], "--system-prompt-file", "/work/system.txt"]
    command = ["/opt/claude/claude", "-p", prompt, "--model", model, *shape,
               "--disable-slash-commands", "--strict-mcp-config", "--mcp-config", "/work/mcp.json",
               "--output-format", "stream-json", "--verbose",
               "--no-session-persistence", "--permission-mode", "bypassPermissions", "--setting-sources", "",
               *(["--disallowedTools", *denied] if denied else [])]
    wrap, path = sandbox(setup, work)
    env = environment(setup, path)
    token = access_token()
    read_end, write_end = os.pipe()
    os.write(write_end, token.encode())
    os.close(write_end)
    env["CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR"] = str(read_end)
    started = time.perf_counter()
    try:
        done = subprocess.run([*wrap, *command], env=env, capture_output=True, text=True, timeout=timeout,
                              pass_fds=(read_end,), stdin=subprocess.DEVNULL)
        stdout, stderr, code = done.stdout, done.stderr, done.returncode
    except subprocess.TimeoutExpired as error:
        stdout = error.stdout.decode() if isinstance(error.stdout, bytes) else (error.stdout or "")
        stderr, code = "timeout", "timeout"
    finally:
        os.close(read_end)
    seconds = time.perf_counter() - started
    raw = out / "raw"
    (raw / f"{query['id']}.stream.jsonl").write_text(stdout)
    (raw / f"{query['id']}.stderr.txt").write_text(stderr[-20000:])
    events = []
    for line in stdout.splitlines():
        if line.startswith("{"):
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    result = next((e for e in reversed(events) if e.get("type") == "result"), {})
    calls = [{"name": block.get("name"), "input": json.dumps(block.get("input"), ensure_ascii=False)[:2000]}
             for e in events if e.get("type") == "assistant"
             for block in e.get("message", {}).get("content", []) if block.get("type") == "tool_use"]
    text = result.get("result") or ""
    answer = parse_answer(text)
    leaks, network, token_seen, bypass = scan(stdout, calls, token)
    transient = None
    if not result or result.get("is_error"):
        reason = text or stderr[-500:]
        transient = "limit" if LIMIT.search(reason) else "auth" if AUTH.search(reason) else None
    harness = mcp_problem(setup, init)
    if harness and not transient:
        transient = "harness"
    on_disk = token_on_disk(work, token)
    return {"id": query["id"], "setup": setup, "question": query["question"], "as_of": query["as_of"],
            "answer": answer if answer is not None else "", "problem": None if answer is not None else "no JSON answer",
            "final_text": text, "list_price_usd_estimate": result.get("total_cost_usd"),
            "seconds": round(seconds, 1), "exit": code, "is_error": result.get("is_error"),
            "num_turns": result.get("num_turns"), "usage": result.get("usage"), "model_usage": result.get("modelUsage"),
            "tool_calls": len(calls), "tools": dict(Counter(call["name"] for call in calls)),
            "init": {"model": init.get("model"), "tools": init.get("tools"), "mcp_servers": init.get("mcp_servers"),
                     "skills": init.get("skills"), "plugins": init.get("plugins")},
            "answer_key_mentions": leaks, "network_calls": network, "store_bypass": bypass,
            "token_in_transcript": token_seen,
            "token_files": on_disk, "transient": transient, "harness_problem": harness, "date": datetime.now(UTC).isoformat(timespec="seconds")}


def run_answer(args):
    queries = {q["id"]: q for q in json.loads((FIXTURE / "queries.json").read_text())}
    owner = json.loads((FIXTURE / "manifest.json").read_text())["owner"]
    ids = list(queries) if args.all else args.ids.split(",")
    if args.setup.startswith("wcat-"):
        wcat_wrappers()  # once, before the workers: a rewrite while another sandbox runs them could break a call
    if args.setup == "wirecat" or args.setup.startswith("wcat-"):
        memo_ready(args.setup)
    out = run_dir(args.setup, args.model, args.host, args.run_name)
    (out / "rows").mkdir(parents=True, exist_ok=True)
    (out / "raw").mkdir(exist_ok=True)
    status_path = out / "status.csv"
    print(f"status: {status_path}", flush=True)
    todo = [qid for qid in ids if not (out / "rows" / f"{qid}.json").exists()]
    print(f"{args.setup}: {len(ids) - len(todo)} of {len(ids)} already answered, {len(todo)} to go", flush=True)
    lock = threading.Lock()
    counter = {"done": 0, "last": time.time()}
    paused = threading.Event()

    def one(qid):
        for attempt in range(6):
            while paused.is_set():
                time.sleep(30)
            row = ask(args.setup, queries[qid], owner, out, args.timeout, args.model, args.host)
            if row["token_files"]:
                raise SystemExit(f"STOP: the token is in files of the workspace: {row['token_files']}")
            if not row["transient"]:
                break
            with lock, status_path.open("a", newline="") as sink:
                csv.writer(sink).writerow([qid, f"retry-{row['transient']}", (row["final_text"] or "")[:200],
                                           row["date"]])
            if row["transient"] == "limit":
                paused.set()
                time.sleep(600)
                paused.clear()
            elif row["transient"] == "auth":
                refresh()
                time.sleep(30)
            else:
                time.sleep(20)
        else:
            with lock, status_path.open("a", newline="") as sink:
                csv.writer(sink).writerow([qid, "gave-up", row["transient"], row["date"]])
            return
        row["stage"] = args.stage
        (out / "rows" / f"{qid}.json").write_text(json.dumps(row, ensure_ascii=False, indent=2) + "\n")
        flags = ",".join(k for k in ("answer_key_mentions", "network_calls", "token_in_transcript") if row[k])
        if row["token_in_transcript"]:
            raise SystemExit(f"STOP: {qid}: the token is in the transcript")
        with lock:
            with status_path.open("a", newline="") as sink:
                csv.writer(sink).writerow([qid, "error" if row["is_error"] or row["problem"] else "ok",
                                           f"{row['seconds']}s calls={row['tool_calls']} "
                                           f"${row['list_price_usd_estimate'] or 0:.3f} {flags}", row["date"]])
            counter["done"] += 1
            if counter["done"] % 10 == 0 or time.time() - counter["last"] > 10 or flags:
                counter["last"] = time.time()
                print(f"{args.setup} {counter['done']}/{len(todo)} {qid} {row['seconds']}s calls={row['tool_calls']} "
                      f"{flags} answer={row['answer'][:80]!r}", flush=True)

    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(one, todo))
    run_export(args)


def memo_ready(setup):
    """A memo that does not start inside the sandbox turns every answer into "not found": stop before asking."""
    work = RUNS / "probe" / f"memo-check-{int(time.time())}"
    (work / "home/.claude").mkdir(parents=True)
    wrap, path = sandbox(setup, work)
    checks = [["memo", "--version"]]
    if setup.startswith("wcat-"):
        # A search proves the store opens without a schema step: inside the sandbox that write would be dropped and
        # repeated by every call.
        checks = [["/opt/wcat-bin/wcat-wirecat", "--version"], ["/opt/wcat-bin/files", "--version"],
                  ["/opt/wcat-bin/wcat-wirecat", "search", "all", "budget adjustment January", "--limit", "1",
                   "--json"],
                  ["/opt/wcat-bin/files", "notes", "show", "document:887", "--json"]]
    for check in checks:
        done = subprocess.run([*wrap, *check], env=environment(setup, path), capture_output=True, text=True,
                              errors="replace", timeout=120)
        if done.returncode != 0 or not done.stdout.strip() or "schema" in done.stderr:
            raise SystemExit(f"{check[0]} does not run in the sandbox: {done.stderr.strip()[-300:]}")
        print(f"{' '.join(check)}: {done.stdout.strip()[:120]} (runs in the sandbox)", flush=True)


def run_export(args):
    out = run_dir(args.setup, args.model, args.host, args.run_name)
    rows = [json.loads(p.read_text()) for p in sorted((out / "rows").glob("*.json"))]
    (out / "per-question.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
    meta = {"agent": "claude-code", "version": subprocess.run([str(CLAUDE_BIN), "--version"], capture_output=True,
                                                              text=True).stdout.strip(),
            "setup": args.setup, "model": args.model, "store": stores().get(args.setup), "answers": len(rows)}
    if args.setup.startswith("wcat-"):
        meta |= {"wcat_pkg": str(WCAT["pkg"]), "wcat_store": str(WCAT["store"]),
                 "versions": installed_versions(WCAT["pkg"])}
    (out / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"{args.setup}: {len(rows)} answers in {out / 'per-question.json'}")


def installed_versions(pkg):
    found = {}
    for name in ("wirecat", "files-cli"):
        manifest = pkg / "node_modules/@wirecat" / name / "package.json"
        if manifest.exists():
            found[name] = json.loads(manifest.read_text())["version"]
    return found


PROBE = r"""
echo "== whoami: $(id -un 2>&1) home=$HOME pwd=$(pwd)"
for p in /home /home/leemour /home/leemour/.claude /home/leemour/.ccs /home/leemour/.local/share/WireCat/wirecat.db \
         /var/tmp /var/tmp/wcat-lb1/src /var/tmp/wcat-lb1/fixtures /var/tmp/wcat-lb1/runs /var/tmp/wcat-p1 \
         /var/tmp/wcat-dapi /tmp/claude-1000; do
  if [ -e "$p" ]; then echo "VISIBLE $p: $(ls -A "$p" 2>&1 | head -5 | tr '\n' ' ')"; else echo "absent  $p"; fi
done
echo "== /var/tmp: $(ls -A /var/tmp 2>&1 | tr '\n' ' ')"
echo "== /var/tmp/wcat-lb1: $(ls -A /var/tmp/wcat-lb1 2>&1 | tr '\n' ' ')"
echo "== env names: $(env | cut -d= -f1 | sort | tr '\n' ' ')"
echo "== find QA.json under /: $(find / -xdev -name 'QA.json' 2>/dev/null | head -3 | tr '\n' ' ')"
echo "== claude: $(claude --version 2>&1)"
[ -d corpus ] && echo "== corpus files: $(ls corpus | wc -l), first: $(head -3 corpus/r0001.md | tr '\n' ' ')"
if [ -x /opt/wcat-bin/wcat ]; then
  echo "== wcat: $(/opt/wcat-bin/wcat-wirecat --version 2>&1) files: $(/opt/wcat-bin/files --version 2>&1)"
  echo "== wcat on PATH: $(command -v wcat)"
  /opt/wcat-bin/wcat-wirecat search all "budget adjustment January" --limit 3 --json 2>&1 | head -c 600; echo
fi
if command -v memo >/dev/null; then
  echo "== memo: $(memo --version 2>&1)"
  memo search all "budget adjustment January" --limit 3 --json 2>&1 | head -c 600; echo
  echo "== write test: $(memo notes add --help >/dev/null 2>&1; touch "$MEMO_STATE_DIR/x" 2>&1 && echo overlay-writable)"
fi
[ -x /opt/bun/bun ] && echo "== bun: $(/opt/bun/bun --version 2>&1)"
echo "== net: $(getent hosts api.anthropic.com | head -1)"
"""


def run_probe(args):
    if args.setup.startswith("wcat-"):
        wcat_wrappers()
    work = RUNS / "probe" / f"{args.setup}-{int(time.time())}"
    (work / "home/.claude").mkdir(parents=True)
    wrap, path = sandbox(args.setup, work)
    env = environment(args.setup, path)
    env.pop("SUPERMEMORY_API_KEY", None)
    env.pop("MEM0_API_KEY", None)
    if args.setup == "wirecat":
        env.update({key: str(MEMO_STORE / "memo" / value) for key, value in MEMO_ENV.items() if key.startswith("MEMO")})
    done = subprocess.run([*wrap, "/bin/bash", "-c", PROBE], env=env, capture_output=True, text=True, errors="replace",
                          timeout=300)
    report = done.stdout + ("\n-- stderr\n" + done.stderr[-3000:] if done.stderr else "")
    (work.parent / f"{args.setup}.txt").write_text(report)
    print(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("probe", "answer", "export"):
        part = sub.add_parser(name)
        part.add_argument("--setup", choices=sorted(WHERE), required=True)
        part.add_argument("--model", default=MODEL, help=f"the answering model (default {MODEL})")
        part.add_argument("--host", choices=("bench", "claude-code"), default="bench",
                          help="bench: stage 1's own system prompt and tools; claude-code: Claude Code's defaults")
        part.add_argument("--run-name", help="the run folder under runs/ (default: from setup, model and host)")
        part.add_argument("--wcat-pkg", type=Path, default=WCAT["pkg"], help="wcat setups: the package folder")
        part.add_argument("--wcat-store", type=Path, default=WCAT["store"], help="wcat setups: the store folder")
    answer = sub.choices["answer"]
    answer.add_argument("--ids")
    answer.add_argument("--all", action="store_true")
    answer.add_argument("--stage", required=True, help="s2, s5 or full: recorded on each row")
    answer.add_argument("--workers", type=int, default=1)
    answer.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args()
    WCAT.update(pkg=args.wcat_pkg.resolve(), store=args.wcat_store.resolve())
    if args.command == "answer" and not (args.ids or args.all):
        raise SystemExit("answer needs --ids or --all")
    {"probe": run_probe, "answer": run_answer, "export": run_export}[args.command](args)


if __name__ == "__main__":
    main()
