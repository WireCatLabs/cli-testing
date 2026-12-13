"""The owner's quota ruling (2026-12-07): sessions run on Codex; on a 429 every arm switches together to a bare Claude
(Claude Code on the subscription token, no CLAUDE.md, memory, skills or MCP of the owner's) for the rest of the run.

BareClaude runs `claude -p` in the same jail, egress gate and row tools as Hermes, with only Bash and Skill (Hermes
runs with terminal and skills), the row's skills copied where Claude Code reads them, and writes its stream as a
Hermes-shaped state.db (messages, system_prompts) so the round counts, scans and prunes it unchanged. Hermes through
the Anthropic token was not used: its own adapter says Anthropic routes that traffic to metered extra usage.

run_with_fallback switches per question, never inside one: on the first quota refusal the Codex trials of every
question not yet complete for all rows are moved aside, the agent is swapped, and those questions run again in full
on Claude. FALLBACK_FILE in the run folder records the switch; a restart that finds it starts on Claude.
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess  # nosec B404
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from wcatbench.agents import claude as claude_
from wcatbench.agents.hermes import SessionResult, Tools
from wcatbench.core.egress import closed_network
from wcatbench.core.jail import INSIDE_HOME, Jail
from wcatbench.core.types import Outcome, Usage
from wcatbench.pipeline import memory_r2 as r2

CLAUDE_BIN = Path(os.environ["WCAT_CLAUDE_BIN"])
CLAUDE_MODEL = "opus"
CLAUDE_HOSTS = frozenset({"api.anthropic.com"})
FORWARD_PYTHON = Path("/usr/bin/python3")
FALLBACK_FILE = "fallback.json"
TOOL_NAMES = {"Bash": "terminal", "Skill": "skill_view"}


class BareClaude(claude_.ClaudeAgent):
  name = "claude"
  provider = "claude-subscription"

  def __init__(self, model: str = CLAUDE_MODEL, timeout: int = 1200, binary: Path = CLAUDE_BIN) -> None:
    super().__init__(model=model, timeout=timeout, binary=binary)

  def secrets(self) -> list[str]:
    return [token()]

  def argv(self, prompt: str) -> list[str]:
    return [
      str(self.binary), "-p", prompt, "--output-format", "stream-json", "--verbose", "--model", self.model,
      "--tools", "Bash,Skill", "--strict-mcp-config", "--setting-sources", "user",
      "--dangerously-skip-permissions", "--no-session-persistence",
    ]

  def session_jail(self, workspace: Path, out: Path, tools: Tools, secret: str) -> Jail:
    env = {
      "HOME": INSIDE_HOME,
      # The trial's own home: an empty config, so nothing of the owner's; user skills load from its skills folder.
      "CLAUDE_CONFIG_DIR": f"{INSIDE_HOME}/.claude",
      "DISABLE_AUTOUPDATER": "1",
      "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
      "DISABLE_TELEMETRY": "1",
      "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
      "DBUS_SESSION_BUS_ADDRESS": "disabled:",
      "PATH": "/usr/local/bin:/usr/bin:/bin",
      **tools.env,
    }
    env = {key: value for key, value in env.items() if not key.startswith("ANTHROPIC_")}
    return Jail(
      read_only=(self.binary, *tools.read_only),
      writable=((workspace, "/work"), (out, "/out"), *tools.writable),
      read_only_at=tools.read_only_at,
      overlays=tools.overlays,
      env=env,
      secret_env={"CLAUDE_CODE_OAUTH_TOKEN": secret} if secret else {},
      devices=tools.devices,
      device_info=tools.device_info,
      runtime_dir=tools.runtime_dir,
    )

  def session(self, prompt: str, workspace: Path, trial: Path, tools: Tools | None = None) -> SessionResult:
    tools = tools or Tools()
    out = trial / "out"
    out.mkdir(parents=True, exist_ok=True)
    copy_skills(tools)
    secret = token()
    hosts = (tools.egress or frozenset()) | CLAUDE_HOSTS
    started = time.perf_counter()
    with closed_network(self.session_jail(workspace, out, tools, secret), self.argv(prompt), FORWARD_PYTHON, hosts,
                        out / "egress.jsonl") as (jail, command):
      lines, stderr, code, timed_out = stamped_run(jail.command(command), jail.environ() or None, self.timeout)
    seconds = time.perf_counter() - started
    lines = [(at, line.replace(secret, "<token>")) for at, line in lines]
    stderr = stderr.replace(secret, "<token>")
    events = parse(lines)
    result = next((e for _, e in reversed(events) if e.get("type") == "result"), {})
    outcome = Outcome.TIMEOUT if timed_out else Outcome.COMPLETED
    if outcome is Outcome.COMPLETED and (code != 0 or result.get("is_error") or not result):
      outcome = Outcome.ERROR
    answer = str(result.get("result") or "")
    if result.get("is_error"):
      stderr += "\n" + answer
    after = trial / "hermes-home-after"
    write_state(after / "state.db", events)
    usage = result.get("usage") or {}
    raw = "\n".join(line for _, line in lines)
    return SessionResult(
      outcome=outcome,
      seconds=seconds,
      usage=Usage(
        input_tokens=int(usage.get("input_tokens") or 0) + int(usage.get("cache_creation_input_tokens") or 0)
        + int(usage.get("cache_read_input_tokens") or 0),
        output_tokens=int(usage.get("output_tokens") or 0),
        cache_read_tokens=int(usage.get("cache_read_input_tokens") or 0),
        source="agent-files" if usage else "none",
      ),
      stdout=answer,
      stderr=stderr,
      transcript=raw,
      details={"exit": code, "tools": claude_.activity([e for _, e in events]), "turns": result.get("num_turns")},
    )


def token() -> str:
  """The benchmark token from the keyring (claude.py's entry), read with the host's D-Bus address: pilot.py disables
  D-Bus for the process so no CLI reaches the keyring, which also hid this read. Never printed."""
  env = dict(os.environ)
  host = env.pop("WCAT_REAL_HOST_DBUS", "")
  env.pop("DBUS_SESSION_BUS_ADDRESS", None)
  if host:
    env["DBUS_SESSION_BUS_ADDRESS"] = host
  done = subprocess.run(  # noqa: S603  # nosec B603
    ["/usr/bin/secret-tool", "lookup", *claude_.KEYRING], capture_output=True, text=True, check=False, env=env
  )
  value = done.stdout.strip()
  if not value:
    raise claude_.PermanentError("no Claude token in the keyring under service claude, account benchmark")
  return value


def copy_skills(tools: Tools) -> None:
  """The row's skills, which the round puts in ~/.agents/skills for Hermes, also in ~/.claude/skills."""
  home = next((outside for outside, inside in tools.writable if inside == INSIDE_HOME), None)
  if home is None or not (home / ".agents" / "skills").exists():
    return
  target = home / ".claude" / "skills"
  target.mkdir(parents=True, exist_ok=True)
  for skill in (home / ".agents" / "skills").iterdir():
    if skill.is_dir() and not (target / skill.name).exists():
      shutil.copytree(skill, target / skill.name)


def stamped_run(argv: list[str], env: dict[str, str] | None, timeout: int) -> tuple[list[tuple[float, str]], str, int | None, bool]:
  """Each stdout line with the time it arrived: the stream has no timestamps, and the shim log is matched to calls by
  time."""
  process = subprocess.Popen(  # noqa: S603  # nosec B603
    argv, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
  )
  lines: list[tuple[float, str]] = []
  errors: list[str] = []
  reader = threading.Thread(target=lambda: lines.extend((time.time(), l.rstrip("\n")) for l in process.stdout), daemon=True)
  errs = threading.Thread(target=lambda: errors.extend(process.stderr), daemon=True)
  reader.start()
  errs.start()
  timed_out = False
  try:
    process.wait(timeout=timeout)
  except subprocess.TimeoutExpired:
    timed_out = True
    process.kill()
    process.wait()
  reader.join(5)
  errs.join(5)
  return lines, "".join(errors) + (f"\ntimeout after {timeout}s" if timed_out else ""), process.returncode, timed_out


def parse(lines: list[tuple[float, str]]) -> list[tuple[float, dict[str, Any]]]:
  events = []
  for at, line in lines:
    try:
      value = json.loads(line)
    except json.JSONDecodeError:
      continue
    if isinstance(value, dict):
      events.append((at, value))
  return events


def write_state(database: Path, events: list[tuple[float, dict[str, Any]]]) -> None:
  """Claude's stream as Hermes' state.db: assistant rows with tool_calls in OpenAI form, tool rows with the output,
  the skills Claude Code reported loading as Hermes' <available_skills> index, and every event kept as is."""
  database.parent.mkdir(parents=True, exist_ok=True)
  db = sqlite3.connect(database)
  try:
    db.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, role TEXT, content TEXT, tool_calls TEXT, "
               "tool_call_id TEXT, timestamp REAL)")
    db.execute("CREATE TABLE system_prompts (hash TEXT, prompt TEXT)")
    db.execute("CREATE TABLE claude_events (at REAL, event TEXT)")
    for at, event in events:
      db.execute("INSERT INTO claude_events VALUES (?, ?)", (at, json.dumps(event, ensure_ascii=False)))
      if event.get("type") == "system" and event.get("subtype") == "init":
        skills = sorted({str(s) for s in event.get("skills") or []})
        index = "<available_skills>\n" + "".join(f"  - {s}: (loaded by Claude Code)\n" for s in skills)
        prompt = index + "</available_skills>\n" + json.dumps(event, ensure_ascii=False)
        db.execute("INSERT INTO system_prompts VALUES (?, ?)", ("claude-init", prompt))
      blocks = (event.get("message") or {}).get("content") or []
      if event.get("type") == "assistant":
        text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
        calls = [
          {"id": b.get("id"), "type": "function", "function": {
            "name": TOOL_NAMES.get(str(b.get("name")), str(b.get("name"))),
            "arguments": json.dumps(arguments(b), ensure_ascii=False)}}
          for b in blocks if isinstance(b, dict) and b.get("type") == "tool_use"
        ]
        db.execute("INSERT INTO messages (role, content, tool_calls, tool_call_id, timestamp) VALUES (?, ?, ?, '', ?)",
                   ("assistant", text, json.dumps(calls) if calls else "", at))
      elif event.get("type") == "user":
        for b in blocks:
          if isinstance(b, dict) and b.get("type") == "tool_result":
            content = b.get("content")
            output = "".join(p.get("text", "") for p in content if isinstance(p, dict)) if isinstance(content, list) \
              else str(content or "")
            db.execute("INSERT INTO messages (role, content, tool_calls, tool_call_id, timestamp) "
                       "VALUES ('tool', ?, '', ?, ?)", (json.dumps({"output": output}, ensure_ascii=False),
                                                        str(b.get("tool_use_id")), at))
    db.commit()
  finally:
    db.close()


