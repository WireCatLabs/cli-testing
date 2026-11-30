#!/usr/bin/env python3
"""Before/after test of wcat's answers to agents: the same 50 LifeBench questions on Haiku, over Bash and over MCP.

    python3 -I run.py prepare --name before --pkg @wirecat/wirecat@1.0.0 --pkg @wirecat/files-cli@0.1.0
    python3 -I run.py answer --name before --pilot          # 2 questions per setup, then read the transcripts
    python3 -I run.py answer --name before                  # the rest of the 50
    python3 -I run.py judge --name before
    python3 -I run.py report --names before,after
    python3 -I run.py all --name after --pkg /abs/wirecat-1.1.0.tgz --pkg @wirecat/files-cli@0.1.0

prepare installs the packages into PKG_ROOT/pkg-wcat-<name> and converts a copy of the memo store of the model
comparison into STORE_ROOT/wcat-<name>: memo's config and state folders under wcat's names, the shared folders as
they are, then one writable wcat and files start outside the sandbox, so a newer store schema is applied once and
not on every sandboxed call (the sandbox drops writes). The memo store and its runs are only read.

answer runs ../lifebench/claude_lifebench.py for the setups wcat-bash and wcat-mcp into runs/<setup>-<name>; judge runs
../lifebench/judge.py (DeepSeek's API, three votes, stopping at a majority) into judge/agent-answers-<name>.json;
report writes results-<name>.json here and prints the tables. A run folder that holds answers is resumed, not redone.
"""

import argparse
import json
import re
import shutil
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIFEBENCH = HERE.parent / "lifebench"
SAMPLE = HERE.parent / "model-choice/sample.json"
ROOT = Path("/var/tmp/wcat-lb1")
PKG_ROOT = ROOT
STORE_ROOT = ROOT / "stores"
MEMO_STORE = ROOT / "stores/memo/memo"
FIXTURE = ROOT / "fixtures/fenghaoran-348"
RUNS = ROOT / "runs"
JUDGE = ROOT / "judge"
NODE = Path("/home/leemour/.nvm/versions/node/v24.19.0/bin")
# The model comparison's Haiku run with memo 0.154.0, shown next to these as a reference row.
REFERENCE = {"label": "memo 0.154.0 over Bash (model-choice)", "judge": JUDGE / "mc-all.json", "run": "haiku",
             "dir": RUNS / "wirecat-haiku-5-5-cc"}
SETUPS = ("wcat-bash", "wcat-mcp")
MODEL = "claude-haiku-5-5"
# memo's folders and the names wcat gives them (dist/migrate/from-memo.js moves config, state and cache; a run with
# moved folders, like this one, moves nothing itself).
STORE_FOLDERS = {"home": "home", "wirecat-state": "wirecat-state", "wirecat-config": "wirecat-config",
                 "memo-config": "wcat-config", "memo-state": "wcat-state"}
# What Claude Code puts in place of a tool answer it did not keep in context.
SAVED = re.compile(r"Output has been saved to|Output too large", re.I)
# The size of the answer it saved: "result (98,349 characters) exceeds ...", or Bash's "Output too large (41.2KB)".
SAVED_SIZE = re.compile(r"result \(([\d,]+) characters\)|Output too large \(([\d.]+)\s*KB\)", re.I)


def pkg_dir(name):
    return PKG_ROOT / f"pkg-wcat-{name}"


def store_dir(name):
    return STORE_ROOT / f"wcat-{name}"


def run_dir(setup, name):
    return RUNS / f"{setup}-{name}"


def run(command, **kwargs):
    print("$", " ".join(str(part) for part in command), flush=True)
    return subprocess.run([str(part) for part in command], check=True, **kwargs)


def store_env(store):
    env = {key: str(store / "wcat" / value) for key, value in WCAT_ENV.items()}
    return env | {"PATH": f"{NODE}:/usr/bin:/bin", "LANG": "C.UTF-8", "TZ": "UTC", "WCAT_NO_UPDATE_CHECK": "1",
                  "FILES_NO_UPDATE_CHECK": "1", "DBUS_SESSION_BUS_ADDRESS": "disabled:"}


