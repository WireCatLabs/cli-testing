#!/usr/bin/env python3
"""MCP vs terminal parity probe for WireCat messenger CLIs.

For each CLI it starts `<cli> <profile> mcp serve` on stdio in a throwaway config, state and HOME, with no sign-in and
with the system keyring out of reach (`DBUS_SESSION_BUS_ADDRESS=disabled:`), and compares, command by command:

- reach: every runnable terminal command (`commands --json`) against the MCP listing (`<cli>_tools_search`),
- arguments: positionals and options against the tool's input schema (names, required, enums, defaults),
- routing: the tool's `writes` (the `_read` or `_write` tool) against the command's declared effects,
- errors: the same bad input both ways (an unknown option, a missing required argument, a read without sign-in),
- stdout: every byte the server writes to stdout must be a JSON-RPC message, at startup and after errors,
- permissions: for seven profile variants, the terminal's decision against the MCP call's and the catalogue's.

Nothing here signs in or reaches an account: only inputs that are refused before a command runs are sent, plus reads
that fail for lack of a sign-in. Usage, with the system python:

  /usr/bin/python3 -I mcp_terminal_parity.py --root <work folder> \
    --cli tg=<tg checkout>/dist/bin/tg.js:WCTG:TG \
    --cli max=<max checkout>/dist/bin/max.js:WCMAX:MAX \
    --cli wa=<whatsapp checkout>/dist/bin/wa.js:WCWA:WA
  /usr/bin/python3 -I mcp_terminal_parity.py --root <work folder> --cli ... --report

`--cli` is `name=<built bin>:<env prefix>[:<old env prefix>]`. The old prefix is only stripped from the environment,
so a variable left from before a rename cannot reach the run. `--matrix-only` reuses `commands.json` and
`schemas.json`, `--report` prints the rows where the two paths differ. Each checkout is built against the cli-core
under test (a `pnpm-workspace.yaml` override of `@wirecat/cli-core` to a packed tarball, then `pnpm install && pnpm
build`). Results go to `<work folder>/results/<cli>/`. Keep them private: an error text can name things on the host.
"""

import argparse
import concurrent.futures
import csv
import json
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

RUN_DIR = Path()
RESULTS_DIR = Path()
NODE = shutil.which("node") or "node"
PROFILE = "parity"
CLIS = {}
TERMINAL_WORKERS = 4
CALL_TIMEOUT_S = 90
# Reads that fail without a sign-in, run both ways to compare the error an agent and a terminal user get.
UNSIGNED_READS = [["chats", "list"], ["messages", "list"], ["inbox"], ["search"]]
# Fields the MCP catalogue adds on its own, not options of the command (src/mcp/agent.ts fieldsOf in cli-core).
MCP_ONLY_FIELDS = {"offline", "timeout", "ref"}


def env_for(cli, folder=None):
  home = RUN_DIR / (folder or cli)
  for sub in ("cfg", "state", "home"):
    (home / sub).mkdir(parents=True, exist_ok=True)
  prefix = CLIS[cli]["prefix"]
  own = tuple(f"{one}_" for one in (prefix, CLIS[cli].get("old_prefix")) if one)
  env = {key: value for key, value in os.environ.items() if not key.startswith(own)}
  env.update({
    "HOME": str(home / "home"),
    "XDG_CONFIG_HOME": str(home / "home/.config"),
    "XDG_STATE_HOME": str(home / "home/.local/state"),
    "XDG_DATA_HOME": str(home / "home/.local/share"),
    "XDG_CACHE_HOME": str(home / "home/.cache"),
    "DBUS_SESSION_BUS_ADDRESS": "disabled:",
    f"{prefix}_CONFIG_DIR": str(home / "cfg"),
    f"{prefix}_STATE_DIR": str(home / "state"),
    "NO_COLOR": "1",
  })
  return env


def snake(name):
  out = name.replace("|", "_or_")
  return "".join(ch if ch.isalnum() else "_" for ch in out).strip("_")


def long_of(flags):
  for part in flags.replace(",", " ").split():
    if part.startswith("--"):
      return part.split("<")[0].split("[")[0].split("=")[0]
  return None