def arguments(block: dict[str, Any]) -> dict[str, Any]:
  given = block.get("input") or {}
  if block.get("name") == "Skill":
    return {"name": given.get("skill") or given.get("name") or ""}
  return dict(given)


def switched(record: Path) -> bool:
  return record.exists() and "codex-only" not in json.loads(record.read_text()).get("modes", [])[-1:]


def run_with_fallback(round_: Any, rows: list[str], qids: list[str], claude: Any, log: Any = print,
                      codex_only: bool = False) -> list[dict]:
  """round_.go on Codex; on the first quota refusal, the switch described at the top, then go again (done sessions
  come back from their result.json). A refusal on Claude too stops the run; a restart resumes on Claude.

  codex_only (owner, 2026-12-09, no Claude token yet): no switch; a refusal goes through the round's own back-off
  (QUOTA_PAUSES) and then stops the run, which a restart resumes. The record notes each start in this mode."""
  record = round_.run / FALLBACK_FILE
  if codex_only:
    if switched(record):
      raise RuntimeError(f"{record}: this run already switched to Claude; codex-only would mix models")
    note = json.loads(record.read_text()) if record.exists() else {}
    note.setdefault("modes", []).append("codex-only")
    note.setdefault("starts", []).append({"at": datetime.now(UTC).isoformat(), "mode": "codex-only",
                                          "questions": len(qids), "rows": rows})
    record.write_text(json.dumps(note, indent=1))
    log(f"fallback: codex-only mode, no switch to Claude; a quota refusal backs off {r2.QUOTA_PAUSES} s, then stops")
    return round_.go(rows, qids)
  pauses = r2.QUOTA_PAUSES
  r2.QUOTA_PAUSES = ()  # a refusal stops at once, on Codex (switch below) and on Claude (the run stops)
  try:
    if switched(record):
      round_.agent = claude
      log(f"fallback: {record} says the run switched to {claude.provider}/{claude.model}; staying on it")
      return round_.go(rows, qids)
    try:
      return round_.go(rows, qids)
    except r2.QuotaRefusedError as refusal:
      first = str(refusal)
    total = len(rows) * len(qids)
    done = {(r, q) for q in qids for r in rows if complete(round_.run, r, q)}
    split = [q for q in qids if any((r, q) in done for r in rows) and not all((r, q) in done for r in rows)]
    stamp = int(time.time())
    moved = []
    for q in split:
      for r in rows:
        trial = round_.run / "trials" / r / q
        if trial.exists():
          trial.rename(trial.with_name(f"{q}.codex-split-{stamp}"))
          moved.append(f"{r}/{q}")
    round_.agent = claude
    note = {
      "at": datetime.now(UTC).isoformat(), "refusal": first, "done_on_codex": len(done) - len(moved),
      "of": total, "questions_rerun": split, "trials_moved": moved,
      "to": {"provider": claude.provider, "model": claude.model},
    }
    before = json.loads(record.read_text()) if record.exists() else {}
    note = before | note | {"modes": [*before.get("modes", []), "switched-to-claude"]}
    record.write_text(json.dumps(note, indent=1))
    log(f"fallback: Codex quota refused at {len(done)}/{total} sessions; all rows switch to "
        f"{claude.provider}/{claude.model}; {len(split)} split questions rerun in full; {record}")
    return round_.go(rows, qids)
  finally:
    r2.QUOTA_PAUSES = pauses


def complete(run: Path, row: str, qid: str) -> bool:
  result = run / "trials" / row / qid / "result.json"
  return result.exists() and json.loads(result.read_text()).get("outcome") != "error"