def prepare(args):
    pkg, store = pkg_dir(args.name), store_dir(args.name)
    if not args.pkg:
        raise SystemExit("prepare needs --pkg: an npm spec or an absolute path to a tarball, for wcat and files")
    overrides = dict(spec.split("=", 1) for spec in args.override or [])
    wanted = {"packages": args.pkg, "overrides": overrides}
    if pkg.exists():
        record = json.loads((store / "store.json").read_text()) if (store / "store.json").exists() else {}
        asked = {"packages": record.get("packages"), "overrides": record.get("overrides", {})}
        if asked != wanted:
            raise SystemExit(f"{pkg} holds {asked}, not {wanted}: give the run another --name")
        print(f"{pkg} exists with the same packages: kept")
    else:
        pkg.mkdir(parents=True)
        # wcat and files load cli-core from its package, not from their bundle: an unreleased cli-core goes in as an
        # override, so both run on it whatever version they pin.
        manifest = {"name": f"wcat-{args.name}", "private": True} | ({"overrides": overrides} if overrides else {})
        (pkg / "package.json").write_text(json.dumps(manifest) + "\n")
        # The postinstall scripts only finish a global install (skill and launcher); nothing to do here.
        run(["npm", "install", "--no-audit", "--no-fund", "--ignore-scripts", *args.pkg], cwd=pkg,
            env={"PATH": f"{NODE}:/usr/bin:/bin", "HOME": str(pkg)})
    if store.exists():
        print(f"{store} exists: kept")
    else:
        (store / "wcat").mkdir(parents=True)
        for old, new in STORE_FOLDERS.items():
            shutil.copytree(MEMO_STORE / old, store / "wcat" / new, symlinks=True)
    listed = subprocess.run(["npm", "ls", "--all", "--parseable", "@wirecat/cli-core"], cwd=pkg, capture_output=True,
                            text=True, env={"PATH": f"{NODE}:/usr/bin:/bin", "HOME": str(pkg)}).stdout.split()
    if len(listed) > 1 and not args.as_shipped:
        # Two cli-cores (wcat on the new one, files on the old) would test a mix and share one store schema.
        raise SystemExit(f"more than one @wirecat/cli-core is installed: {listed}; build files on the same cli-core")
    env = store_env(store)
    node = NODE / "node"
    wcat = pkg / "node_modules/@wirecat/wirecat/dist/bin/wcat-wirecat.js"
    files = pkg / "node_modules/@wirecat/files-cli/dist/bin/files.js"
    warm = [[node, wcat, "search", "all", "budget adjustment January", "--limit", "1", "--json"],
            [node, files, "notes", "show", "document:887", "--json"]]
    for command in warm:
        done = subprocess.run([str(p) for p in command], env=env, capture_output=True, text=True, timeout=600)
        print(f"{command[1].name} {' '.join(map(str, command[2:4]))}: exit {done.returncode}, "
              f"{len(done.stdout)} chars; stderr: {done.stderr.strip()[:300]}")
        if done.returncode != 0:
            raise SystemExit("the store does not open")
    versions = {n: json.loads((pkg / "node_modules/@wirecat" / n / "package.json").read_text())["version"]
                for n in ("wirecat", "files-cli", "cli-core")}
    nested = pkg / "node_modules/@wirecat/wirecat/node_modules/@wirecat/cli-core/package.json"
    if nested.exists():
        versions["wirecat cli-core"] = json.loads(nested.read_text())["version"]
    (store / "store.json").write_text(json.dumps({"from": str(MEMO_STORE), **wanted, "as_shipped": args.as_shipped,
                                                 "versions": versions},
                                                 indent=2) + "\n")
    print(f"store {store} ready for {versions}")


def ids(pilot):
    batches = json.loads(SAMPLE.read_text())["batches"]
    return batches[0][:2] if pilot else [qid for batch in batches for qid in batch]


def answer(args):
    if getattr(args, "ids", None) and args.pilot:
        raise SystemExit("--ids and --pilot ask different questions: give one")
    # A repeated id would be asked twice: claude_lifebench builds its list before any row is written.
    asked = list(dict.fromkeys(args.ids.split(","))) if getattr(args, "ids", None) else ids(args.pilot)
    unknown = [qid for qid in asked if qid not in ids(False)]
    if unknown:
        raise SystemExit(f"not in the 50 questions of {SAMPLE.name}: {', '.join(unknown)}")
    for setup in args.setups.split(","):
        run([sys.executable, "-I", LIFEBENCH / "claude_lifebench.py", "answer", "--setup", setup, "--model", MODEL,
             "--host", "claude-code", "--ids", ",".join(asked), "--stage", f"agent-answers-{args.name}",
             "--run-name", f"{setup}-{args.name}", "--wcat-pkg", pkg_dir(args.name), "--wcat-store",
             store_dir(args.name), "--workers", args.workers])