class McpClient:
  """A stdio MCP client that keeps every stdout line, so a stray non-JSON-RPC line is caught."""

  def __init__(self, argv, env, stderr_path):
    self.stderr = open(stderr_path, "w")
    self.proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.stderr, env=env,
                                 cwd=str(RUN_DIR), text=True, bufsize=1)
    self.lines = []
    self.stray = []
    self.replies = {}
    self.cond = threading.Condition()
    self.next_id = 0
    threading.Thread(target=self._read, daemon=True).start()

  def _read(self):
    for line in self.proc.stdout:
      raw = line.rstrip("\n")
      self.lines.append(raw)
      try:
        message = json.loads(raw)
      except ValueError:
        self.stray.append(raw)
        continue
      if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        self.stray.append(raw)
        continue
      if "id" in message and "method" not in message:
        with self.cond:
          self.replies[message["id"]] = message
          self.cond.notify_all()
    with self.cond:
      self.cond.notify_all()

  def send(self, payload):
    self.proc.stdin.write(json.dumps(payload) + "\n")
    self.proc.stdin.flush()

  def call(self, method, params, timeout=CALL_TIMEOUT_S):
    with self.cond:
      self.next_id += 1
      msg_id = self.next_id
    self.send({"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params})
    deadline = time.time() + timeout
    with self.cond:
      while msg_id not in self.replies:
        left = deadline - time.time()
        if left <= 0 or self.proc.poll() is not None:
          return {"timeout": True, "exit": self.proc.poll()}
        self.cond.wait(left)
      return self.replies.pop(msg_id)

  def initialize(self):
    reply = self.call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                     "clientInfo": {"name": "parity-probe", "version": "0"}})
    self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    return reply

  def tool(self, name, arguments):
    reply = self.call("tools/call", {"name": name, "arguments": arguments})
    result = reply.get("result", reply)
    return result.get("structuredContent", result) if isinstance(result, dict) else result

  def close(self):
    try:
      self.proc.stdin.close()
      self.proc.wait(timeout=20)
    except subprocess.TimeoutExpired:
      self.proc.kill()
    except BrokenPipeError:
      pass
    self.stderr.close()


def terminal(cli, words, env):
  argv = [NODE, str(CLIS[cli]["bin"]), PROFILE, *words]
  try:
    done = subprocess.run(argv, env=env, cwd=str(RUN_DIR), capture_output=True, text=True, timeout=CALL_TIMEOUT_S,
                          stdin=subprocess.DEVNULL)
  except subprocess.TimeoutExpired:
    return {"exit": "timeout", "error": None, "stdout": "", "stderr": ""}
  error = None
  for stream in (done.stderr, done.stdout):
    for line in stream.splitlines():
      line = line.strip()
      if line.startswith("{") and '"error"' in line:
        try:
          error = json.loads(line).get("error")
          break
        except ValueError:
          pass
    if error:
      break
  return {"exit": done.returncode, "error": error, "stdout": done.stdout[:2000], "stderr": done.stderr[:2000]}


def error_of(answer):
  if isinstance(answer, dict) and isinstance(answer.get("error"), dict):
    return answer["error"]
  return None


def flatten(commands):
  for one in commands:
    yield one
    yield from flatten(one.get("commands", []))


def expected_tools(tree):
  """The commands cli-core's catalogue offers: runnable, not `mcp: false`, not persistent, not under `bot`."""
  out = {}
  for one in flatten(tree["commands"]):
    path = one["path"]
    if one.get("commands") and not one.get("runnable"):
      continue
    if path[0] == "bot" or one.get("lifetime") is not None:
      continue
    if any(one2.get("mcp") is False for one2 in ancestors(tree, path)):
      continue
    out[" ".join(path)] = one
  return out


def ancestors(tree, path):
  found = []
  level = tree["commands"]
  for word in path:
    hit = next((one for one in level if one["name"] == word), None)
    if hit is None:
      break
    found.append(hit)
    level = hit.get("commands", [])
  return found


def listing_commands(client, prefix):
  rows = client.tool(f"{prefix}_tools_search", {})["items"]
  names = set()
  for row in rows:
    if "command" in row:
      names.add(row["command"])
    for name in row.get("commands", []):
      names.add(name)
  return names, rows


