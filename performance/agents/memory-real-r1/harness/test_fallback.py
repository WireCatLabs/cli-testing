"""The Codex → bare Claude switch, with stub agents: no model call, no keyring read.

  $WCAT_REAL_R1_DIR/wcatbench/.venv/bin/python -m pytest -q test_fallback.py
"""
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, f"{os.environ['WCAT_REAL_R1_DIR']}/wcatbench/src")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fallback  # noqa: E402
from wcatbench.agents.hermes import Tools  # noqa: E402
from wcatbench.core.jail import INSIDE_HOME  # noqa: E402
from wcatbench.pipeline import memory_r2 as r2  # noqa: E402
from wcatbench.pipeline import memory_r2_calls as calls_  # noqa: E402
from wcatbench.pipeline.full_use import system_prompts  # noqa: E402

ROWS = ["wcat-b", "qmd-md", "ceiling"]
QIDS = ["1", "2", "3"]


class FakeRound:
  """go() as the round runs it: question by question, a done result.json comes back as is, a Codex refusal at the
  `refuse_at`-th new Codex session leaves that trial moved aside and raises."""

  def __init__(self, run: Path, refuse_at: int) -> None:
    self.run, self.refuse_at, self.agent, self.codex_sessions = run, refuse_at, SimpleNamespace(provider="openai-codex",
                                                                                                model="gpt"), 0

  def go(self, rows, qids):
    out = []
    for q in qids:
      for r in rows:
        trial = self.run / "trials" / r / q
        done = trial / "result.json"
        if done.exists():
          out.append(json.loads(done.read_text()))
          continue
        if self.agent.provider == "openai-codex":
          self.codex_sessions += 1
          if self.codex_sessions == self.refuse_at:
            assert r2.QUOTA_PAUSES == ()
            raise r2.QuotaRefusedError(f"{r}/{q}: the provider refused for quota")
        trial.mkdir(parents=True)
        result = {"row": r, "question": q, "provider": self.agent.provider, "model": self.agent.model,
                  "outcome": "completed"}
        done.write_text(json.dumps(result))
        out.append(result)
    return out


def claude():
  return SimpleNamespace(provider="claude-subscription", model="opus")


def test_switch_reruns_the_split_question_and_moves_every_later_session(tmp_path):
  lines = []
  round_ = FakeRound(tmp_path, refuse_at=5)  # question 1 done on Codex, question 2 has one row done
  results = fallback.run_with_fallback(round_, ROWS, QIDS, claude(), log=lines.append)
  by = {(x["row"], x["question"]): x["provider"] for x in results}
  assert all(by[(r, "1")] == "openai-codex" for r in ROWS)
  assert all(by[(r, q)] == "claude-subscription" for r in ROWS for q in ("2", "3"))
  assert (tmp_path / "trials" / "wcat-b").glob("2.codex-split-*")
  assert len(list((tmp_path / "trials" / "wcat-b").glob("2.codex-split-*"))) == 1
  note = json.loads((tmp_path / fallback.FALLBACK_FILE).read_text())
  assert note["questions_rerun"] == ["2"] and note["trials_moved"] == ["wcat-b/2"] and note["done_on_codex"] == 3
  assert len(lines) == 1 and "switch to claude-subscription/opus" in lines[0]
  assert r2.QUOTA_PAUSES == (300, 900)


def test_no_refusal_stays_on_codex(tmp_path):
  results = fallback.run_with_fallback(FakeRound(tmp_path, refuse_at=0), ROWS, QIDS, claude(), log=print)
  assert {x["provider"] for x in results} == {"openai-codex"}
  assert not (tmp_path / fallback.FALLBACK_FILE).exists()


def test_restart_after_a_switch_starts_on_claude(tmp_path):
  fallback.run_with_fallback(FakeRound(tmp_path, refuse_at=2), ROWS, ["1"], claude(), log=print)
  again = FakeRound(tmp_path, refuse_at=1)
  lines = []
  results = fallback.run_with_fallback(again, ROWS, ["1", "2"], claude(), log=lines.append)
  assert again.codex_sessions == 0
  assert {x["provider"] for x in results if x["question"] == "2"} == {"claude-subscription"}
  assert "staying on it" in lines[0]


def test_a_refusal_on_claude_stops_the_run_without_waiting(tmp_path):
  fallback.run_with_fallback(FakeRound(tmp_path, refuse_at=2), ROWS, ["1"], claude(), log=print)

  class ClaudeRefuses(FakeRound):
    def go(self, rows, qids):
      assert r2.QUOTA_PAUSES == ()
      raise r2.QuotaRefusedError("claude limit")

  try:
    fallback.run_with_fallback(ClaudeRefuses(tmp_path, refuse_at=0), ROWS, ["1", "2"], claude(), log=print)
  except r2.QuotaRefusedError:
    pass
  else:
    raise AssertionError("a Claude refusal must stop the run")
  assert r2.QUOTA_PAUSES == (300, 900)


