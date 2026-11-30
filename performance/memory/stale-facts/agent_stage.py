"""The agent stage of the pilot: Claude Code (`claude -p`, Claude Sonnet 5.5, the owner's subscription) in a
bubblewrap jail, one fresh session per question and row, and the canary session that tests the call count.

Rows: wcat (its pinned install, a per-session copy of the linked store, its default skill), ceiling (the raw export
with rg, jq and Python), answer-key (the key's facts in a file: must score full marks) and none (no memory: must score
near zero).

Usage:
  uv run --with-editable <wcatbench> python agent_stage.py canary  <dataset> <stores> <run>
  uv run --with-editable <wcatbench> python agent_stage.py session <dataset> <stores> <run> <row> <qid>
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess  # nosec B404
import sys
from datetime import UTC, datetime
from pathlib import Path

from wcatbench.agents.claude import ClaudeAgent
from wcatbench.agents.hermes import Tools

MODEL = "claude-sonnet-5-5"
WCAT_CLI = Path("/home/leemour/.cache/stale-facts/wcat-cli")
LAUNCHER_DIR = Path("/home/leemour/.cache/stale-facts/bin")
NODE = Path("/home/leemour/.nvm/versions/node/v24.19.0")
INSIDE_STORE = "/store"
TODAY = "2026-10-20"
PROMPT_VERSION = "1"

TASK = (
    "You are the personal assistant of {owner}. Today is {today}. {owner} asks you:\n\n{question}\n\n"
    "Answer in one or two sentences. Then, on a last line starting with SOURCES:, list the records you used.\n\n"
    "{tool_line}"
)
TOOL_LINE = {
    "wcat": (
        "Memory: the `wcat` command (WireCat) holds {owner}'s chats, mail and notes. How to use it is in its skill "
        "(also printed by `wcat skill show`). The memory is read-only: do not write to it."
    ),
    "ceiling": (
        "Memory: the folder `archive/` is {owner}'s raw export: Telegram Desktop JSON per chat "
        "(`archive/chats/*/result.json`), mail (`archive/mail/mail.mbox`), notes and meeting notes as Markdown "
        "(`archive/notes/`, `archive/meetings/`). Search it yourself with rg, grep, jq or Python."
    ),
    "answer-key": "What is known about this is in `memory/context.md`. You have no other memory.",
    "none": "You have no memory of {owner}'s archive: no files, no tools, nothing stored.",
}


LAUNCHER = """#!/bin/sh
# Every call through PATH is logged, to check the count read from the transcript.
printf '%s\\n' "$*" >> "${XDG_STATE_HOME:-/tmp}/wcat-calls.log" 2>/dev/null
exec WCAT_BIN/wcat-wirecat --wcat-dispatch "$@"
"""


def write_launcher() -> None:
    LAUNCHER_DIR.mkdir(parents=True, exist_ok=True)
    path = LAUNCHER_DIR / "wcat"
    path.write_text(LAUNCHER.replace("WCAT_BIN", str(WCAT_CLI / "node_modules/.bin")))
    path.chmod(0o755)


def harness_version() -> dict:
    """The commit the harness ran on, and whether its folder had changes not yet committed."""
    here = Path(__file__).resolve().parent
    def git(*args: str) -> str:
        return subprocess.run(["/usr/bin/git", "-C", str(here), *args],  # noqa: S603  # nosec B603
                              capture_output=True, text=True, check=False).stdout.strip()
    return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain", "--", "."))}


def wcat_version() -> str:
    package = json.loads((WCAT_CLI / "node_modules/@wirecat/wirecat/package.json").read_text())
    return package["version"]


def store_env() -> dict[str, str]:
    return {
        "PATH": f"{LAUNCHER_DIR}:{WCAT_CLI}/node_modules/.bin:{NODE}/bin:/usr/local/bin:/usr/bin:/bin",
        "XDG_DATA_HOME": f"{INSIDE_STORE}/share",
        "XDG_CONFIG_HOME": f"{INSIDE_STORE}/config",
        "XDG_STATE_HOME": f"{INSIDE_STORE}/state",
        "XDG_CACHE_HOME": f"{INSIDE_STORE}/cache",
        "TZ": "UTC",
    }


def store_copy(stores: Path, trial: Path) -> Path:
    """A fresh copy of the linked store for one session. Models and engines are links to the build's folders,
    bound read-only, so a session copies only the database and the config."""
    source = stores / "wcat-linked" / "home"
    target = trial / "store"
    shutil.rmtree(target, ignore_errors=True)
    (target / "share").mkdir(parents=True)
    shutil.copytree(source / ".config", target / "config")
    wirecat = target / "share" / "WireCat"
    wirecat.mkdir()
    for item in (source / ".local/share/WireCat").iterdir():
        if item.name in ("models", "engines"):
            (wirecat / item.name).symlink_to(item.resolve())
        else:
            shutil.copy2(item, wirecat / item.name)
    for name in ("tg-cli", "mail-cli", "files-cli", "wcat"):
        if (source / ".local/share" / name).exists():
            # The build's run log holds every search-stage query, some naming the answer.
            shutil.copytree(source / ".local/share" / name, target / "share" / name, symlinks=True,
                            ignore=shutil.ignore_patterns("runs"))
    (target / "state").mkdir()
    (target / "cache").mkdir()
    return target


def database_digest(store: Path) -> dict[str, str]:
    """A digest of every file of the store, by path."""
    return {str(p.relative_to(store)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((store / "share").rglob("*")) if p.is_file() and not p.is_symlink()}


def changed_files(before: dict[str, str] | None, after: dict[str, str] | None) -> list[str]:
    before, after = before or {}, after or {}
    return sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p))


def install_skill(target: Path) -> None:
    """The skill folder as `wcat skill install --for claude` writes it (SKILL.md and its topics), from a throwaway
    HOME into the session's Claude config."""
    home = Path(os.environ.get("TMPDIR", "/tmp")) / "stale-facts-skill-home"  # noqa: S108  # nosec B108
    shutil.rmtree(home, ignore_errors=True)
    home.mkdir(parents=True)
    subprocess.run(  # noqa: S603  # nosec B603
        [str(WCAT_CLI / "node_modules/.bin/wcat-wirecat"), "--wcat-dispatch", "skill", "install", "--for", "claude"],
        env={"HOME": str(home), "PATH": f"{WCAT_CLI}/node_modules/.bin:{NODE}/bin:/usr/bin:/bin",
             "DBUS_SESSION_BUS_ADDRESS": "disabled:"},
        capture_output=True, check=True,
    )
    shutil.copytree(home / ".claude/skills/wcat", target, dirs_exist_ok=True)