def compare_arguments(info, schema):
  """Differences between the terminal's arguments and options and the tool's input schema."""
  notes = []
  props = (schema or {}).get("properties", {})
  required = set((schema or {}).get("required", []))
  seen = set()
  for argument in info.get("arguments", []):
    name = snake(argument["name"])
    seen.add(name)
    if name not in props:
      notes.append(f"positional <{argument['name']}> missing over MCP")
      continue
    if argument.get("required") and name not in required and "ref" not in props:
      notes.append(f"positional <{argument['name']}> required in terminal, optional over MCP")
    if not argument.get("required") and name in required:
      notes.append(f"positional <{argument['name']}> optional in terminal, required over MCP")
  switches = {long_of(o["flags"]) for o in info.get("options", []) if not o.get("takes_value")}
  for option in info.get("options", []):
    flag = long_of(option["flags"])
    if not flag:
      continue
    if option.get("mcp") is False:
      if snake(flag[2:]) in props:
        notes.append(f"{flag} is owner-only (mcp: false) but offered over MCP")
      continue
    if flag.startswith("--no-") and ("--" + flag[5:]) in switches:
      seen.add(snake(flag[5:]))
      continue
    name = snake(flag[2:])
    seen.add(name)
    if name not in props:
      notes.append(f"{flag} missing over MCP")
      continue
    prop = props[name]
    if option.get("mandatory") and name not in required:
      notes.append(f"{flag} mandatory in terminal, optional over MCP")
    if option.get("choices") and sorted(prop.get("enum", [])) != sorted(option["choices"]):
      notes.append(f"{flag} choices {option['choices']} vs MCP enum {prop.get('enum')}")
    if "default" in option and option["default"] not in (None, False, []) and "default" not in prop \
        and "default" not in (prop.get("description") or "").lower():
      notes.append(f"{flag} default {option['default']!r} not shown over MCP")
  for name in props:
    if name not in seen and name not in MCP_ONLY_FIELDS:
      notes.append(f"MCP field {name} has no terminal option (stdin field?)")
  return notes


def routing_note(info, writes):
  effects = info.get("effects") or {}
  remote = effects.get("remote")
  if remote == "write" and not writes and info.get("reaches") != "other_service":
    return f"effects remote=write but offered through _read"
  if remote in ("read", "none") and writes:
    return f"effects {effects} but offered through _write (authority, destroys data, other service, or sign-in)"
  if not effects:
    return f"no effects declared; writes={writes}"
  return ""