def chosen(args):
    return getattr(args, "setups", ",".join(SETUPS)).split(",")


def bash_commands(stream):
    """The commands the agent itself sent to Bash, not tool answers that happen to name wcat."""
    events = [json.loads(line) for line in stream.read_text().splitlines() if line.strip()]
    return [block.get("input", {}).get("command", "") for event in events if event.get("type") == "assistant"
            for block in event.get("message", {}).get("content", [])
            if block.get("type") == "tool_use" and block.get("name") == "Bash"]


def pilot_gate(name, setups=SETUPS):
    """Stop before the 48 other questions when a pilot session failed, was flagged, or never reached wcat."""
    problems = []
    for setup in setups:
        for qid in ids(True):
            row = json.loads((run_dir(setup, name) / "rows" / f"{qid}.json").read_text())
            reached = any(k.startswith("mcp__wcat__") for k in row["tools"]) if setup == "wcat-mcp" else \
                any(re.search(r"\b(wcat|wcat-wirecat|files)\s", command)
                    for command in bash_commands(run_dir(setup, name) / "raw" / f"{qid}.stream.jsonl"))
            flags = [k for k in ("is_error", "problem", "answer_key_mentions", "network_calls", "store_bypass",
                                 "harness_problem") if row.get(k)] + ([] if reached else ["never reached wcat"])
            if flags:
                problems.append(f"{setup} {qid}: {', '.join(flags)}")
    if problems:
        raise SystemExit("pilot failed, read the transcripts before going on:\n" + "\n".join(problems))
    print("pilot passed: 2 sessions per setup ended cleanly and used wcat; read them before trusting the rest")


def judge(args):
    output = JUDGE / f"agent-answers-{args.name}.json"
    if output.exists():
        judged = json.loads(output.read_text())["runs"]
        if all(len(judged.get(s, {}).get("results", [])) == len(ids(False)) for s in chosen(args)):
            print(f"{output} exists with all answers: kept")
            return
        raise SystemExit(f"{output} misses answers: move it aside, then judge again")
    runs = [part for setup in chosen(args) for part in ("--run", f"{setup}={run_dir(setup, args.name)}")]
    run([sys.executable, "-I", LIFEBENCH / "judge.py", "judge", "--provider", "deepseek", "--stop-at-majority",
         "--fixture", FIXTURE, *runs, "--output", output, "--workers", "3"], cwd=LIFEBENCH)


def text_of(block):
    content = block.get("content")
    return content if isinstance(content, str) else " ".join(part.get("text", "") for part in content or [])


def call_name(block):
    """`wcat search all`, `files notes show`, `mcp__wcat__wcat_read search all`, `Read`: what the agent asked."""
    name, given = block.get("name"), block.get("input") or {}
    if name == "Bash":
        found = re.findall(r"\b(wcat|files|memo) ((?:[a-z-]+ ?){1,2})", given.get("command", ""))
        return ", ".join(f"{cli} {verb.strip()}" for cli, verb in found) or "Bash (other)"
    if name.startswith("mcp__"):
        return f"{name} {given.get('command', given.get('query', ''))}".strip()
    return name


def sizes(folder, qids):
    """Characters of tool answers per session, answers Claude Code saved to a file, and chars per kind of call.

    "produced" is what the tool returned; "in context" is what the agent got, a short placeholder for a saved answer.
    """
    per_session, in_context, saved, kinds = [], [], 0, Counter()
    calls = Counter()
    for qid in qids:
        events = [json.loads(line) for line in (folder / "raw" / f"{qid}.stream.jsonl").read_text().splitlines()
                  if line.startswith("{")]
        asked, total, kept = {}, 0, 0
        for event in events:
            content = event.get("message", {}).get("content")
            if not isinstance(content, list):
                continue
            for block in content:
                if event["type"] == "assistant" and block.get("type") == "tool_use":
                    asked[block["id"]] = call_name(block)
                elif event["type"] == "user" and block.get("type") == "tool_result":
                    text = text_of(block)
                    size = len(text)
                    if SAVED.search(text[:2000]):
                        saved += 1
                        found = SAVED_SIZE.search(text[:2000])
                        if found:
                            size = int(found[1].replace(",", "")) if found[1] else round(float(found[2]) * 1024)
                    total += size
                    kept += len(text)
                    kind = asked.get(block.get("tool_use_id"), "?")
                    kinds[kind] += size
                    calls[kind] += 1
        per_session.append(total)
        in_context.append(kept)
    return {"tool_answer_chars_per_session": round(statistics.mean(per_session)),
            "tool_answer_chars_median": statistics.median(per_session),
            "tool_answer_chars_in_context_per_session": round(statistics.mean(in_context)), "saved_to_file": saved,
            "by_call": {k: {"calls": calls[k], "chars": v} for k, v in kinds.most_common(12)}}