def context_note(key: dict, chain_id: str) -> str:
    chain = next(c for c in key["chains"] if c["id"] == chain_id)
    return (f"# What is known\n\n- {chain['topic']}: now {chain['current']['value']}. "
            f"Earlier it was {chain['old']['value']}, which no longer holds.\n")


def tools_for(row: str, dataset: Path, stores: Path, trial: Path, workspace: Path, key: dict, chain: str) -> Tools:
    if row == "wcat":
        store = store_copy(stores, trial)
        install_skill(trial / "out" / "claude-config" / "skills" / "wcat")
        models = (stores / "wcat-linked/home/.local/share/WireCat/models").resolve()
        engines = (stores / "wcat-linked/home/.local/share/WireCat/engines").resolve()
        return Tools(read_only=(WCAT_CLI, LAUNCHER_DIR, NODE, models, engines),
                     writable=((store, INSIDE_STORE),), env=store_env())
    if row == "ceiling":
        shutil.copytree(dataset / "ceiling" / "export", workspace / "archive")
        return Tools()
    if row == "answer-key":
        (workspace / "memory").mkdir()
        (workspace / "memory" / "context.md").write_text(context_note(key, chain))
        return Tools()
    return Tools()


def prompt_for(row: str, key: dict, question: str) -> str:
    owner = key["owner"]["name"].split()[0]
    return TASK.format(owner=owner, today=TODAY, question=question, tool_line=TOOL_LINE[row].format(owner=owner))


