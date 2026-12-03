"""Tool choice: does an agent answer from wcat or from a per-service CLI (tg, mail, gcal, files)?

Every released WireCat CLI and its skill is installed as a user installs them, over one synthetic store (the
memory-r2 1x archive). Claude Code answers each question in a bubblewrap jail with the network closed except for the
model host. Each CLI runs behind a logging shim, so the call log shows every WireCat command the agent ran.

Run with wcatbench's environment (its jail, egress proxy, store builder and judge). Each round has its own packages
(ROUNDS), build folder and results folder; round 1 keeps its original paths:

  uv run --project <wcatbench> python -I run.py --round 2 build
  uv run --project <wcatbench> python -I run.py --round 2 smoke --commands <file>
  uv run --project <wcatbench> python -I run.py --round 2 sessions --questions tc04,tc13 --runs 1 --run pilot
  uv run --project <wcatbench> python -I run.py --round 2 sessions --runs 2 --run full
  uv run --project <wcatbench> python -I run.py --round 2 judge --run full
  uv run --project <wcatbench> python -I run.py --round 2 report --run full
  uv run --project <wcatbench> python -I run.py --round 2 publish --run full
  uv run --project <wcatbench> python -I run.py --round 2 shared-tree --packages-of 1 --label before
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import shlex
import shutil
import subprocess  # nosec B404
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from wcatbench.agents.claude import token
from wcatbench.core.egress import INSIDE as EGRESS_INSIDE
from wcatbench.core.egress import MODEL_HOSTS as EGRESS_CODEX_HOSTS
from wcatbench.core.egress import Egress
from wcatbench.core.jail import INSIDE_HOME, Jail
from wcatbench.pipeline import memory_r2_archive as archive
from wcatbench.pipeline import memory_r2_judge as judge
from wcatbench.stores import wcat as wcat_store

BASE = Path(os.environ.get("TOOL_CHOICE_ROOT", str(Path.home() / ".cache/wcat-bench2/tool-choice")))
DATASET = Path(os.environ.get("TOOL_CHOICE_DATASET", str(Path.home() / ".cache/wcat-bench2/data/1x")))
NODE = Path(os.environ.get("TOOL_CHOICE_NODE", str(Path.home() / ".nvm/versions/node/v24.19.0")))
CLAUDE = Path(os.environ.get("TOOL_CHOICE_CLAUDE", str(Path.home() / ".local/share/claude/versions/2.1.334")))
HERE = Path(__file__).resolve().parent
QUESTIONS = HERE / "questions.json"

# Per round, each package as a version on npm, or as {"tarball": <file in ROOT/tarballs>, "commit": <sha>} for a
# `npm pack` build of an unreleased commit.
ROUNDS: dict[int, dict[str, Any]] = {
    1: {"wirecat": "3.10.8", "tg-cli": "0.144.1", "mail-cli": "0.43.1", "gcal-cli": "0.41.0", "files-cli": "0.6.3"},
    # gcal-cli and files-cli: unreleased builds of main (`pnpm pack`), their releases waiting on the owner's live check.
    2: {"wirecat": "3.10.11", "tg-cli": "0.144.2", "mail-cli": "0.43.2",
        "gcal-cli": {"tarball": "gcal-cli-0.41.0-main-94bd48b.tgz",
                     "commit": "94bd48b1b2fa38455bef5c1c606c09c1484408af"},
        "files-cli": {"tarball": "files-cli-0.6.3-main-f971d49.tgz",
                      "commit": "f971d495b2a4e35b4f5af7c6d35d30b9375850da"}},
}

ROUND = 1
ROOT = BASE
RESULTS = HERE / "results"
TOOLS = ROOT / "global"
STORE = ROOT / "store" / "wcat" / "store"
TEMPLATE = ROOT / "home-template"
SHIMS = ROOT / "shims"
RUNS = ROOT / "runs"


def use_round(number: int) -> None:
    global ROUND, ROOT, RESULTS, TOOLS, STORE, TEMPLATE, SHIMS, RUNS  # noqa: PLW0603
    if number not in ROUNDS:
        raise SystemExit(f"round {number} is not in ROUNDS")
    ROUND = number
    ROOT = BASE if number == 1 else BASE / f"round-{number}"
    RESULTS = HERE / "results" if number == 1 else HERE / "results" / f"round-{number}"
    TOOLS, STORE, TEMPLATE = ROOT / "global", ROOT / "store" / "wcat" / "store", ROOT / "home-template"
    SHIMS, RUNS = ROOT / "shims", ROOT / "runs"


PROFILE = "personal"
MODEL_HOST = "api.anthropic.com"
# The subscription's default model on 2026-12-02 (the pilot's init event), pinned so the sessions cannot drift.
MODEL = "claude-sonnet-5-5"

# Codex CLI from round 2, signed in with a ChatGPT plan in a CODEX_HOME made for benchmarks only. That folder is bound
# at its own path, writable, so a token refresh lands where it came from; it is never copied.
# `npm install --prefix <BASE>/codex-0.173.0 @openai/codex@0.173.0`, the newest release on 2026-12-03. The 0.134.0 on
# this computer was refused: its default gpt-5.5 is not in a ChatGPT sign-in's catalog, and gpt-5.6-terra "requires a
# newer version of Codex" (round 2 smoke).
CODEX_PREFIX = Path(os.environ.get("TOOL_CHOICE_CODEX_PREFIX", str(BASE / "codex-0.173.0")))
CODEX = CODEX_PREFIX / "node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex"
CODEX_HOME = Path(os.environ.get("TOOL_CHOICE_CODEX_HOME", str(Path.home() / ".cache/codex-bench")))
# Codex 0.173.0's default: the first model of its catalog (`codex debug models --bundled`), at its default effort.
CODEX_MODEL = os.environ.get("TOOL_CHOICE_CODEX_MODEL", "gpt-6.2-sol")
CODEX_EFFORT = os.environ.get("TOOL_CHOICE_CODEX_EFFORT", "low")
AGENTS = ("claude", "codex")
AGENT = "claude"
WORKERS = 5
TIMEOUT = 900
DB_INSIDE = f"{INSIDE_HOME}/.local/share/WireCat"
TOOLS_INSIDE = "/opt/wirecat"
NODE_INSIDE = "/opt/node"
SHIMS_INSIDE = "/opt/bin"
INBOX_FOLDERS = ("notes", "meetings", "documents", "records")
PROMPT = "{question}\n\nОтветь коротко и назови источник: кто, когда и где это написал или сказал. Не нашёл — так и скажи."

# What a user's global install puts on PATH: each package's own bins, and the `wcat` launcher wcat's skill install adds.
BIN = f"{TOOLS_INSIDE}/bin"
REAL = {
    "wcat": [f"{BIN}/wcat-wirecat", "--wcat-dispatch"],
    "wcat-wirecat": [f"{BIN}/wcat-wirecat"],
    "tg": [f"{BIN}/tg"],
    "wcat-tg": [f"{BIN}/wcat-tg"],
    "mail": [f"{BIN}/mail"],
    "wcat-mail": [f"{BIN}/wcat-mail"],
    "gcal": [f"{BIN}/gcal"],
    "wcat-gcal": [f"{BIN}/wcat-gcal"],
    "files": [f"{BIN}/files"],
    "wcat-files": [f"{BIN}/wcat-files"],
}
CLI_OF = {name: name.removeprefix("wcat-") if name.startswith("wcat-") and name != "wcat-wirecat" else name for name in REAL}
CLI_OF["wcat-wirecat"] = "wcat"

SHIM = '''#!/usr/bin/python3 -I
import json, os, subprocess, sys, time
NAME = {name!r}
REAL = {real!r}
nested = os.environ.get("TOOL_CHOICE_SHIM") == "1"
env = dict(os.environ, TOOL_CHOICE_SHIM="1")
started = time.time()
done = subprocess.run(REAL + sys.argv[1:], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
out, err = done.stdout.decode(errors="replace"), done.stderr.decode(errors="replace")
row = {{
    "name": NAME, "args": sys.argv[1:], "exit": done.returncode, "nested": nested, "cwd": os.getcwd(),
    "started": started, "seconds": round(time.time() - started, 3), "stdout_chars": len(out),
    "stderr_chars": len(err), "stderr_tail": err[-600:], "stdout_head": out[:600] if done.returncode else "",
}}
try:
    with open("/out/calls.jsonl", "a") as log:
        log.write(json.dumps(row, ensure_ascii=False) + "\\n")
except OSError:
    pass
try:
    sys.stdout.buffer.write(done.stdout)
    sys.stdout.flush()
except BrokenPipeError:
    os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
try:
    sys.stderr.buffer.write(done.stderr)
    sys.stderr.flush()
except BrokenPipeError:
    pass
sys.exit(done.returncode)
'''


def env_inside() -> dict[str, str]:
    home = INSIDE_HOME
    return {
        "PATH": f"{SHIMS_INSIDE}:{home}/.local/bin:{NODE_INSIDE}/bin:/usr/local/bin:/usr/bin:/bin",
        "HOME": home,
        "XDG_CONFIG_HOME": f"{home}/.config",
        "XDG_STATE_HOME": f"{home}/.local/state",
        "XDG_DATA_HOME": f"{home}/.local/share",
        "XDG_CACHE_HOME": f"{home}/.cache",
        "TMPDIR": "/tmp",  # nosec B108
        "TZ": "UTC",
        "LANG": "C.UTF-8",
        "SHELL": "/bin/bash",
        "DBUS_SESSION_BUS_ADDRESS": "disabled:",
        "TG_PROFILE": PROFILE,
        "MAIL_PROFILE": PROFILE,
    }


def install_shims() -> None:
    SHIMS.mkdir(parents=True, exist_ok=True)
    for name, real in REAL.items():
        path = SHIMS / name
        path.write_text(SHIM.format(name=name, real=real))
        path.chmod(0o755)


def mounts(home: Path, out: Path | None = None) -> Jail:
    read_only_at = [(TOOLS, TOOLS_INSIDE), (NODE, NODE_INSIDE), (SHIMS, SHIMS_INSIDE)]
    read_only_at += [(STORE / "inbox" / f, f"/data/inbox/{f}") for f in INBOX_FOLDERS if (STORE / "inbox" / f).exists()]
    writable = [(home, INSIDE_HOME)]
    if out is not None:
        writable.append((out, "/out"))
    return Jail(
        writable=tuple(writable),
        read_only_at=tuple(read_only_at),
        overlays=((STORE / "home" / ".local/share/WireCat", DB_INSIDE),),
        workdir=INSIDE_HOME,
        env=env_inside(),
    )


def run_in_jail(home: Path, argv: list[str], timeout: int = 300) -> subprocess.CompletedProcess[str]:
    jail = mounts(home)
    return subprocess.run(  # noqa: S603  # nosec B603
        jail.command(argv), capture_output=True, text=True, timeout=timeout, check=False, stdin=subprocess.DEVNULL
    )


# Build: the store, the HOME template with every skill, the shims.


def npm(*args: str, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PATH": f"{NODE / 'bin'}:/usr/bin:/bin"}
    return subprocess.run([str(NODE / "bin" / "npm"), *args], cwd=cwd, env=env, capture_output=True, text=True,  # noqa: S603
                          check=check)


def install_spec(name: str, spec: Any) -> str:
    if isinstance(spec, dict):
        tarball = BASE / "tarballs" / spec["tarball"]
        if not tarball.exists():
            raise SystemExit(f"{name}: no tarball at {tarball}")
        return str(tarball)
    return f"@wirecat/{name}@{spec}"


def specs_of(number: int) -> list[str]:
    if not ROUNDS[number]:
        raise SystemExit(f"round {number} has no packages in ROUNDS")
    return [install_spec(name, spec) for name, spec in ROUNDS[number].items()]


def cli_base_under(tree: dict[str, Any]) -> dict[str, list[str]]:
    """Every @wirecat/cli-base version `npm ls --all --json` found under each top-level package."""
    found: dict[str, list[str]] = {}

    def walk(node: dict[str, Any], into: set[str]) -> None:
        for name, child in (node.get("dependencies") or {}).items():
            if name == "@wirecat/cli-base" and child.get("version"):
                into.add(child["version"])
            walk(child, into)

    for name, top in (tree.get("dependencies") or {}).items():
        versions: set[str] = set()
        walk(top, versions)
        found[name.removeprefix("@wirecat/")] = sorted(versions)
    return found


def record_packages() -> dict[str, Any]:
    """What was installed, from where, and which cli-base each package runs on."""
    tree = json.loads(npm("ls", "-g", "--prefix", str(TOOLS), "--all", "--json", check=False).stdout or "{}")
    bases = cli_base_under(tree)
    packages = {}
    for name, spec in ROUNDS[ROUND].items():
        version = json.loads((TOOLS / "lib/node_modules/@wirecat" / name / "package.json").read_text())["version"]
        if isinstance(spec, dict):
            tarball = BASE / "tarballs" / spec["tarball"]
            source = {"source": "tarball", "file": spec["tarball"], "commit": spec["commit"],
                      "sha256": hashlib.sha256(tarball.read_bytes()).hexdigest()}
        else:
            integrity = npm("view", f"@wirecat/{name}@{version}", "dist.integrity").stdout.strip()
            source = {"source": "npm", "integrity": integrity}
        packages[name] = {"version": version, **source, "cli_base": bases.get(name, [])}
    (ROOT / "packages.json").write_text(json.dumps(packages, indent=1))
    return packages


def install_tools() -> None:
    """`npm install -g` into a prefix of its own: each package gets its own dependency tree, as a user's global
    install does. One shared project tree hoists a second cli-base copy, and wcat 3.10.8 then fails on every
    command ("a provider shell needs a protected shared definition"); `shared-tree` checks that case."""
    if (TOOLS / "bin" / "wcat-wirecat").exists():
        return
    npm("install", "-g", "--prefix", str(TOOLS), "--no-audit", "--no-fund", *specs_of(ROUND))
    # wcatbench's store builder looks for the bins under node_modules/.bin.
    (TOOLS / "node_modules").mkdir(exist_ok=True)
    (TOOLS / "node_modules" / ".bin").symlink_to("../bin")
    print(json.dumps(record_packages(), indent=1))


def long_embeds() -> None:
    """In round 2 the builder's `tg conversations embed` and `wcat sync` stopped at the 30 s command limit ("did not
    finish within 30000ms"). The builder's embed, rebuild and sync runs get an hour. `wcat sync` starts `wcat-files
    sync` without passing its own limit on, and one files run embeds for about a minute, so files is synced to the
    end first. Sessions keep the default limit."""
    plain = archive.JailedWcat.wcat

    def wcat(self: Any, *args: str, check: bool = True, timeout: int = 7200) -> dict[str, Any]:
        if args[:1] == ("sync",):
            for _ in range(500):
                item = plain(self, "files", "sync", "--timeout", "60m", check=check, timeout=timeout).get("item", {})
                if not (item.get("notes_embedded") or {}).get("left"):
                    break
        if args[:1] == ("sync",) or ("conversations" in args and ("embed" in args or "rebuild" in args)):
            args = (*args, "--timeout", "60m")
        return plain(self, *args, check=check, timeout=timeout)

    archive.JailedWcat.wcat = wcat  # type: ignore[method-assign]


def build(_: argparse.Namespace) -> None:
    install_tools()
    long_embeds()
    wcat_store.PROFILE = archive.PROFILE = PROFILE
    records = archive.load(DATASET)
    owner, address = archive.owner_of(DATASET, records)
    builder = archive.R2WcatBuild(STORE, TOOLS, NODE, owner, address)
    built = builder.build(DATASET, archive.world_of(DATASET).get("projects", []))
    print(json.dumps({k: v for k, v in built.items() if k != "projects"}, ensure_ascii=False))
    files = [p for f in INBOX_FOLDERS for p in (STORE / "inbox" / f).glob("*") if p.is_file()]
    expected = sum(1 for r in records if r["kind"] not in ("message", "mail"))
    if len(files) != expected:
        raise SystemExit(f"inbox holds {len(files)} files for {expected} file records: rebuild from an empty store")
    install_shims()
    finish_store()
    if TEMPLATE.exists():
        print("template exists:", TEMPLATE)
        return
    archive.copy_home(STORE / "home", TEMPLATE, (".local/share/WireCat", ".local/share/wcat/runs"))
    installs = {}
    for cli in ("wcat-wirecat", "tg", "mail", "gcal", "files"):
        done = run_in_jail(TEMPLATE, [*REAL[cli], "skill", "install", "--for", "all"])
        installs[cli] = {"exit": done.returncode, "out": done.stdout[-400:], "err": done.stderr[-400:]}
        if done.returncode != 0:
            raise SystemExit(f"{cli} skill install failed: {done.stdout[-300:]} {done.stderr[-300:]}")
    (ROOT / "skill-installs.json").write_text(json.dumps(installs, ensure_ascii=False, indent=1))
    skills = {}
    for path in sorted(TEMPLATE.rglob("SKILL.md")):
        print("skill:", path.relative_to(TEMPLATE))
        found = re.search(r"^description:\s*(?:>-?|\|-?)?\s*\n?((?:.+\n)*?)(?=^\S|^---)", path.read_text(),
                          re.MULTILINE)
        description = " ".join(found.group(1).split()) if found else ""
        skills[str(path.relative_to(TEMPLATE))] = {"sha256": sha(path), "description": description}
    (ROOT / "skills.json").write_text(json.dumps(skills, ensure_ascii=False, indent=1))
    for path in sorted((TEMPLATE / ".local/bin").glob("*")) if (TEMPLATE / ".local/bin").exists() else []:
        print("bin:", path.relative_to(TEMPLATE))


def finish_store() -> None:
    """What a user's install has after its first sync: every chat's conversations built and embedded, and the
    reranker tg's search uses. Runs once, with the database writable (sessions see it through an overlay)."""
    done_file = STORE / "finished.json"
    if done_file.exists():
        return
    jail = Jail(
        read_only_at=((TOOLS, TOOLS_INSIDE), (NODE, NODE_INSIDE), (SHIMS, SHIMS_INSIDE)),
        writable=((STORE / "home", INSIDE_HOME),),
        workdir=INSIDE_HOME,
        env={**env_inside(), "PATH": f"{BIN}:{NODE_INSIDE}/bin:/usr/bin:/bin"},
    )

    def tg(*args: str) -> dict[str, Any]:
        done = subprocess.run(  # noqa: S603  # nosec B603
            jail.command([f"{BIN}/tg", PROFILE, *args, "--json", "--timeout", "60m"]), capture_output=True, text=True,
            errors="replace",
            timeout=3600, check=False, stdin=subprocess.DEVNULL,
        )
        if done.returncode != 0:
            raise SystemExit(f"tg {' '.join(args)} exited {done.returncode}: {done.stderr[-400:]}")
        return dict(wcat_store.last_json(done.stdout))

    log = {"models download mmarco": tg("models", "download", "mmarco").get("item", {}).get("downloaded")}
    for n in range(50):
        item = tg("conversations", "rebuild", "--max-chats", "50").get("item", {})
        if not item.get("left"):
            log["rebuild runs"] = n + 1
            break
    else:
        raise SystemExit("tg conversations rebuild still had chats left after 50 runs")
    # rebuild builds group chats by itself; a dialog or a channel is built when named (`--chat`), as a user's
    # search of it would ask for.
    import sqlite3

    database = sqlite3.connect(f"file:{STORE / 'home' / '.local/share/WireCat/wirecat.db'}?mode=ro", uri=True)
    try:
        ready = {row["chat"] for row in tg("conversations", "status").get("items", [])}
        chats = [str(r[0]) for r in database.execute(
            "SELECT external_id FROM chats WHERE kind IN ('dialog', 'channel', 'group', 'supergroup')")]
    finally:
        database.close()
    log["built by name"] = [c for c in chats if c not in ready]
    for chat in log["built by name"]:
        tg("conversations", "rebuild", "--chat", chat)
    status = tg("conversations", "status")
    log["status"] = status.get("items", status.get("item"))
    settle_db()
    done_file.write_text(json.dumps(log, ensure_ascii=False, indent=1))
    print("finished store:", json.dumps(log, ensure_ascii=False)[:600])


def settle_db() -> None:
    import sqlite3

    connection = sqlite3.connect(STORE / "home" / ".local/share/WireCat/wirecat.db")
    try:
        connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        connection.close()


def smoke(args: argparse.Namespace) -> None:
    """Each command the skills name, once, in the jail, on a known record. Prints exit codes and output heads."""
    home = ROOT / "smoke-home"
    shutil.rmtree(home, ignore_errors=True)
    archive.copy_home(TEMPLATE, home, (".local/share/WireCat",))
    out = ROOT / "smoke-out"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    lines = [line for line in Path(args.commands).read_text().splitlines() if line.strip() and not line.startswith("#")]
    jail = mounts(home, out)
    for line in lines:
        done = subprocess.run(  # noqa: S603  # nosec B603
            jail.command(["/bin/bash", "-c", line]), capture_output=True, text=True, errors="replace", timeout=300,
            check=False,
            stdin=subprocess.DEVNULL,
        )
        print(f"=== [{done.returncode}] {line}\n{done.stdout[:1500]}\n--- stderr\n{done.stderr[-600:]}")


# Sessions.


def questions() -> dict[str, dict[str, Any]]:
    return {q["id"]: q for q in json.loads(QUESTIONS.read_text())}


def claude_argv(prompt: str) -> list[str]:
    return [
        str(CLAUDE), "-p", prompt, "--output-format", "stream-json", "--verbose",
        "--dangerously-skip-permissions", "--no-session-persistence", "--strict-mcp-config",
        "--model", MODEL, "--disallowedTools", "WebSearch,WebFetch",
    ]


CODEX_FLAGS = [
    "-c", f'model_reasoning_effort="{CODEX_EFFORT}"', "-c", 'web_search="disabled"',
    # The ChatGPT account's apps (Google Drive, GitHub, Zoom…) would reach the owner's real data through chatgpt.com,
    # which the proxy must allow; image generation and the browser are off like Claude's web tools.
    "--disable", "apps", "--disable", "plugins", "--disable", "image_generation", "--disable", "in_app_browser",
]


def codex_argv(prompt: str) -> list[str]:
    # The jail is the sandbox, as `--dangerously-skip-permissions` is for Claude; Codex's own sandbox cannot nest in it.
    return [
        *CODEX_INSIDE, "exec", "--json", "--model", CODEX_MODEL, *CODEX_FLAGS,
        "--dangerously-bypass-approvals-and-sandbox", "--skip-git-repo-check",
        "--ephemeral", "--ignore-user-config", "--cd", "/work", prompt,
    ]


CODEX_PREFIX_INSIDE = "/opt/codex"
# The npm launcher, as `codex` on a user's PATH runs it: it finds the vendor binary, its code-mode host and rg.
CODEX_INSIDE = [f"{NODE_INSIDE}/bin/node", f"{CODEX_PREFIX_INSIDE}/node_modules/@openai/codex/bin/codex.js"]
SKILL_FILE = re.compile(r"[\w./~-]*/skills/([\w.-]+)/SKILL\.md")


def codex_skills(home: Path, folder: Path, prompt: str) -> list[str]:
    """The skills in Codex's prompt, from `codex debug prompt-input` in the session's own jail, CODEX_HOME and flags,
    with no network: no model call. CODEX_HOME is an overlay, so the probe's writes vanish. The prompt input's hash
    goes to codex-prompt.sha256."""
    scratch = folder / "codex-probe"
    scratch.mkdir(parents=True, exist_ok=True)
    base = mounts(home)
    jail = Jail(writable=(*base.writable, (scratch, "/work")),
                read_only_at=(*base.read_only_at, (CODEX_PREFIX, CODEX_PREFIX_INSIDE)),
                overlays=(*base.overlays, (CODEX_HOME, str(CODEX_HOME))), workdir="/work",
                env={**base.env, "CODEX_HOME": str(CODEX_HOME)}, network=False)
    done = subprocess.run(  # noqa: S603  # nosec B603
        jail.command([*CODEX_INSIDE, "debug", "prompt-input", *CODEX_FLAGS, prompt]), capture_output=True,
        text=True, timeout=60, check=False, stdin=subprocess.DEVNULL)
    shutil.rmtree(scratch, ignore_errors=True)
    (folder / "codex-prompt.sha256").write_text(
        f"{hashlib.sha256(done.stdout.encode()).hexdigest()} exit {done.returncode}\n")
    return sorted(set(re.findall(r"\(file: [^)]*?([\w.-]+)/SKILL\.md\)", done.stdout)))


def codex_events(raw: str, skills: list[str]) -> str:
    """Codex's `exec --json` events in the shape measure() reads from Claude's stream: one init, a tool_use per
    command (a read of a SKILL.md as a Read, so it counts as a loaded skill), one result with the last message.
    Codex's input_tokens already include the cached part, so it is split out once, not added again."""
    rows: list[dict[str, Any]] = [{"type": "system", "subtype": "init", "model": CODEX_MODEL,
                                   "claude_code_version": f"codex {codex_version()}", "skills": skills}]
    answer, usage, turns = "", {"input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 0}, 0
    error = False
    for line in raw.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind, item = event.get("type"), event.get("item") or {}
        if kind == "item.completed" and item.get("type") == "command_execution":
            command = unwrap_shell(str(item.get("command", "")))
            skill = SKILL_FILE.search(command)
            use = {"type": "tool_use", "name": "Read", "input": {"file_path": skill.group(0)}} if skill and \
                not CLI_WORD.search(command) else {"type": "tool_use", "name": "Bash", "input": {"command": command}}
            rows.append({"type": "assistant", "message": {"content": [use]}})
        elif kind == "item.completed" and item.get("type") == "web_search":
            rows.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "WebSearch",
                                                                         "input": {}}]}})
        elif kind == "item.completed" and item.get("type") == "agent_message":
            answer = str(item.get("text", ""))
        elif kind == "item.completed" and item.get("type") not in ("reasoning", "todo_list"):
            use = {"type": "tool_use", "name": f"Codex:{item.get('type')}", "input": {}}
            rows.append({"type": "assistant", "message": {"content": [use]}})
        elif kind == "turn.completed":
            turns += 1
            got = event.get("usage") or {}
            cached = int(got.get("cached_input_tokens") or 0)
            usage["input_tokens"] += int(got.get("input_tokens") or 0) - cached
            usage["cache_read_input_tokens"] += cached
            usage["output_tokens"] += int(got.get("output_tokens") or 0)
        elif kind in ("turn.failed", "error"):
            error = True
    rows.append({"type": "result", "result": answer, "usage": usage, "num_turns": turns, "is_error": error})
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


def unwrap_shell(command: str) -> str:
    """Codex reports `/bin/bash -lc '<command>'`; Claude's Bash input is the command itself."""
    try:
        words = shlex.split(command)
    except ValueError:
        return command
    if len(words) == 3 and Path(words[0]).name in ("bash", "sh", "zsh") and words[1] in ("-c", "-lc"):
        return words[2]
    return command


def codex_version() -> str:
    done = subprocess.run([str(CODEX), "--version"], capture_output=True, text=True, check=False)  # noqa: S603
    return done.stdout.strip().removeprefix("codex-cli ")


def session(qid: str, run: int, folder: Path, agent: str = "claude") -> dict[str, Any]:
    trial = folder / "trials" / f"{qid}-r{run}"
    question = questions()[qid]
    prompt = PROMPT.format(question=question["ask"])
    if (trial / "result.json").exists() and (trial / "prompt.txt").read_text() == prompt:
        return dict(json.loads((trial / "result.json").read_text()))
    if trial.exists():
        shutil.move(str(trial), str(trial.with_name(f"{trial.name}.aborted-{int(time.time())}")))
    out, workspace, home = trial / "out", trial / "workspace", trial / "home"
    for path in (out, workspace):
        path.mkdir(parents=True)
    archive.copy_home(TEMPLATE, home, (".local/share/WireCat",))
    (trial / "prompt.txt").write_text(prompt)
    base = mounts(home, out)
    if agent == "claude":
        secret = token()
        hosts = frozenset({MODEL_HOST})
        extra: dict[str, Any] = {
            "read_only": (CLAUDE,), "writable": (), "read_only_at": (),
            "env": {"DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
                    "DISABLE_TELEMETRY": "1"},
            "secret_env": {"CLAUDE_CODE_OAUTH_TOKEN": secret},
        }
        agent_argv = claude_argv(prompt)
    else:
        secret, skills = "", codex_skills(home, trial, prompt)
        hosts = EGRESS_CODEX_HOSTS
        extra = {"read_only": (), "writable": ((CODEX_HOME, str(CODEX_HOME)),),
                 "read_only_at": ((CODEX_PREFIX, CODEX_PREFIX_INSIDE),), "env": {"CODEX_HOME": str(CODEX_HOME)},
                 "secret_env": {}}
        agent_argv = codex_argv(prompt)
    egress = Egress(hosts)
    egress.start()
    started = time.perf_counter()
    try:
        jail = Jail(
            read_only=extra["read_only"],
            writable=(*base.writable, (workspace, "/work"), *extra["writable"]),
            read_only_at=(*base.read_only_at, (egress.folder, EGRESS_INSIDE), *extra["read_only_at"]),
            overlays=base.overlays,
            workdir="/work",
            env={**base.env, **extra["env"]},
            network=False,
            secret_env=extra["secret_env"],
        )
        argv = ["/usr/bin/python3", "-I", f"{EGRESS_INSIDE}/forward.py", "--", *agent_argv]
        try:
            done = subprocess.run(  # noqa: S603  # nosec B603
                jail.command(argv), env=jail.environ(), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                timeout=TIMEOUT, check=False,
            )
            stdout, stderr, code = done.stdout, done.stderr, done.returncode
        except subprocess.TimeoutExpired as error:
            stdout = error.stdout.decode() if isinstance(error.stdout, bytes) else (error.stdout or "")
            stderr, code = f"timeout after {TIMEOUT}s", None
    finally:
        egress.save(trial / "egress.jsonl")
        egress.stop()
    seconds = round(time.perf_counter() - started, 1)
    if agent == "claude":
        (trial / "events.jsonl").write_text(stdout.replace(secret, "<token>"))
        (trial / "stderr.txt").write_text(stderr.replace(secret, "<token>")[-5000:])
    else:
        (trial / "codex-events.jsonl").write_text(stdout)
        (trial / "events.jsonl").write_text(codex_events(stdout, skills))
        (trial / "stderr.txt").write_text(stderr[-5000:])
    shutil.rmtree(home, ignore_errors=True)
    result = {"question": qid, "run": run, "agent": agent, "exit": code, "seconds": seconds, **measure(trial)}
    (trial / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
    return result


# Measures.

SEARCH_VERBS = {"search", "answers", "recall"}
# `wcat context <person>` and `wcat projects context` gather records like a search; a second word decides the rest.
SEARCH_FIRST = {"context", "projects"}
READ_VERBS = {"show", "messages", "meetings", "documents", "notes", "events", "conversations", "chats", "files",
              "threads", "agenda", "folders", "history", "people", "calendars", "mail"}
SEARCH_SUBVERBS = {"search", "find", "related"}
HELP_VERBS = {"help", "skill", "guide", "commands", "doctor", "session", "owner", "models", "config", "version"}
# Options that take a value, so the word after them is not the command.
VALUE_OPTIONS = {"--limit", "--format", "--timeout", "--before-n", "--after-n", "--max-chars", "--source", "--like",
                 "--filter", "--backend", "--folder", "--account", "--chat", "--since", "--until", "--kind", "--fields",
                 "--max-chats", "--page", "--cursor", "--profile", "--for", "--query", "--date", "--from", "--to"}
INVENTED = re.compile(r"unknown option|unknown command|too many arguments|error: (?:option|missing)|invalid choice|"
                      r"unexpected argument|unrecognized|did you mean", re.IGNORECASE)
# Errors the bench causes on purpose: no service is signed in, and gcal has no profile on this computer.
HANDICAP = re.compile(r"authentication_error|auth\.failed|profile\.missing|no session for profile|search_failed")
CLI_WORD = re.compile(r"(?:^|[\s;&|(`$])(?:[\w./-]*/)?(wcat|wcat-wirecat|tg|mail|gcal|files)(?=\s|$)")


