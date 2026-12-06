#!/usr/bin/env python3
"""Search replay gate: the agents' saved `wcat search all` calls, replayed without a model on a slice of the v3
synthetic corpus, baseline build against candidate build. The pass rule is THRESHOLDS.md beside this file.

  gate.py run --baseline 3.10.33 --candidate 3.10.34               two npm releases
  gate.py run --baseline 3.10.33 --candidate /path/to/wirecat       a local wcat checkout, built (dist/)
  gate.py run --baseline 3.10.33 --candidate 3.10.33 --cli-core /path/to/cli-core
                                                                    a released wcat with a local cli-core build in place

Steps, each resumable: install the builds, build the store once per builder and slice (imports.json, then sync until
nothing is left), replay every call per build on a copy of the store, check. Exit 0 = pass, 1 = fail, 3 = error.
Cache: $WIRECAT_REPLAY_GATE_CACHE, else ~/.cache/wirecat-replay-gate. Standard library only.
"""

from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import html
import json
import os
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLICE = HERE / "slice"
NATIVE = SLICE / "native"
SESSIONS = SLICE / "sessions.jsonl"
ANSWERS = SLICE / "answers.json"
RUNNER = HERE / "runner.mjs"
CACHE = Path(os.environ.get("WIRECAT_REPLAY_GATE_CACHE") or Path.home() / ".cache" / "wirecat-replay-gate")
# The store is built once by pinned tools, so every build replays the same records and vectors.
BUILDER = HERE / "builder.json"
GROUPS = ["dev-right", "dev-wrong", "audit-exact", "audit-para"]
PERSON_SHARE = 0.05
GROUP_SLACK = 1
FIRST_K = (1, 2, 3)
PAGE_CAP = 12_288
SYNC_RUNS = 200
HIT = re.compile(r"^([a-z]+:\S+) · ([a-z]+) · (.*)")
WORDS = re.compile(r"[0-9a-z]+")
JSON_ESCAPE = re.compile(r"\\[nrt]")
NAME_WORD = re.compile(r"\w{3,}")


def say(text: str) -> None:
    print(f"[gate {datetime.now().strftime('%H:%M:%S')}] {text}", flush=True)


def env_for(home: Path, tz: str, tools: Path | None = None) -> dict[str, str]:
    node = shutil.which("node")
    if not node:
        sys.exit("node is not on PATH")
    # Only the pinned tools and node: a CLI installed on this machine must never import into the store.
    path = [str(tools)] if tools else []
    return {
        "PATH": ":".join([*path, str(Path(node).parent), "/usr/bin", "/bin"]),
        "HOME": str(home),
        "XDG_CONFIG_HOME": f"{home}/.config",
        "XDG_DATA_HOME": f"{home}/.local/share",
        "XDG_STATE_HOME": f"{home}/.local/state",
        "XDG_CACHE_HOME": f"{home}/.cache",
        # A moved HOME does not hide the keyring: D-Bus reaches it. The gate needs no sign-in.
        "DBUS_SESSION_BUS_ADDRESS": "disabled:",
        "TZ": tz,
        "LANG": "C.UTF-8",
    }


def git_head(path: Path) -> str:
    done = subprocess.run(["git", "-C", str(path), "rev-parse", "--short=10", "HEAD"], capture_output=True, text=True)
    return done.stdout.strip() or hashlib.sha256(str(path).encode()).hexdigest()[:10]


# Builds