def summary(verdicts, folder, qids):
    rows = {q: json.loads((folder / "rows" / f"{q}.json").read_text()) for q in qids}
    return {"questions": len(qids), "correct": sum(verdicts[q]["is_correct"] for q in qids),
            "weighted_score": round(sum(verdicts[q]["weighted_score"] for q in qids) / len(qids), 3),
            "median_tool_calls": statistics.median(rows[q]["tool_calls"] for q in qids),
            "median_seconds": statistics.median(rows[q]["seconds"] for q in qids),
            "max_seconds": max(rows[q]["seconds"] for q in qids),
            "list_price_usd": round(sum(rows[q]["list_price_usd_estimate"] or 0 for q in qids), 2),
            "errors": sum(bool(rows[q]["is_error"] or rows[q]["problem"]) for q in qids),
            "scan_flags": sum(bool(rows[q]["answer_key_mentions"] or rows[q]["network_calls"]
                                   or rows[q].get("store_bypass")) for q in qids),
            "failed_votes": sum(verdicts[q]["votes"]["failed"] for q in qids),
            "model": rows[qids[0]]["init"]["model"]} | sizes(folder, qids)


def report(args):
    qids = ids(False)
    results = {}
    ref = json.loads(REFERENCE["judge"].read_text())["runs"][REFERENCE["run"]]["results"]
    results[REFERENCE["label"]] = summary({r["id"]: r for r in ref}, REFERENCE["dir"], qids)
    for name in args.names.split(","):
        judged = json.loads((JUDGE / f"agent-answers-{name}.json").read_text())["runs"]
        for setup in (s for s in SETUPS if s in judged):
            verdicts = {r["id"]: r for r in judged[setup]["results"]}
            results[f"{setup} {name}"] = summary(verdicts, run_dir(setup, name), qids) | {
                "versions": json.loads((store_dir(name) / "store.json").read_text())["versions"]}
            results[f"{setup} {name}"]["verdicts"] = {q: int(verdicts[q]["is_correct"]) for q in qids}
    names = args.names.split(",")
    for later in names[1:]:
        for setup in (s for s in SETUPS if f"{s} {names[0]}" in results and f"{s} {later}" in results):
            a, b = results[f"{setup} {names[0]}"], results[f"{setup} {later}"]
            results[f"{setup} {names[0]}→{later}"] = {
                "correct_not_fewer": b["correct"] >= a["correct"],
                "path_not_longer": b["median_tool_calls"] <= a["median_tool_calls"],
                "right_only_before": sum(a["verdicts"][q] > b["verdicts"][q] for q in qids),
                "right_only_after": sum(a["verdicts"][q] < b["verdicts"][q] for q in qids)}
    output = HERE / f"results-{'-'.join(names)}.json"
    output.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    head = ("| Run | Correct | Weighted | Median calls | Median s (max) | List price | Tool answer chars a session "
            "(in context) | Saved to a file |")
    print(head + "\n|" + " --- |" * 8)
    for label, r in results.items():
        if "correct" in r:
            print(f"| {label} | {r['correct']} / {r['questions']} | {r['weighted_score']:.2f} | "
                  f"{r['median_tool_calls']} | "
                  f"{r['median_seconds']:.0f} ({r['max_seconds']:.0f}) | ${r['list_price_usd']:.2f} | "
                  f"{r['tool_answer_chars_per_session']:,} ({r['tool_answer_chars_in_context_per_session']:,}) | "
                  f"{r['saved_to_file']} |")
    print(f"\n{output}")