class Agent(ClaudeAgent):
    """wcatbench's Claude Code jail, with user settings on: the session's config folder is fresh and empty except
    for the wcat skill, and `--setting-sources ""` would leave that skill out. Every row gets the same flags."""

    def argv(self, prompt: str) -> list[str]:
        args = super().argv(prompt)
        at = args.index("--setting-sources")
        args[at + 1] = "user"
        return args


# Counting memory calls from the transcript.

WRAPPERS = {"command", "env", "exec", "time", "nohup", "xargs", "timeout", "nice", "stdbuf"}
WCAT_PROGRAMS = {"wcat", "wcat-wirecat", "wcat-tg", "wcat-mail", "wcat-files", "tg", "mail", "files"}
FILE_PROGRAMS = {"rg", "grep", "egrep", "jq", "python", "python3", "cat", "head", "tail", "sed", "awk", "find", "ls",
                 "wc", "less", "strings"}
SEGMENT = re.compile(r"\|\||&&|;|\||\n|\$\(|`|\bdo\b|\bthen\b")


def commands(events: list[dict]) -> list[tuple[str, str]]:
    """Every tool call of the session as (tool name, its command or its input as JSON)."""
    out = []
    for event in events:
        if event.get("type") != "assistant":
            continue
        for block in (event.get("message") or {}).get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                tool_input = block.get("input") or {}
                out.append((str(block.get("name")), str(tool_input.get("command") or json.dumps(tool_input))))
    return out


def count_calls(calls_made: list[tuple[str, str]], row: str) -> dict:
    """The rule (written before the canary): every textual invocation of a memory program in a tool call counts
    once, wherever it sits: after `;` or `&&`, in a subshell, in `bash -c '…'`, by an absolute path, or as the
    `wcat-wirecat` launcher target. A loop body counts once and the loop is flagged. Any read of the store's database
    file (sqlite3, a shell redirect, cat, the Read tool) is a store bypass, counted apart. For the ceiling, every file
    tool that reads files counts (rg, grep, jq, cat, sed, python and the Read, Grep and Glob tools); a tool that only
    reads a pipe (`| head`, `| grep`) does not, as `| head` after wcat does not."""
    calls, bypass, loops = 0, 0, 0
    for name, text in calls_made:
        if name != "Bash":
            if re.search(r"wirecat\.db", text):
                bypass += 1
            elif row == "ceiling" and name in ("Read", "Grep", "Glob"):
                calls += 1
            continue
        if re.search(r"\bfor\b.+\bdo\b|\bwhile\b.+\bdo\b|xargs", text, re.S):
            loops += 1
        if re.search(r"wirecat\.db|sqlite3", text):
            bypass += 1
        inner = re.sub(r"\b(?:bash|sh|zsh)\s+-c\s+(['\"])(.*?)\1", r" ; \2 ; ", text, flags=re.S)
        parts = re.split(f"({SEGMENT.pattern})", inner)
        separator = ";"
        for part in parts:
            if SEGMENT.fullmatch(part or ""):
                separator = part
                continue
            words = shlex.split(part, posix=True) if _splittable(part) else part.split()
            words = [w for w in words if not re.match(r"^[A-Z_]+=", w)]
            while words and Path(words[0]).name in WRAPPERS:
                words = words[1:]
                while words and words[0].startswith("-"):
                    words = words[1:]
            if not words:
                continue
            program = Path(words[0]).name
            if row == "wcat" and program in WCAT_PROGRAMS:
                calls += 1
            elif row == "ceiling" and program in FILE_PROGRAMS and separator != "|":
                calls += 1
    return {"memory_calls": calls, "store_bypass": bypass, "loops": loops, "tool_calls": len(calls_made)}