def install(spec: str, cli_core: Path | None = None) -> tuple[str, Path]:
    """A build's label and its wcat package folder (the one holding dist/program.js)."""
    if Path(spec).is_dir():
        if cli_core:
            sys.exit("--cli-core goes with an npm version, not a local wcat folder")
        package = Path(spec).resolve()
        if not (package / "dist/program.js").exists():
            sys.exit(f"{package}/dist/program.js is missing: build wcat first (pnpm build)")
        # The built code, not the commit, names the build: a rebuild under one commit is a new build. cli-core is not
        # bundled into dist, so the cli-core it loads names the build too.
        return f"local-{git_head(package)}-{dist_hash(package)}+core-{cli_core_id(package)}", package
    if not re.fullmatch(r"\d+\.\d+\.\d+(-[0-9A-Za-z.]+)?", spec):
        sys.exit(f"{spec}: neither an npm version of @wirecat/wirecat nor a wcat folder")
    npm = CACHE / "builds" / f"wcat-{spec}"
    package = npm / "node_modules/@wirecat/wirecat"
    if not package.exists():
        npm.mkdir(parents=True, exist_ok=True)
        (npm / "package.json").write_text('{"private": true}\n')
        say(f"npm install @wirecat/wirecat@{spec}")
        subprocess.run(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error", f"@wirecat/wirecat@{spec}"],
                       cwd=npm, check=True)
    if not cli_core:
        return f"wcat-{spec}", package
    core = cli_core.resolve()
    if not (core / "dist").exists():
        sys.exit(f"{core}/dist is missing: build cli-core first (pnpm build)")
    label = f"wcat-{spec}+core-{git_head(core)}-{dist_hash(core)}"
    overlay = CACHE / "builds" / label
    if not overlay.exists():
        # Hard links: the npm tree costs no second copy; only the cli-core entry is replaced.
        subprocess.run(["cp", "-al", str(npm), str(overlay)], check=True)
        shutil.rmtree(overlay / "node_modules/@wirecat/cli-core")
    target = overlay / "node_modules/@wirecat/cli-core"
    target.unlink(missing_ok=True)
    target.symlink_to(core)
    return label, overlay / "node_modules/@wirecat/wirecat"