def probe(cli):
  env = env_for(cli)
  out_dir = RESULTS_DIR / cli
  out_dir.mkdir(parents=True, exist_ok=True)
  status_path = out_dir / "status.csv"
  print(f"[{cli}] status CSV: {status_path}", flush=True)
  tree_run = subprocess.run([NODE, str(CLIS[cli]["bin"]), "commands", "--json"], env=env, cwd=str(RUN_DIR),
                            capture_output=True, text=True, timeout=CALL_TIMEOUT_S)
  tree = json.loads(tree_run.stdout)
  (out_dir / "commands.json").write_text(tree_run.stdout)
  expected = expected_tools(tree)
  prefix = cli

  startup = {}
  no_profile = subprocess.run([NODE, str(CLIS[cli]["bin"]), "mcp", "serve"], env=env, cwd=str(RUN_DIR), input="",
                              capture_output=True, text=True, timeout=CALL_TIMEOUT_S)
  startup["no_profile"] = {"exit": no_profile.returncode, "stdout": no_profile.stdout[:500],
                           "stderr": no_profile.stderr[:500]}

  client = McpClient([NODE, str(CLIS[cli]["bin"]), PROFILE, "mcp", "serve"], env, out_dir / "server.stderr")
  init = client.initialize()
  startup["initialize_ok"] = "result" in init
  tools = client.call("tools/list", {}).get("result", {}).get("tools", [])
  startup["tools"] = [one["name"] for one in tools]
  listed, rows = listing_commands(client, prefix)
  (out_dir / "listing.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))

  rows_out = []
  csv_file = open(status_path, "w", newline="")
  writer = csv.writer(csv_file)
  writer.writerow(["id", "status", "detail", "time"])

  def record(entry_id, status, detail):
    writer.writerow([entry_id, status, detail, time.strftime("%H:%M:%S")])
    csv_file.flush()
    rows_out.append({"id": entry_id, "status": status, "detail": detail})

  for name in sorted(listed - set(expected)):
    record(f"reach:{name}", "extra-over-mcp", "")

  # Reach is "search by its exact name finds it": the listing cuts the `api` group short past its room.
  schemas = {}
  started = time.time()
  names = sorted(expected)
  for index, name in enumerate(names, 1):
    found = client.tool(f"{prefix}_tools_search", {"query": name})
    match = next((one for one in found.get("items", []) if one.get("command") == name), None)
    if not match:
      record(f"reach:{name}", "missing-over-mcp", json.dumps(expected[name].get("effects")))
      continue
    if name not in listed:
      record(f"reach:{name}", "searchable-not-listed", "")
    if "arguments" not in match:
      record(f"schema:{name}", "no-schema", json.dumps(found)[:300])
      continue
    schemas[name] = match
    for note in compare_arguments(expected[name], match["arguments"]):
      record(f"args:{name}", "diff", note)
    note = routing_note(expected[name], match["writes"])
    if note:
      record(f"route:{name}", "note", note)
    if match.get("availability"):
      record(f"avail:{name}", "note", json.dumps(match["availability"]))
    if index % 10 == 0 or time.time() - started > 10:
      print(f"[{cli}] schemas {index}/{len(names)}", flush=True)
      started = time.time()

  (out_dir / "schemas.json").write_text(json.dumps(schemas, ensure_ascii=False))

  def bad_input_cases(name):
    info, match = expected[name], schemas[name]
    tool = f"{prefix}_{'write' if match['writes'] else 'read'}"
    words = name.split(" ")
    yield ("unknown-option", words + ["--zz-bogus", "--json"], tool, {"command": name, "arguments": {"zz_bogus": True}})
    required = [a for a in info.get("arguments", []) if a.get("required")]
    if required:
      yield ("missing-positional", words + ["--json"], tool, {"command": name, "arguments": {}})
    wrong = f"{prefix}_{'read' if match['writes'] else 'write'}"
    yield ("wrong-tool", None, wrong, {"command": name, "arguments": {}})

  def terminal_case(case):
    kind, words, tool, arguments, name = case
    return case, (terminal(cli, words, env) if words else None)

  cases = [(kind, words, tool, arguments, name) for name in schemas for kind, words, tool, arguments in
           bad_input_cases(name)]
  cases += [("unsigned-read", list(path) + ["--json"], f"{prefix}_read", {"command": " ".join(path), "arguments": {}},
             " ".join(path)) for path in UNSIGNED_READS if " ".join(path) in schemas]
  started = time.time()
  with concurrent.futures.ThreadPoolExecutor(TERMINAL_WORKERS) as pool:
    for index, (case, term) in enumerate(pool.map(terminal_case, cases), 1):
      kind, words, tool, arguments, name = case
      stray_before = len(client.stray)
      mcp = client.tool(tool, arguments)
      mcp_error = error_of(mcp)
      if len(client.stray) > stray_before:
        record(f"stdout:{kind}:{name}", "stray", json.dumps(client.stray[stray_before:])[:300])
      if term is None:
        status = "ok" if mcp_error else "mcp-accepted"
        record(f"err:{kind}:{name}", status, json.dumps(mcp_error)[:300])
        continue
      term_error = term["error"]
      same = (term_error or {}).get("code") == (mcp_error or {}).get("code")
      detail = json.dumps({"terminal": term_error or {"exit": term["exit"], "stderr": term["stderr"][:300]},
                           "mcp": mcp_error or mcp}, ensure_ascii=False)[:1500]
      record(f"err:{kind}:{name}", "same-code" if same else "differs", detail)
      if index % 10 == 0 or time.time() - started > 10:
        print(f"[{cli}] error cases {index}/{len(cases)}", flush=True)
        started = time.time()

  startup["stray_stdout"] = client.stray
  client.close()
  csv_file.close()
  summary = {
    "cli": cli,
    "version": tree.get("version"),
    "terminal_commands": len(expected),
    "mcp_listed": len(listed),
    "startup": startup,
    "counts": {},
  }
  for row in rows_out:
    key = f"{row['id'].split(':')[0]}:{row['status']}"
    summary["counts"][key] = summary["counts"].get(key, 0) + 1
  (out_dir / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
  print(json.dumps(summary["counts"]), flush=True)


def dummy_value(prop):
  if "enum" in prop:
    return prop["enum"][0]
  kinds = [prop.get("type")] + [one.get("type") for one in prop.get("anyOf", [])]
  if "string" in kinds:
    return "1"
  if "number" in kinds or "integer" in kinds:
    return 1
  if "boolean" in kinds:
    return False
  if "array" in kinds:
    return ["1"]
  return "1"


def dummy_call(info, match):
  """The least input that passes both parsers, so the permission check is what decides."""
  schema = match["arguments"]
  props = schema.get("properties", {})
  required = set(schema.get("required", []))
  mcp_args = {name: dummy_value(props[name]) for name in required}
  words = []
  for argument in info.get("arguments", []):
    if argument.get("required"):
      words.append(str(argument["choices"][0]) if argument.get("choices") else "1")
  for option in info.get("options", []):
    if option.get("mandatory"):
      flag = long_of(option["flags"])
      words += [flag, str(option["choices"][0]) if option.get("choices") else "1"]
  # A required positional over MCP may be optional with `ref` beside it: the terminal still needs it.
  for argument in info.get("arguments", []):
    name = snake(argument["name"])
    if argument.get("required") and name not in mcp_args and "ref" in props:
      mcp_args[name] = "1"
  return mcp_args, words


def refused(error):
  if not error:
    return "ran"
  if error.get("code") in ("permission_error", "confirmation_required"):
    return f"refused:{error.get('code')}:{(error.get('details') or {}).get('permission', '')}"
  return "ran"


def write_config(cli_dir, permissions):
  cfg = cli_dir / "cfg"
  cfg.mkdir(parents=True, exist_ok=True)
  (cfg / "config.json").write_text(json.dumps({"profiles": {PROFILE: {"permissions": permissions}}}))


TERMINAL_FLAG = re.compile(r"(?<![\w`])--[a-z][a-z0-9-]+")


def matrix(cli, variant, permissions, expected, schemas):
  """One permission variant: the terminal's decision, the MCP catalogue's availability and the MCP call's."""
  name_dir = f"{cli}-{variant}"
  env = env_for(cli, name_dir)
  lock = permissions.pop("_read_only_lock", None)
  if lock:
    env[f"{CLIS[cli]['prefix']}_READ_ONLY"] = lock
  write_config(RUN_DIR / name_dir, permissions)
  out_dir = RESULTS_DIR / cli
  status_path = out_dir / f"matrix-{variant}.csv"
  done = set()
  if status_path.exists():
    with open(status_path) as handle:
      done = {row["id"] for row in csv.DictReader(handle) if row["status"] != "error"}
  csv_file = open(status_path, "a", newline="")
  writer = csv.writer(csv_file)
  if not done:
    writer.writerow(["id", "status", "detail", "time"])
  print(f"[{cli}/{variant}] status CSV: {status_path}", flush=True)
  client = McpClient([NODE, str(CLIS[cli]["bin"]), PROFILE, "mcp", "serve"], env, out_dir / f"server-{variant}.stderr")
  started_ok = "result" in client.initialize()
  if not started_ok or client.proc.poll() is not None:
    print(f"[{cli}/{variant}] the server did not start: see {out_dir / f'server-{variant}.stderr'}", flush=True)
    client.close()
    csv_file.close()
    return
  names = [name for name in sorted(schemas) if name not in done and not skipped(name, expected[name])]

  def terminal_side(name):
    _, words = dummy_call(expected[name], schemas[name])
    return name, terminal(cli, name.split(" ") + words + ["--json"], env)

  started = time.time()
  with concurrent.futures.ThreadPoolExecutor(TERMINAL_WORKERS) as pool:
    for index, (name, term) in enumerate(pool.map(terminal_side, names), 1):
      match = schemas[name]
      found = client.tool(f"{cli}_tools_search", {"query": name})
      now = next((one for one in found.get("items", []) if one.get("command") == name), {})
      availability = now.get("availability") or {"available": True}
      mcp_args, _ = dummy_call(expected[name], match)
      tool = f"{cli}_{'write' if match['writes'] else 'read'}"
      stray_before = len(client.stray)
      answer = client.tool(tool, {"command": name, "arguments": mcp_args})
      mcp_error = error_of(answer)
      t_decision, m_decision = refused(term["error"]), refused(mcp_error)
      listed = "refused" if availability.get("available") is False else f"offered:{availability.get('level', '')}"
      authority = "mcp.authority" in m_decision or "mcp.authority" in json.dumps(availability)
      status = "same" if t_decision.split(":")[0] == m_decision.split(":")[0] else (
        "authority-only" if authority else "DIFFERS")
      if (listed == "refused") != m_decision.startswith("refused"):
        status += "+catalogue-disagrees"
      hints = sorted(set(TERMINAL_FLAG.findall(json.dumps(mcp_error or {}))))
      writer.writerow([name, status, json.dumps({
        "terminal": t_decision, "mcp_call": m_decision, "catalogue": listed,
        "terminal_error": (term["error"] or {}).get("message", "")[:240] or term["stderr"][:240],
        "mcp_error": (mcp_error or {}).get("message", "")[:240],
        "flags_in_mcp_error": hints,
        "stray_stdout": client.stray[stray_before:][:2],
      }, ensure_ascii=False), time.strftime("%H:%M:%S")])
      csv_file.flush()
      if index % 10 == 0 or time.time() - started > 10:
        print(f"[{cli}/{variant}] {index}/{len(names)}", flush=True)
        started = time.time()
  client.close()
  csv_file.close()


# Commands whose run would reach past the throwaway folders: a global install, the host's service manager, a model
# download, a call to another service. A throwaway HOME does not stop them. They are compared by the catalogue only.
SKIP_PREFIXES = ("upgrade", "server ", "schedule ", "attachments jobs ", "skill ", "models download", "store recover",
                 "images models download", "mcp ")


def skipped(name, info):
  return name.startswith(SKIP_PREFIXES) or info.get("reaches") == "other_service"


VARIANTS = {
  "default": {},
  "messages-readonly": {"messages": "readonly"},
  "messages-deny": {"messages": "deny"},
  "messages-ask": {"messages": "ask"},
  "readonly-download-allow": {"messages": "readonly", "messages.download": "allow"},
  "broad-readonly": {key: "readonly" for key in ("messages", "chats", "contacts", "account", "store")},
  "read-only-lock": {"_read_only_lock": "1"},
}


def report(cli):
  """Every matrix row whose terminal and MCP decisions differ for a reason other than `mcp.authority`."""
  out_dir = RESULTS_DIR / cli
  for variant in VARIANTS:
    path = out_dir / f"matrix-{variant}.csv"
    if not path.exists():
      continue
    with open(path) as handle:
      rows = list(csv.DictReader(handle))
    counts = {}
    for row in rows:
      counts[row["status"]] = counts.get(row["status"], 0) + 1
    print(f"\n## {cli} / {variant}: {json.dumps(counts)}")
    for row in rows:
      if row["status"].startswith("same") and "catalogue" not in row["status"]:
        continue
      if row["status"] == "authority-only":
        continue
      detail = json.loads(row["detail"])
      print(f"- {row['id']} [{row['status']}] terminal={detail['terminal']} mcp={detail['mcp_call']} "
            f"catalogue={detail['catalogue']}\n    T: {detail['terminal_error'][:200]}\n    M: {detail['mcp_error'][:200]}")


def parse_cli(text):
  name, _, rest = text.partition("=")
  parts = rest.rsplit(":", 2) if rest.count(":") >= 2 else rest.rsplit(":", 1)
  if not name or len(parts) < 2:
    raise argparse.ArgumentTypeError(f"--cli takes name=<bin>:<prefix>[:<old prefix>], got {text!r}")
  return name, {"bin": Path(parts[0]).resolve(), "prefix": parts[1], "old_prefix": parts[2] if len(parts) > 2 else None}


def main():
  global RUN_DIR, RESULTS_DIR, PROFILE
  parser = argparse.ArgumentParser(description="MCP vs terminal parity probe for WireCat messenger CLIs")
  parser.add_argument("--root", required=True, type=Path, help="work folder: throwaway homes and results")
  parser.add_argument("--cli", action="append", required=True, type=parse_cli, help="name=<bin>:<prefix>[:<old>]")
  parser.add_argument("--profile", default=PROFILE, help="profile name used in the throwaway config")
  parser.add_argument("--matrix-only", action="store_true")
  parser.add_argument("--report", action="store_true")
  args = parser.parse_args()
  root = args.root.resolve()
  RUN_DIR, RESULTS_DIR, PROFILE = root / "run", root / "results", args.profile
  CLIS.update(dict(args.cli))
  RUN_DIR.mkdir(parents=True, exist_ok=True)
  if args.report:
    for cli in CLIS:
      report(cli)
    return
  for cli in CLIS:
    if not args.matrix_only:
      probe(cli)
    out_dir = RESULTS_DIR / cli
    tree = json.loads((out_dir / "commands.json").read_text())
    expected = expected_tools(tree)
    schemas = json.loads((out_dir / "schemas.json").read_text())
    for variant, permissions in VARIANTS.items():
      matrix(cli, variant, dict(permissions), expected, schemas)


if __name__ == "__main__":
  main()