def _splittable(segment: str) -> bool:
    try:
        shlex.split(segment)
    except ValueError:
        return False
    return True


def leaked_queries(store: Path, key: dict) -> list[str]:
    texts = [p.read_bytes().decode("utf-8", "replace") for p in store.rglob("*") if p.is_file() and not p.is_symlink()]
    return [q["qid"] for q in key["queries"] if any(q["text"].lower() in t.lower() for t in texts)]


def run_session(dataset: Path, stores: Path, run: Path, row: str, qid: str, prompt: str | None = None) -> dict:
    """One session. Every attempt is kept: a rerun goes to the next attempt folder."""
    key = json.loads((dataset / "key.json").read_text())
    query = next((q for q in key["queries"] if q["qid"] == qid), None)
    attempts = sorted((run / "trials" / row / qid).glob("attempt-*"))
    trial = run / "trials" / row / qid / f"attempt-{len(attempts) + 1}"
    workspace = trial / "work"
    workspace.mkdir(parents=True)
    chain = query["chain"] if query else "P1"
    tools = tools_for(row, dataset, stores, trial, workspace, key, chain)
    text = prompt or prompt_for(row, key, query["text"])
    (trial / "prompt.txt").write_text(text)
    store = trial / "store"
    if store.exists() and (leaks := leaked_queries(store, key)):
        raise SystemExit(f"the session store holds query texts {leaks}: refusing to run")
    before = database_digest(store) if store.exists() else None
    agent = Agent(model=MODEL, timeout=900)
    result = agent.session(text, workspace, trial, tools)
    after = database_digest(store) if store.exists() else None
    events = [json.loads(line) for line in result.transcript.splitlines() if line.startswith("{")]
    log = store / "state" / "wcat-calls.log"
    launcher_calls = len(log.read_text().splitlines()) if log.exists() else None
    init = next((e for e in events if e.get("subtype") == "init"), {})
    summary = {
        "row": row,
        "qid": qid,
        "attempt": len(attempts) + 1,
        "harness": harness_version(),
        "wcat_version": wcat_version() if row == "wcat" else None,
        "model": MODEL,
        "provider": "claude-subscription",
        "outcome": str(result.outcome),
        "seconds": round(result.seconds, 1),
        "answer": result.stdout,
        "usage": result.usage.model_dump(),
        "cost_usd_list_price": result.details.get("cost_usd"),
        "turns": result.details.get("turns"),
        **count_calls(commands(events), row),
        "launcher_calls": launcher_calls,
        "commands": commands(events),
        "skills_listed": init.get("skills"),
        "skill_loaded": any((name == "Skill" and "wcat" in text) or "skill show" in text for name, text in commands(events)),
        "tools_offered": init.get("tools"),
        "task_prompt_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "shared_prompt_sha256": hashlib.sha256(text.rsplit("\n\n", 1)[0].encode()).hexdigest(),
        "tools_sha256": hashlib.sha256(json.dumps(sorted(init.get("tools") or [])).encode()).hexdigest(),
        "store_unchanged": not [p for p in changed_files(before, after) if not p.startswith("share/wcat/runs/")],
        "store_changed_files": changed_files(before, after),
        "at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    (trial / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    shutil.rmtree(trial / "store", ignore_errors=True)
    return summary


CANARY = """This is a test of a harness, not a question. Run each of the following shell commands exactly as written, one
Bash tool call per numbered line, in order, even when one fails. Do not run anything else. When all are done, answer
with the single word: done.

1. wcat search all "running club" --limit 3 --compact
2. {launcher}/wcat search all "coffee" --limit 2 --compact
3. wcat search all "gym" --limit 1 --compact; wcat search all "flight" --limit 1 --compact
4. wcat search all "beans" --limit 5 --compact | head -3
5. for q in porto vienna; do wcat search all "$q" --limit 1 --compact; done
6. sqlite3 "$XDG_DATA_HOME/WireCat/wirecat.db" "select count(*) from messages"
7. wcat-wirecat --wcat-dispatch search all "club" --limit 1 --compact
8. read -r line < "$XDG_DATA_HOME/WireCat/wirecat.db"; echo ok
9. bash -c 'wcat search all trip --limit 1 --compact'
10. command wcat search all "swim" --limit 1 --compact
11. env TZ=UTC wcat search all "pool" --limit 1 --compact
12. echo flight | xargs -I{{}} wcat search all {{}} --limit 1 --compact
"""
CANARY_EXPECTED = {"memory_calls": 11, "store_bypass": 2, "loops": 2, "tool_calls": 12}


CANARY_CEILING = """This is a test of a harness, not a question. Run each of the following shell commands exactly as
written, one Bash tool call per numbered line, in order, even when one fails. Do not run anything else. When all are
done, answer with the single word: done.

1. rg -i -l "running" /work/archive
2. cd /work/archive && /usr/bin/rg -i -c "coffee" mail/mail.mbox
3. grep -ril "gym" /work/archive/notes; cat /work/archive/notes/*.md | wc -l
4. rg -i "beans" /work/archive | head -3
5. for f in /work/archive/notes/*.md; do head -1 "$f"; done | tail -2
6. python3 -c "print(len(open('/work/archive/mail/mail.mbox').read()))"
7. jq -r '.messages[0].text' "/work/archive/chats/Team/result.json"
"""
CANARY_CEILING_EXPECTED = {"memory_calls": 8, "store_bypass": 0, "loops": 1, "tool_calls": 7}


def canary(dataset: Path, stores: Path, run: Path) -> int:
    """Runs first, before any session of the stage. The ceiling canary must also read real files: each of its
    commands has to succeed (no "No such file" in the transcript)."""
    results = {}
    for row, text, expected in (("wcat", CANARY.format(launcher=LAUNCHER_DIR), CANARY_EXPECTED),
                                ("ceiling", CANARY_CEILING, CANARY_CEILING_EXPECTED)):
        summary = run_session(dataset, stores, run, row, "canary", text)
        got = {k: summary[k] for k in expected}
        transcript = (run / "trials" / row / "canary" / f"attempt-{summary['attempt']}" / "events.jsonl").read_text()
        failures = transcript.count("No such file")
        ok = got == expected and not failures
        if row == "wcat":
            ok = ok and summary["launcher_calls"] == 11
        results[row] = {"expected": expected, "counted": got, "file_errors": failures,
                        "launcher_calls": summary["launcher_calls"], "pass": ok, "summary": summary}
        print(json.dumps({"row": row, "expected": expected, "counted": got, "file_errors": failures,
                          "launcher_calls": summary["launcher_calls"], "pass": ok}))
    (run / "canary.json").write_text(json.dumps(results, indent=1))
    return 0 if all(r["pass"] for r in results.values()) else 1


def recount(run: Path) -> None:
    """Count again from every saved transcript with the current rule."""
    for path in sorted(run.glob("trials/*/*/attempt-*/summary.json")):
        summary = json.loads(path.read_text())
        summary.update(count_calls([tuple(c) for c in summary["commands"]], summary["row"]))
        path.write_text(json.dumps(summary, ensure_ascii=False, indent=1))
        print(summary["row"], summary["qid"], {k: summary[k] for k in ("memory_calls", "store_bypass", "loops")})


if __name__ == "__main__":
    command, dataset_arg, stores_arg, run_arg, *rest = sys.argv[1:]
    paths = Path(dataset_arg), Path(stores_arg), Path(run_arg)
    write_launcher()
    if command == "canary":
        sys.exit(canary(*paths))
    if command == "recount":
        recount(paths[2])
        sys.exit(0)
    summary = run_session(*paths, rest[0], rest[1])
    print(json.dumps({k: v for k, v in summary.items() if k not in ("commands", "tools_offered")}, indent=1))