def test_codex_only_never_switches_and_uses_the_round_back_off(tmp_path):
  lines = []
  round_ = FakeRound(tmp_path, refuse_at=0)

  def go(rows, qids):
    assert r2.QUOTA_PAUSES == (300, 900)
    raise r2.QuotaRefusedError("codex limit after the back-off")

  round_.go = go
  try:
    fallback.run_with_fallback(round_, ROWS, QIDS, claude(), log=lines.append, codex_only=True)
  except r2.QuotaRefusedError:
    pass
  else:
    raise AssertionError("codex-only must stop on a refusal")
  note = json.loads((tmp_path / fallback.FALLBACK_FILE).read_text())
  assert note["modes"] == ["codex-only"] and "to" not in note and "codex-only" in lines[0]
  assert round_.agent.provider == "openai-codex"


def test_a_fallback_run_after_codex_only_still_switches_and_keeps_the_history(tmp_path):
  fallback.run_with_fallback(FakeRound(tmp_path, refuse_at=0), ROWS, ["1"], claude(), log=print, codex_only=True)
  results = fallback.run_with_fallback(FakeRound(tmp_path, refuse_at=1), ROWS, ["1", "2"], claude(), log=print)
  assert {x["provider"] for x in results if x["question"] == "2"} == {"claude-subscription"}
  note = json.loads((tmp_path / fallback.FALLBACK_FILE).read_text())
  assert note["modes"] == ["codex-only", "switched-to-claude"]
  try:
    fallback.run_with_fallback(FakeRound(tmp_path, refuse_at=0), ROWS, ["3"], claude(), log=print, codex_only=True)
  except RuntimeError:
    pass
  else:
    raise AssertionError("codex-only after a switch would mix models")


def test_claude_stream_counts_like_a_hermes_transcript(tmp_path):
  events = [
    (100.0, {"type": "system", "subtype": "init", "skills": ["wcat"], "model": "claude-opus"}),
    (101.0, {"type": "assistant", "message": {"content": [
      {"type": "tool_use", "id": "t1", "name": "Skill", "input": {"skill": "wcat"}}]}}),
    (101.5, {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]}}),
    (102.0, {"type": "assistant", "message": {"content": [
      {"type": "text", "text": "looking"},
      {"type": "tool_use", "id": "t2", "name": "Bash", "input": {"command": "wcat search all x"}}]}}),
    (105.0, {"type": "user", "message": {"content": [
      {"type": "tool_result", "tool_use_id": "t2", "content": [{"type": "text", "text": "12345"}]}]}}),
    (106.0, {"type": "result", "result": "answer"}),
  ]
  state = tmp_path / "hermes-home-after" / "state.db"
  fallback.write_state(state, events)
  found = calls_.transcript_calls(state)
  assert [(c.tool, c.command) for c in found] == [("skill_view", "wcat"), ("terminal", "wcat search all x")]
  assert (found[1].started, found[1].finished) == (102.0, 105.0)
  assert found[1].chars == 5
  assert r2.skill_index(system_prompts(state.parent)) == ["wcat"]


def test_bare_claude_gets_only_bash_and_skill_and_no_api_key(tmp_path):
  agent = fallback.BareClaude()
  argv = agent.argv("question")
  assert argv[argv.index("--tools") + 1] == "Bash,Skill"
  assert "--strict-mcp-config" in argv
  home = tmp_path / "home"
  tools = Tools(writable=((home, INSIDE_HOME),), env={"ANTHROPIC_API_KEY": "x", "PATH": "/opt/shim:/usr/bin"})
  jail = agent.session_jail(tmp_path / "w", tmp_path / "o", tools, "secret-value")
  assert "ANTHROPIC_API_KEY" not in jail.env
  assert jail.env["CLAUDE_CONFIG_DIR"] == f"{INSIDE_HOME}/.claude" and jail.env["PATH"] == "/opt/shim:/usr/bin"
  assert jail.secret_env == {"CLAUDE_CODE_OAUTH_TOKEN": "secret-value"}
  assert "secret-value" not in " ".join(jail.command(argv))


def test_row_skills_are_copied_where_claude_code_reads_them(tmp_path):
  home = tmp_path / "home"
  (home / ".agents" / "skills" / "qmd").mkdir(parents=True)
  (home / ".agents" / "skills" / "qmd" / "SKILL.md").write_text("---\nname: qmd\n---\n")
  fallback.copy_skills(Tools(writable=((home, INSIDE_HOME),)))
  assert (home / ".claude" / "skills" / "qmd" / "SKILL.md").exists()