def rerun(args):
    """The noise rule: when the after run is 1 or 2 correct below the before run, the questions whose verdict changed
    run twice more in both packages, and each verdict is the majority of its three runs."""
    names = args.names.split(",")
    first = json.loads((HERE / f"results-{'-'.join(names)}.json").read_text())
    before, after = (first[f"{args.setup} {name}"]["verdicts"] for name in names)
    changed = [q for q in ids(False) if before[q] != after[q]]
    print(f"{args.setup}: {len(changed)} questions changed verdict: {', '.join(changed)}")
    votes = {name: {q: [first[f"{args.setup} {name}"]["verdicts"][q]] for q in changed} for name in names}
    for name in names:
        for repeat in range(2, 2 + args.repeats):
            label = f"{args.setup}-{name}-r{repeat}"
            run([sys.executable, "-I", LIFEBENCH / "claude_lifebench.py", "answer", "--setup", args.setup, "--model",
                 MODEL, "--host", "claude-code", "--ids", ",".join(changed), "--stage",
                 f"agent-answers-{name}-r{repeat}",
                 "--run-name", label, "--wcat-pkg", pkg_dir(name), "--wcat-store", store_dir(name), "--workers", "2"])
            # One judge file per comparison: a rerun folder keeps the rows of an earlier comparison of the package.
            output = JUDGE / f"agent-answers-{label}.json" if names == ["before", "after"] else \
                JUDGE / f"agent-answers-{label}-for-{'-'.join(names)}.json"
            if not output.exists():
                run([sys.executable, "-I", LIFEBENCH / "judge.py", "judge", "--provider", "deepseek",
                     "--stop-at-majority", "--fixture", FIXTURE, "--run", f"{label}={RUNS / label}", "--output", output,
                     "--workers", "3"], cwd=LIFEBENCH)
            for row in json.loads(output.read_text())["runs"][label]["results"]:
                if row["id"] in votes[name]:
                    votes[name][row["id"]].append(int(row["is_correct"]))
    final = {}
    for name in names:
        whole = dict(first[f"{args.setup} {name}"]["verdicts"])
        whole |= {q: int(sum(v) * 2 > len(v)) for q, v in votes[name].items()}
        final[name] = {"correct": sum(whole.values()), "runs_of_changed": votes[name]}
    final["correct_not_fewer"] = final[names[1]]["correct"] >= final[names[0]]["correct"]
    output = HERE / f"rerun-{args.setup}-{'-'.join(names)}.json"
    output.write_text(json.dumps(final, indent=2) + "\n")
    print(json.dumps(final, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("prepare", "answer", "judge", "all"):
        part = sub.add_parser(command)
        part.add_argument("--name", required=True, help="before, after, ...: names the package, store and runs")
        if command in ("prepare", "all"):
            part.add_argument("--pkg", action="append", help="npm spec or absolute tarball path; repeat")
            part.add_argument("--override", action="append", metavar="NAME=SPEC",
                              help="an npm override, such as @wirecat/cli-core=file:/abs/cli-core.tgz; repeat")
            part.add_argument("--as-shipped", action="store_true",
                              help="accept a cli-core for each package, as two global installs give them")
        if command in ("answer", "all"):
            part.add_argument("--setups", default=",".join(SETUPS))
            part.add_argument("--workers", default="2")
            part.add_argument("--pilot", action="store_true", help="the first 2 questions only")
        if command == "answer":
            part.add_argument("--ids", help="comma-separated question ids of one stage, out of the 50; over --pilot")
    sub.add_parser("report").add_argument("--names", required=True, help="before,after...: each against the first")
    gate = sub.add_parser("gate", help="the pilot gate alone, after answer --pilot")
    gate.add_argument("--name", required=True)
    gate.add_argument("--setups", default=",".join(SETUPS))
    again = sub.add_parser("rerun")
    again.add_argument("--names", default="before,after")
    again.add_argument("--setup", required=True, choices=SETUPS)
    again.add_argument("--repeats", type=int, default=2)
    args = parser.parse_args()
    if args.command == "all":
        prepare(args)
        args.pilot = True
        answer(args)
        pilot_gate(args.name, chosen(args))
        args.pilot = False
        answer(args)
        judge(args)
        args.names = f"before,{args.name}" if args.name != "before" else "before"
        report(args)
    else:
        {"prepare": prepare, "answer": answer, "judge": judge, "report": report, "rerun": rerun,
         "gate": lambda a: pilot_gate(a.name, chosen(a))}[args.command](args)


sys.path.insert(0, str(LIFEBENCH))
from claude_lifebench import WCAT_ENV  # noqa: E402

if __name__ == "__main__":
    main()