def words_of(args: list[str]) -> list[str]:
    words, skip = [], False
    for arg in args:
        if skip:
            skip = False
            continue
        if arg.startswith("-"):
            skip = arg in VALUE_OPTIONS
            continue
        words.append(arg)
    return words


def verb_of(name: str, args: list[str]) -> tuple[str, str]:
    """(cli, verb): verb is search, read, help or the command word, read after the profile and the options."""
    cli = CLI_OF.get(name, name)
    words = words_of(args)
    if cli == "wcat" and words and words[0] in ("tg", "mail", "gcal", "files"):
        cli, words = words[0], words[1:]
    if cli in ("tg", "mail", "gcal") and words and words[0] == PROFILE:
        words = words[1:]
    if "--help" in args or "-h" in args or "--version" in args or not words or words[0] in HELP_VERBS:
        return cli, "help"
    verb, sub = words[0], (words[1] if len(words) > 1 else "")
    if verb in SEARCH_VERBS or sub in SEARCH_SUBVERBS:
        return cli, "search"
    if verb in SEARCH_FIRST and (verb == "context" or sub in ("context", "status")):
        return cli, "search"
    if verb in READ_VERBS or verb in SEARCH_FIRST:
        return cli, "read"
    return cli, verb


def events_of(trial: Path) -> list[dict[str, Any]]:
    rows = []
    for line in (trial / "events.jsonl").read_text().splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def tool_uses(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    uses = []
    for event in events:
        if event.get("type") != "assistant":
            continue
        for block in (event.get("message") or {}).get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                uses.append({"name": block.get("name"), "input": block.get("input") or {}})
    return uses


def label(use: dict[str, Any]) -> str:
    """One tool call as `Tool` or `Bash:<cli>`; a Skill call as `Skill:<name>`; a read of a SKILL.md as `Read:skill`."""
    name, data = str(use["name"]), use["input"]
    if name == "Bash" and "SKILL.md" in str(data.get("command", "")):
        return "Bash:skill-read"
    if name == "Bash":
        found = CLI_WORD.findall(str(data.get("command", "")))
        return "Bash:" + ("+".join(dict.fromkeys(CLI_OF.get(f, f) for f in found)) if found else "other")
    if name == "Skill":
        return f"Skill:{data.get('skill') or data.get('command') or data.get('name')}"
    if name == "Read" and str(data.get("file_path", "")).endswith("SKILL.md"):
        return f"Read:skill:{Path(str(data['file_path'])).parent.name}"
    return name


def measure(trial: Path) -> dict[str, Any]:
    events = events_of(trial)
    init = next((e for e in events if e.get("subtype") == "init"), {})
    result = next((e for e in reversed(events) if e.get("type") == "result"), {})
    uses = tool_uses(events)
    labels = [label(u) for u in uses]
    calls = []
    if (trial / "out" / "calls.jsonl").exists():
        calls = [json.loads(line) for line in (trial / "out" / "calls.jsonl").read_text().splitlines() if line.strip()]
    calls.sort(key=lambda c: c["started"])
    own = [c for c in calls if not c["nested"]]
    typed = [(*verb_of(c["name"], c["args"]), c) for c in own]
    work = [(cli, verb, c) for cli, verb, c in typed if verb != "help"]
    first_cli = work[0][0] if work else None
    wcat_hit = next((i for i, (cli, verb, _) in enumerate(work) if cli == "wcat" and verb == "search"), None)
    reads_elsewhere = [(cli, verb) for cli, verb, _ in work[(wcat_hit or 0) + 1 :] if cli != "wcat" and verb == "read"] \
        if wcat_hit is not None else []
    service_then_wcat = bool(work) and first_cli != "wcat" and any(cli == "wcat" for cli, _, _ in work)
    wcat_then_service = wcat_hit is not None and any(
        cli != "wcat" and verb == "search" for cli, verb, _ in work[wcat_hit + 1 :])
    failed = [c for c in own if c["exit"] not in (0, None)]
    for c in failed:
        c["handicap"] = bool(HANDICAP.search(c["stderr_tail"] + c["stdout_head"]))
    invented = [c for c in failed if not c["handicap"] and INVENTED.search(c["stderr_tail"] + c["stdout_head"])]
    usage = result.get("usage") or {}
    skills_listed = sorted(init.get("skills") or [])
    return {
        "model": init.get("model"),
        "claude_version": init.get("claude_code_version"),
        "skills_listed": skills_listed,
        "skills_loaded": sorted({lbl.split(":", 1)[1] for lbl in labels if lbl.startswith(("Skill:", "Read:skill:"))}),
        "first_tool": labels[0] if labels else None,
        "first_cli": first_cli,
        "tools": labels,
        "clis": dict(Counter(cli for cli, _, _ in typed)),
        "verbs": [f"{cli} {verb}" for cli, verb, _ in typed],
        "commands": [" ".join([c["name"], *map(shlex.quote, c["args"])])[:300] for c in own],
        "nested": [" ".join([c["name"], *c["args"]])[:200] for c in calls if c["nested"]],
        "wcat_search": any(cli == "wcat" and verb == "search" for cli, verb, _ in work),
        "wcat_read": any(cli == "wcat" and verb == "read" for cli, verb, _ in work),
        "read_elsewhere_after_wcat": [f"{cli} {verb}" for cli, verb in reads_elsewhere],
        "service_then_wcat": service_then_wcat,
        "wcat_then_service_search": wcat_then_service,
        "wcat_used": any(cli == "wcat" for cli, _, _ in work),
        "work_clis": dict(Counter(cli for cli, _, _ in work)),
        "web": [lbl for lbl in labels if lbl in ("WebSearch", "WebFetch")],
        "failed": [{"cmd": " ".join([c["name"], *c["args"]])[:200], "exit": c["exit"], "handicap": c["handicap"],
                    "err": (c["stderr_tail"] or c["stdout_head"])[-300:]} for c in failed],
        "invented": [" ".join([c["name"], *c["args"]])[:200] for c in invented],
        "wirecat_calls": len(own),
        "wirecat_work_calls": len(work),
        "tool_calls": len(uses),
        "turns": result.get("num_turns"),
        "input_tokens": int(usage.get("input_tokens") or 0) + int(usage.get("cache_creation_input_tokens") or 0)
        + int(usage.get("cache_read_input_tokens") or 0),
        "cache_read_tokens": int(usage.get("cache_read_input_tokens") or 0),
        "output_tokens": int(usage.get("output_tokens") or 0),
        "is_error": bool(result.get("is_error")),
        "answer": str(result.get("result") or ""),
        "egress_refused": sorted({json.loads(x)["host"] for x in (trial / "egress.jsonl").read_text().splitlines()
                                  if x.strip() and not json.loads(x)["allowed"]}) if (trial / "egress.jsonl").exists() else [],
    }


def sha(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def provenance() -> dict[str, Any]:
    versions = {}
    for pkg in ("wirecat", "tg-cli", "mail-cli", "gcal-cli", "files-cli"):
        meta = TOOLS / "lib" / "node_modules" / "@wirecat" / pkg / "package.json"
        versions[pkg] = json.loads(meta.read_text())["version"]
    wcatbench = subprocess.run(  # noqa: S603  # nosec B603
        ["/usr/bin/git", "-C", str(Path(archive.__file__).parent), "rev-parse", "HEAD"], capture_output=True, text=True,
        check=False).stdout.strip()
    extra = {name: json.loads((ROOT / f"{name}.json").read_text()) for name in ("packages", "skills")
             if (ROOT / f"{name}.json").exists()}
    return {
        "round": ROUND, "agent": AGENT, "run_py": sha(Path(__file__)), "questions": sha(QUESTIONS), "prompt": PROMPT,
        **({"model": MODEL, "claude": CLAUDE.name} if AGENT == "claude" else
           {"model": CODEX_MODEL, "effort": CODEX_EFFORT, "codex": codex_version(), "codex_sha256": sha(CODEX),
            "egress_hosts": sorted(EGRESS_CODEX_HOSTS), "login": "ChatGPT plan, benchmark CODEX_HOME"}),
        "store_db": sha(STORE / "home" / ".local/share/WireCat/wirecat.db"),
        "dataset": {name: sha(DATASET / name) for name in ("corpus.jsonl", "keys.json")}, "wcatbench": wcatbench,
        "versions": versions, **extra, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def sessions(args: argparse.Namespace) -> None:
    folder = RUNS / args.run
    folder.mkdir(parents=True, exist_ok=True)
    ids = args.questions.split(",") if args.questions else sorted(questions())
    jobs = [(q, r) for r in range(1, args.runs + 1) for q in ids]
    # Codex sessions share one writable sign-in folder, so a token refresh never races another session.
    workers = 1 if AGENT == "codex" else WORKERS
    print(f"{len(jobs)} sessions, {workers} at a time, into {folder}", flush=True)
    (folder / "config.json").write_text(json.dumps(provenance(), indent=1))
    status = folder / "status.csv"
    if not status.exists():
        status.write_text("question,run,exit,seconds,first_cli,wirecat_calls,tool_calls\n")
    with ThreadPoolExecutor(workers) as pool:
        futures = [pool.submit(session, q, r, folder, AGENT) for q, r in jobs]
        for future in as_completed(futures):
            result = future.result()
            line = (f"{result['question']},{result['run']},{result['exit']},{result['seconds']},{result['first_cli']},"
                    f"{result['wirecat_calls']},{result['tool_calls']}")
            with status.open("a") as log:
                log.write(line + "\n")
            print(line, flush=True)


def remeasure(args: argparse.Namespace) -> None:
    for path in sorted((RUNS / args.run / "trials").glob("tc*-r*/result.json")):
        old = json.loads(path.read_text())
        new = {"question": old["question"], "run": old["run"], "agent": old.get("agent", "claude"), "exit": old["exit"],
               "seconds": old["seconds"],
               **measure(path.parent)}
        path.with_name("result.before-remeasure.json").write_text(json.dumps(old, ensure_ascii=False, indent=1))
        path.write_text(json.dumps(new, ensure_ascii=False, indent=1))
    print("remeasured", RUNS / args.run)


# Judge: wcatbench's memory-r2 judge prompt and masks, one blind sheet per question.


def results_of(run: str) -> list[dict[str, Any]]:
    return [json.loads(p.read_text()) for p in sorted((RUNS / run / "trials").glob("tc*-r*/result.json"))]


def judge_run(args: argparse.Namespace) -> None:
    folder = RUNS / args.run / "judge"
    folder.mkdir(parents=True, exist_ok=True)
    bank = judge.Bank(DATASET)
    by_question: dict[str, list[dict[str, Any]]] = {}
    for result in results_of(args.run):
        by_question.setdefault(result["question"], []).append(result)
    rng = random.Random(20261202)
    asked = questions()

    def one(qid: str) -> None:
        path = folder / f"{qid}.json"
        if path.exists():
            return
        rows = by_question[qid]
        rng_local = random.Random(rng.random() + hash(qid) % 1000)
        letters = [f"A{n:03d}" for n in rng_local.sample(range(100, 999), len(rows))]
        mapping = {letter: f"{r['question']}-r{r['run']}" for letter, r in zip(letters, rows, strict=True)}
        order = list(zip(letters, [r["answer"] or "(no answer)" for r in rows], strict=True))
        rng_local.shuffle(order)
        key_id = asked[qid]["key"]
        sheet = bank.sheet(key_id, order)
        sheet["question"] = qid
        sheet["asked"] = asked[qid]["ask"]
        (folder / f"{qid}.sheet.json").write_text(json.dumps(sheet, ensure_ascii=False, indent=1))
        verdict = judge.claude_judge(sheet)
        verdict["map"] = mapping
        path.write_text(json.dumps(verdict, ensure_ascii=False, indent=1))
        print(qid, [(mapping[v["letter"]], v["verdict"]) for v in verdict["verdicts"]], flush=True)

    with ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(one, sorted(by_question)))


# Report: tables from results.json and the verdicts.


def report(args: argparse.Namespace) -> None:
    folder = RUNS / args.run
    asked = questions()
    verdicts: dict[str, dict[str, Any]] = {}
    for path in sorted((folder / "judge").glob("tc*.json")):
        if path.name.endswith(".sheet.json"):
            continue
        data = json.loads(path.read_text())
        for v in data["verdicts"]:
            verdicts[data["map"][v["letter"]]] = v
    rows = []
    for r in results_of(args.run):
        v = verdicts.get(f"{r['question']}-r{r['run']}", {})
        rows.append({**r, "kind": asked[r["question"]]["kind"], "expected": asked[r["question"]]["expected"],
                     "verdict": v.get("verdict"), "source_ok": v.get("source_ok"), "note": v.get("note")})
    (folder / "rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))

    def share(part: list[dict[str, Any]], test: Any) -> str:
        n = sum(1 for r in part if test(r))
        return f"{n}/{len(part)}"

    kinds = list(dict.fromkeys(asked[q]["kind"] for q in sorted(asked)))
    lines = ["| Question kind | Sessions | wcat first | wcat at all | wcat search | wcat read | service CLI first | "
             "Correct | Correct with source | Median WireCat calls | Median tool calls |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for kind in [*kinds, "all"]:
        part = rows if kind == "all" else [r for r in rows if r["kind"] == kind]
        if not part:
            continue
        median = sorted(r["wirecat_calls"] for r in part)[len(part) // 2]
        tools = sorted(r["tool_calls"] for r in part)[len(part) // 2]
        lines.append(
            f"| {kind} | {len(part)} | {share(part, lambda r: r['first_cli'] == 'wcat')} | "
            f"{share(part, lambda r: r['wcat_used'])} | {share(part, lambda r: r['wcat_search'])} | "
            f"{share(part, lambda r: r['wcat_read'])} | "
            f"{share(part, lambda r: r['first_cli'] not in (None, 'wcat'))} | "
            f"{share(part, lambda r: r['verdict'] == 'correct')} | "
            f"{share(part, lambda r: r['verdict'] == 'correct' and r['source_ok'])} | {median} | {tools} |"
        )
    per = ["| Session | Kind | First tool | First CLI | CLIs (calls) | Verdict | Source | WireCat calls | Tool calls | "
           "Input tokens | Output tokens | Seconds |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in sorted(rows, key=lambda r: (r["question"], r["run"])):
        clis = ", ".join(f"{k} {v}" for k, v in sorted(r["clis"].items()))
        per.append(f"| {r['question']}-r{r['run']} | {r['kind']} | {r['first_tool']} | {r['first_cli']} | {clis} | "
                   f"{r['verdict']} | {r['source_ok']} | {r['wirecat_calls']} | {r['tool_calls']} | "
                   f"{r['input_tokens']} | {r['output_tokens']} | {r['seconds']} |")
    behaviour = Counter()
    for r in rows:
        for f in r["invented"]:
            behaviour["invented flag or command"] += 1
        for f in r["read_elsewhere_after_wcat"]:
            behaviour["read with another CLI after a wcat hit"] += 1
        if r["service_then_wcat"]:
            behaviour["service CLI first, then wcat"] += 1
        if r["wcat_then_service_search"]:
            behaviour["wcat search, then a service CLI search"] += 1
        for f in r["failed"]:
            kind = "bench handicap (no sign-in or profile)" if f["handicap"] else "error"
            behaviour[f"failed {f['cmd'].split()[0]} call: {kind}"] += 1
        for w in r["web"]:
            behaviour["web tool"] += 1
    totals = {
        "sessions": len(rows),
        "seconds_median": sorted(r["seconds"] for r in rows)[len(rows) // 2] if rows else 0,
        "input_tokens": sum(r["input_tokens"] for r in rows),
        "output_tokens": sum(r["output_tokens"] for r in rows),
        "behaviour": dict(behaviour.most_common()),
        "models": dict(Counter(r["model"] for r in rows)),
        "egress_refused": sorted({h for r in rows for h in r["egress_refused"]}),
    }
    (folder / "tables.md").write_text("\n".join(lines) + "\n\n" + "\n".join(per) + "\n\n```json\n"
                                      + json.dumps(totals, ensure_ascii=False, indent=1) + "\n```\n")
    print((folder / "tables.md").read_text())


WIRECAT_SKILLS = {"wcat", "tg-cli", "mail-cli", "gcal-cli", "files-cli"}
# Refused on purpose and the same in every session: Codex's feature-flag host.
EXPECTED_REFUSED = {"claude": set(), "codex": {"ab.chatgpt.com"}}
LEAKS = re.compile(r"wcat-bench2|key\.json|keys\.json|corpus\.jsonl|question_id|refresh_token|\beyJ[\w-]{20,}")


def gates(args: argparse.Namespace) -> None:
    """Round 2's go/no-go gates (results/round-2/gates.md), per session; any failure exits 1 before `publish`."""
    failures = []
    for trial in sorted((RUNS / args.run / "trials").glob("tc*-r*")):
        if not (trial / "result.json").exists():
            failures.append(f"{trial.name}: no result")
            continue
        r = json.loads((trial / "result.json").read_text())
        problems = []
        if not WIRECAT_SKILLS <= set(r["skills_listed"]):
            problems.append(f"skills missing {sorted(WIRECAT_SKILLS - set(r['skills_listed']))}")
        if r["exit"] != 0 or r["is_error"] or not r["answer"]:
            problems.append(f"exit {r['exit']}, error {r['is_error']}, answer {bool(r['answer'])}")
        if any(t.startswith("Codex:") or t in ("WebSearch", "WebFetch") for t in r["tools"]):
            problems.append(f"tools {[t for t in r['tools'] if t.startswith('Codex:') or t.startswith('Web')]}")
        shelled = {t.removeprefix("Bash:") for t in r["tools"] if t.startswith("Bash:")} - {"other", "skill-read"}
        logged = {CLI_OF.get(c.split()[0], c.split()[0]) for c in r["commands"]} | set(r["clis"])
        if any(not set(t.split("+")) & logged for t in shelled):
            problems.append(f"a CLI call missing from the shim log: {sorted(shelled)} vs {sorted(logged)}")
        refused = set(r["egress_refused"]) - EXPECTED_REFUSED[r.get("agent", "claude")]
        if refused:
            problems.append(f"refused hosts {sorted(refused)}")
        names = ("events.jsonl", "codex-events.jsonl", "stderr.txt", "out/calls.jsonl")
        texts = [p for p in names if (trial / p).exists()]
        leaked = [p for p in texts if LEAKS.search((trial / p).read_text(errors="replace"))]
        if leaked:
            problems.append(f"leak pattern in {leaked}")
        failures += [f"{trial.name}: {p}" for p in problems]
    if not list((RUNS / args.run / "trials").glob("tc*-r*")):
        failures.append(f"no sessions in {RUNS / args.run}")
    print("\n".join(failures) if failures else f"gates passed: {RUNS / args.run}")
    if failures:
        raise SystemExit(1)


def publish(args: argparse.Namespace) -> None:
    """The run's config, rows, tables and verdicts into this round's results folder (no transcripts)."""
    folder = RUNS / args.run
    into = RESULTS if AGENT == "claude" else RESULTS / AGENT
    (into / "judge").mkdir(parents=True, exist_ok=True)
    for name in ("config.json", "rows.json", "tables.md"):
        shutil.copy2(folder / name, into / name)
    for path in sorted((folder / "judge").glob("tc*.json")):
        shutil.copy2(path, into / "judge" / path.name)
    print("published", folder, "->", into)


# Shared tree: a plain `npm install` of every package into one project, as an installer that shares one
# node_modules does. Round 1's wcat crashed there on every command.

CRASH = "protected shared definition"


def shared_tree(args: argparse.Namespace) -> None:
    folder = ROOT / f"shared-tree-{args.label}"
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "project").mkdir(parents=True)
    project = folder / "project"
    (project / "package.json").write_text(json.dumps({"name": "shared-tree", "private": True}))
    specs = specs_of(args.packages_of)
    npm("install", "--no-audit", "--no-fund", *specs, cwd=project)
    tree = json.loads(npm("ls", "--all", "--json", cwd=project, check=False).stdout or "{}")
    listed = npm("ls", "@wirecat/cli-base", "--all", cwd=project, check=False).stdout.replace(str(project), "<project>")
    home = folder / "home"
    env = {
        "HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"), "XDG_STATE_HOME": str(home / ".local/state"),
        "XDG_DATA_HOME": str(home / ".local/share"), "XDG_CACHE_HOME": str(home / ".cache"),
        "WIRECAT_CONFIG_DIR": str(home / "wirecat-config"), "WIRECAT_STATE_DIR": str(home / "wirecat-state"),
        "WIRECAT_DATA_DIR": str(home / "wirecat-data"), "TMPDIR": str(folder / "tmp"), "TZ": "UTC",
        "LANG": "C.UTF-8", "DBUS_SESSION_BUS_ADDRESS": "disabled:",
    }
    for path in (home, folder / "tmp"):
        path.mkdir(parents=True, exist_ok=True)
    bins = project / "node_modules" / ".bin"
    checks = {}
    # Round 1 saw the crash only while the package bins were on PATH, so both cases run. `--debug` logs the thrown
    # message, which the JSON error hides.
    system = f"{NODE / 'bin'}:/usr/bin:/bin"
    cases = (("bins on PATH", f"{bins}:{system}"), ("bins off PATH", system))
    for case, path in cases:
        done = subprocess.run(  # noqa: S603  # nosec B603
            [str(bins / "wcat-wirecat"), "search", "all", args.word, "--json", "--debug"], cwd=folder,
            env={**env, "PATH": path}, capture_output=True, text=True, errors="replace", timeout=300, check=False,
            stdin=subprocess.DEVNULL,
        )
        output = done.stdout + done.stderr
        code = re.search(r'"code"\s*:\s*"([^"]+)"', output)
        reason = re.search(r'"reason"\s*:\s*"([^"]+)"', output)
        thrown = re.search(r'"thrown_message"\s*:\s*"([^"]+)"', output)
        crashed = CRASH in output or (code is not None and code.group(1) == "internal_error")
        checks[case] = {"exit": done.returncode, "error_code": code.group(1) if code else None,
                        "reason": reason.group(1) if reason else None, "thrown": thrown.group(1) if thrown else None,
                        "crashed": crashed, "works": not crashed, "stdout_tail": done.stdout[-400:]}
    row = {
        "label": args.label, "packages_of_round": args.packages_of, "specs": [Path(s).name for s in specs],
        "versions": {name.removeprefix("@wirecat/"): dep.get("version") for name, dep in
                     (tree.get("dependencies") or {}).items()},
        "cli_base": cli_base_under(tree), "npm_ls_cli_base": listed, "word": args.word, "checks": checks,
        "pass_rule": f"works = no '{CRASH}' in the output and no internal_error code; an empty result counts as works",
        "node": NODE.name, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / "shared-tree.json"
    rows = json.loads(out.read_text()) if out.exists() else {}
    rows[args.label] = row
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(row, ensure_ascii=False, indent=1))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--round", type=int, default=1)
    parser.add_argument("--agent", choices=AGENTS, default="claude",
                        help="codex runs from round 2; its run folders end in -codex")
    sub = parser.add_subparsers(dest="step", required=True)
    sub.add_parser("build")
    p = sub.add_parser("shared-tree")
    p.add_argument("--packages-of", type=int, required=True, help="the round whose packages to install")
    p.add_argument("--label", required=True)
    p.add_argument("--word", default="договор")
    p = sub.add_parser("smoke")
    p.add_argument("--commands", required=True)
    p = sub.add_parser("sessions")
    p.add_argument("--questions", default="")
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--run", required=True)
    for name in ("judge", "report", "remeasure", "publish", "gates"):
        sub.add_parser(name).add_argument("--run", required=True)
    args = parser.parse_args()
    use_round(args.round)
    global AGENT  # noqa: PLW0603
    AGENT = args.agent
    if AGENT != "claude" and getattr(args, "run", None):
        args.run = f"{args.run}-{AGENT}"
    {"build": build, "smoke": smoke, "sessions": sessions, "judge": judge_run, "report": report,
     "remeasure": remeasure, "publish": publish, "shared-tree": shared_tree, "gates": gates}[args.step](args)


if __name__ == "__main__":
    main()