def dist_hash(package: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in (package / "dist").rglob("*") if p.is_file()):
        digest.update(str(path.relative_to(package)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()[:8]


def cli_core_folder(package: Path) -> tuple[str, Path] | None:
    """The cli-core version and folder a build really loads, as Node resolves it from wcat."""
    found = subprocess.run(
        ["node", "-e", "const r=require('module').createRequire(process.argv[1]+'/package.json');"
         "const p=r.resolve('@wirecat/cli-core/package.json');"
         "console.log(require(p).version+' '+require('fs').realpathSync(require('path').dirname(p)))",
         str(package)], capture_output=True, text=True)
    version, _, folder = found.stdout.strip().partition(" ")
    return (version, Path(folder)) if version else None


def cli_core_id(package: Path) -> str:
    found = cli_core_folder(package)
    if not found:
        sys.exit(f"{package}: node cannot resolve @wirecat/cli-core from it: install wcat's dependencies first")
    version, folder = found
    return f"{version}-{dist_hash(folder)}"


def cli_core_of(package: Path) -> str:
    """The cli-core version a build really loads and whether it is a local checkout."""
    found = cli_core_folder(package)
    if not found:
        return "unresolved"
    version, folder = found
    # The folder is not printed: reports are published, and a local path shows the machine's layout.
    return f"{version} ({'npm' if Path(folder).is_relative_to(CACHE.resolve()) else 'local'})"


# Store


def slice_hash() -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in NATIVE.rglob("*") if p.is_file()):
        digest.update(str(path.relative_to(NATIVE)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def last_json(text: str) -> dict:
    for line in reversed(text.strip().splitlines()):
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    return {}


def install_builder() -> tuple[str, Path]:
    spec = BUILDER.read_bytes()
    label = f"builder-{hashlib.sha256(spec).hexdigest()[:10]}"
    prefix = CACHE / "builds" / label
    if not (prefix / "node_modules/.bin/wcat-wirecat").exists():
        prefix.mkdir(parents=True, exist_ok=True)
        (prefix / "package.json").write_bytes(spec)
        say(f"npm install the store builder ({BUILDER.name}) into {prefix}")
        subprocess.run(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"], cwd=prefix, check=True)
    return label, prefix / "node_modules/.bin"


def wcat_cli(tools: Path, home: Path, args: list[str], tz: str = "UTC") -> tuple[int, dict]:
    done = subprocess.run([str(tools / "wcat-wirecat"), "--wcat-dispatch", *args, "--json"], cwd=NATIVE,
                          env=env_for(home, tz, tools), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          timeout=7200)
    reply = last_json(done.stdout)
    if done.returncode and not reply:
        lines = [ln for ln in (done.stderr + "\n" + done.stdout).splitlines() if ln.strip() and "progress" not in ln]
        reply = {"error": (lines[-1] if lines else "")[-400:]}
    return done.returncode, reply


def filled(entry: dict) -> list[str]:
    path = str(NATIVE / entry["path"]) if entry.get("path") else ""
    command = [str(c).replace("{profile}", str(entry.get("profile") or "")).replace("{path}", path)
               for c in entry["command"]]
    return command[1:] if command[0] == "wcat" else command


def left_of(reply: dict) -> int:
    item = reply.get("item") if isinstance(reply.get("item"), dict) else {}
    parts = [p for p in [item, *(v for v in item.values() if isinstance(v, dict))] if "left" in p]
    if not parts:
        # A reply in a shape this does not know would read as "nothing left" and stop on a half-embedded store.
        sys.exit(f"no `left` in the reply: {json.dumps(reply)[:300]}")
    return sum(int(p["left"]) for p in parts if isinstance(p["left"], int | float))


def tag_review_only(code: int, reply: dict) -> bool:
    """files-cli exits 1 when vault tags differ only by case; the notes are stored and the tags wait for review."""
    item = reply.get("item") if isinstance(reply.get("item"), dict) else {}
    failed = {str(f.get("reason_id") or f.get("code")) for f in item.get("failed") or [] if isinstance(f, dict)}
    return bool(code and failed and failed <= {"tag-review.required"})


def store(models: Path | None, engines: Path | None) -> Path:
    """The slice imported by the pinned builder, embedded until nothing is left. Built once per builder and slice."""
    label, package = install_builder()
    root = CACHE / "stores" / f"{label}-{slice_hash()}"
    home = root / "home"
    if (root / "built.json").exists():
        return home
    entries = [e for e in json.loads((NATIVE / "imports.json").read_text()) if e.get("command")]
    imported = root / "imported"
    started = time.time()
    if imported.exists():
        # Embedding resumes where it stopped; only a cut import is unsafe to repeat.
        say(f"store: imports done before, embedding goes on in {root}")
    else:
        import_all(root, home, label, package, entries, models, engines)
        imported.touch()
    embed(home, package, entries)
    built = {"builder": label, "slice": slice_hash(), "imports": len(entries), "seconds": round(time.time() - started),
             "at": datetime.now(UTC).isoformat()}
    (root / "built.json").write_text(json.dumps(built, indent=1) + "\n")
    say(f"store built in {built['seconds']} s: {root}")
    return home


def import_all(root: Path, home: Path, label: str, package: Path, entries: list[dict], models: Path | None,
               engines: Path | None) -> None:
    if root.exists():
        # An import cut halfway holds half its records, and running it again doubles them.
        say(f"{root} holds a partly imported store; importing again")
        shutil.rmtree(root)
    data = home / ".local/share/WireCat"
    data.mkdir(parents=True)
    if engines:
        shutil.copytree(engines, data / "engines", symlinks=True)
    if models:
        shutil.copytree(models, data / "models", symlinks=True, copy_function=os.link)
    code, reply = wcat_cli(package, home, ["models", "download", "embeddinggemma"])
    if code:
        sys.exit(f"models download failed: {json.dumps(reply)[:300]}")
    status = root / "status.csv"
    say(f"store: {len(entries)} imports with {label}; status {status}")
    started = time.time()
    with status.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "status", "detail", "time"])
        for n, entry in enumerate(entries, 1):
            want = entry.get("repeat_until") or {}
            for _ in range(int(entry.get("max_runs") or 1000) if want else 1):
                code, reply = wcat_cli(package, home, filled(entry))
                item = reply.get("item") if isinstance(reply.get("item"), dict) else {}
                if code or not want or all(item.get(k) == v for k, v in want.items()):
                    break
            ok = not code or tag_review_only(code, reply)
            writer.writerow([f"{n:04d}:{entry.get('kind')}:{entry.get('path') or '-'}", "done" if ok else "failed",
                             json.dumps(reply)[:300], datetime.now(UTC).isoformat()])
            handle.flush()
            if n % 10 == 0 or n == len(entries):
                say(f"store: {n}/{len(entries)} imports in {time.time() - started:.0f} s")
            if not ok:
                sys.exit(f"import {n} failed: {' '.join(filled(entry))[:200]}: {json.dumps(reply)[:300]}")
    # An import builds no conversations: a messenger CLI builds them only through `conversations rebuild`.
    for cli, profile in chats_of(entries):
        code, reply = wcat_cli(package, home, [cli, profile, "conversations", "rebuild"])
        if code and not str(reply.get("error") or "").startswith(f"{cli}: finished, but"):
            sys.exit(f"{cli} {profile} conversations rebuild exited {code}: {json.dumps(reply)[:300]}")


def chats_of(entries: list[dict]) -> list[tuple[str, str]]:
    return sorted({(e["command"][0], e["profile"]) for e in entries
                   if e["command"][0] in ("tg", "slk") and e.get("profile")})


def embed(home: Path, package: Path, entries: list[dict]) -> None:
    """Each run embeds a share and says what is left; `left` may be a count or true."""
    embeds = [["tg", p, "conversations", "embed", "--timeout", "30m"] for c, p in chats_of(entries) if c == "tg"]
    for command in [*embeds, ["sync", "--timeout", "30m"]]:
        for runs in range(1, SYNC_RUNS + 1):
            code, reply = wcat_cli(package, home, command)
            if code and not tag_review_only(code, reply):
                sys.exit(f"{' '.join(command[:3])} exited {code}: {json.dumps(reply)[:300]}")
            left = left_of(reply)
            say(f"store: {' '.join(command[:-2])} run {runs}, {left} parts left")
            if not left:
                break
        else:
            sys.exit(f"{' '.join(command[:3])} still had work after {SYNC_RUNS} runs")


# Replay


def sessions() -> list[dict]:
    return [json.loads(line) for line in SESSIONS.read_text().splitlines() if line.strip()]


def replay(label: str, package: Path, store_home: Path, workers: int) -> Path:
    # Pages depend on the store and, with the clock not frozen, on the day ("last week" moves).
    key = f"{store_home.parent.name}/{datetime.now(UTC).date()}/{label}"
    out = CACHE / "runs" / f"{key}.jsonl"
    home = CACHE / "homes" / key
    data = home / ".local/share/WireCat"
    if not (data / "wirecat.db").exists():
        data.mkdir(parents=True, exist_ok=True)
        source = store_home / ".local/share/WireCat"
        for name in ("models", "engines"):
            if (source / name).exists() and not (data / name).exists():
                (data / name).symlink_to(source / name)
        for name in (".config", ".local/state"):
            if (store_home / name).exists() and not (home / name).exists():
                shutil.copytree(store_home / name, home / name, symlinks=True)
        # A read-only backup copy: a build that migrates the schema changes only its own copy.
        subprocess.run(["sqlite3", "-readonly", str(source / "wirecat.db"), f".backup {data / 'wirecat.db'}"],
                       check=True)
    calls = sorted({c for s in sessions() for c in s["calls"]})
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(line)["call"] for line in out.read_text().splitlines()} if out.exists() else set()
    todo = [c for c in calls if c not in done]
    say(f"replay {label}: {len(todo)} calls to run, {len(done)} done; writing {out}")
    if not todo:
        return out
    env = env_for(home, "Europe/London")
    shards = []
    procs = []
    for n in range(workers):
        part = out.parent / f"{label}.calls{n}.json"
        part.write_text(json.dumps([[c, shlex.split(c)[1:]] for c in todo[n::workers]]))
        shard = out.parent / f"{label}.part{n}.jsonl"
        shards.append(shard)
        procs.append(subprocess.Popen(["node", str(RUNNER), str(package), str(part), str(shard)], env=env))
    codes = [p.wait() for p in procs]
    with out.open("a") as handle:
        for shard in shards:
            if shard.exists():
                handle.write(shard.read_text())
                shard.unlink()
    for n in range(workers):
        (out.parent / f"{label}.calls{n}.json").unlink(missing_ok=True)
    if any(codes):
        sys.exit(f"replay {label}: a runner exited {codes}; run again to resume")
    return out


# Check


def words(text: str) -> str:
    return " ".join(WORDS.findall(JSON_ESCAPE.sub(" ", html.unescape(text)).casefold()))


def runs_of(text: str, n: int = 6) -> set[str]:
    found = words(text).split()
    return {" ".join(found[i : i + n]) for i in range(len(found) - n + 1)}


def seen(page: str, answer: dict) -> bool:
    from urllib.parse import unquote

    low = unquote(page).casefold()
    return any(m in low for m in answer["marks"]) or bool(set(answer["runs"]) & runs_of(page))


def hits(page: str) -> list[re.Match]:
    return [m for m in (HIT.match(line) for line in page.splitlines()) if m][:10]


def measure(rows: dict[str, dict]) -> dict:
    answers = json.loads(ANSWERS.read_text())
    wanted = {c for s in sessions() for c in s["calls"]}
    rows = {c: r for c, r in rows.items() if c in wanted}
    if len(rows) < len(wanted):
        sys.exit(f"{len(wanted) - len(rows)} calls have no replayed page; run again to resume")
    with_page = [r for r in rows.values() if r["exit"] == 0]
    if len(with_page) < len(rows) * 3 // 4:
        # A build that cannot run (a wcat and cli-core that refuse each other) is an error, not a search result.
        first_error = next(str(r["exit"]) for r in rows.values() if r["exit"] != 0)
        sys.exit(f"{len(rows) - len(with_page)} of {len(rows)} calls failed, e.g. {first_error[:200]}")
    if sum(1 for r in with_page if not hits(r["out"])) > len(with_page) // 4:
        # A changed line format would read as zero person cards and pass check 1.
        sys.exit("over a quarter of the pages have no hit line this gate can read: did the page format change?")
    groups = {}
    for group in GROUPS:
        members = [s for s in sessions() if s["group"] == group]
        found = [s["id"] for s in members
                 if any(seen(rows.get(c, {}).get("out", ""), answers[a]) for c in s["calls"] for a in s["answers"])]
        groups[group] = {"n": len(members), "seen": len(found), "ids": found}
    # An agent stops early: what counts is what its first calls showed, and whether the newest record (a later
    # correction) was among it. Counting any call anywhere hid a lost correction (cli-core #3779).
    first = {k: set() for k in FIRST_K}
    newest = {k: set() for k in FIRST_K}
    corrected = set()
    for s in sessions():
        pages = [rows[c]["out"] for c in s["calls"]]
        latest = max(s["answers"], key=lambda a: datetime.fromisoformat(answers[a]["timestamp"]))
        if len({answers[a]["timestamp"] for a in s["answers"]}) > 1:
            corrected.add(s["id"])
        for k in FIRST_K:
            if any(seen(p, answers[a]) for p in pages[:k] for a in s["answers"]):
                first[k].add(s["id"])
            if any(seen(p, answers[latest]) for p in pages[:k]):
                newest[k].add(s["id"])
    pages = [r["out"] for r in rows.values()]
    unnamed = 0
    crowded = 0
    for call, row in rows.items():
        query = set(NAME_WORD.findall(" ".join(shlex.split(call)[3:4]).casefold()))
        page = hits(row["out"])
        if any(m.group(2) == "person" and not query & set(NAME_WORD.findall(m.group(3).split(" · ")[0].casefold()))
               for m in page):
            unnamed += 1
        kinds = collections.Counter(m.group(2) for m in page)
        crowded += bool(kinds) and max(kinds.values()) >= 6
    return {
        "calls": len(rows),
        "groups": groups,
        "first": first,
        "newest": newest,
        "corrected": corrected,
        "unnamed_person_pages": unnamed,
        "errors": sum(1 for r in rows.values() if r["exit"] != 0),
        "pages_over_cap": sum(1 for p in pages if len(p.encode()) > PAGE_CAP),
        "max_page_bytes": max((len(p.encode()) for p in pages), default=0),
        "crowded_pages": crowded,
        "median_chars": statistics.median(len(p) for p in pages) if pages else 0,
        "median_lines": statistics.median(len(hits(p)) for p in pages) if pages else 0,
        "median_seconds": statistics.median(r["seconds"] for r in rows.values()) if rows else 0,
    }


def load(path: Path) -> dict[str, dict]:
    return {json.loads(line)["call"]: json.loads(line) for line in path.read_text().splitlines() if line.strip()}


def check(base_label: str, base: dict, cand_label: str, cand: dict) -> tuple[bool, str]:
    b, c = measure(base), measure(cand)
    rules = []
    share = c["unnamed_person_pages"] / max(c["calls"], 1)
    rules.append(("1 unnamed person card pages", f"{b['unnamed_person_pages']} → {c['unnamed_person_pages']} "
                  f"({share:.1%}, limit {PERSON_SHARE:.0%})", share <= PERSON_SHARE))
    for group in GROUPS:
        bs, cs = b["groups"][group]["seen"], c["groups"][group]["seen"]
        name = f"2 answers seen, {group} (n={c['groups'][group]['n']})"
        rules.append((name, f"{bs} → {cs}", cs >= bs - GROUP_SLACK))
    bt = sum(g["seen"] for g in b["groups"].values())
    ct = sum(g["seen"] for g in c["groups"].values())
    rules.append(("3 answers seen, all groups", f"{bt} → {ct}", ct >= bt))
    rules.append(("4 calls that end in an error", f"{b['errors']} → {c['errors']}", c["errors"] <= b["errors"]))
    rules.append((f"5 pages over {PAGE_CAP} bytes", f"{b['pages_over_cap']} → {c['pages_over_cap']}",
                  c["pages_over_cap"] <= b["pages_over_cap"]))
    for k in FIRST_K:
        bk, ck = len(b["first"][k]), len(c["first"][k])
        rules.append((f"6 answers seen in the first {k} call(s), all groups", f"{bk} → {ck}", ck >= bk - GROUP_SLACK))
    k = FIRST_K[-1]
    lost_newest = sorted((b["newest"][k] - c["newest"][k]) & c["corrected"])
    gained_newest = sorted((c["newest"][k] - b["newest"][k]) & c["corrected"])
    rules.append((f"7 newest answer (a later version) seen in the first {k} calls, sessions lost "
                  f"(n={len(c['corrected'])})", f"{len(lost_newest)} lost, {len(gained_newest)} gained",
                  not lost_newest))
    ok = all(r[2] for r in rules)
    lines = [f"# Search replay gate: {base_label} → {cand_label}", "",
             f"**{'PASS' if ok else 'FAIL'}** · {c['calls']} calls · {datetime.now(UTC).date()} · THRESHOLDS.md",
             "", "| check | baseline → candidate | result |", "|---|---|---|"]
    lines += [f"| {name} | {value} | {'pass' if good else '**fail**'} |" for name, value, good in rules]
    lines += ["", "Reported only:", "", "| measure | baseline | candidate |", "|---|---|---|"]
    for key in ("crowded_pages", "max_page_bytes", "median_chars", "median_lines", "median_seconds"):
        lines.append(f"| {key.replace('_', ' ')} | {b[key]} | {c[key]} |")
    for n in FIRST_K:
        lines.append(f"| newest answer seen in the first {n} call(s), all sessions | {len(b['newest'][n])} | "
                     f"{len(c['newest'][n])} |")
    if lost_newest or gained_newest:
        lines.append(f"\n- newest answer, first {k} calls: gained {', '.join(gained_newest) or 'none'}; "
                     f"lost {', '.join(lost_newest) or 'none'}")
    for group in GROUPS:
        lost = sorted(set(b["groups"][group]["ids"]) - set(c["groups"][group]["ids"]))
        gained = sorted(set(c["groups"][group]["ids"]) - set(b["groups"][group]["ids"]))
        if lost or gained:
            lines.append(f"\n- {group}: gained {', '.join(gained) or 'none'}; lost {', '.join(lost) or 'none'}")
    return ok, "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["run"])
    parser.add_argument("--baseline", help="npm version to compare with (default: the latest on npm)")
    parser.add_argument("--candidate", required=True, help="npm version, or a built local wcat folder")
    parser.add_argument("--cli-core", type=Path, help="a built local cli-core put in place of the candidate's")
    parser.add_argument("--models", type=Path, help="a WireCat models folder to hard-link instead of downloading")
    parser.add_argument("--engines", type=Path, help="a WireCat engines folder (unpdf), for PDFs with no network")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--report", type=Path, help="where to write the Markdown report (default: the cache)")
    args = parser.parse_args()
    say(f"cache {CACHE}")
    if not args.baseline:
        latest = subprocess.run(["npm", "view", "@wirecat/wirecat", "version"], capture_output=True, text=True)
        args.baseline = latest.stdout.strip() or sys.exit("npm view @wirecat/wirecat version failed")
    base_label, base_pkg = install(args.baseline)
    cand_label, cand_pkg = install(args.candidate, args.cli_core)
    home = store(args.models, args.engines)
    base = load(replay(base_label, base_pkg, home, args.workers))
    cand = load(replay(cand_label, cand_pkg, home, args.workers))
    ok, report = check(base_label, base, cand_label, cand)
    node = subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip()
    report += (f"\nStore: {home.parent.name} (builder.json, slice). Node {node}. cli-core loaded: baseline "
               f"{cli_core_of(base_pkg)}; candidate {cli_core_of(cand_pkg)}.\n")
    path = args.report or CACHE / "reports" / f"{base_label}--{cand_label}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report)
    print(report)
    say(f"report {path}")
    return 0 if ok else 1


if __name__ == "__main__":
    # 1 means the candidate failed a check, so no error may exit 1.
    try:
        sys.exit(main())
    except SystemExit as stop:
        if isinstance(stop.code, str):
            print(stop.code, file=sys.stderr)
            sys.exit(3)
        raise
    except Exception as error:  # noqa: BLE001
        print(f"gate error: {error!r}", file=sys.stderr)
        sys.exit(3)
