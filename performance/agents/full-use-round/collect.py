"""Copy the wcatbench full-use results into this folder: per-check rows, both judges' blind verdicts, the recounted
tables, the store builds and the tool output sizes.

Run after the wcatbench commands in README.md as `python3 collect.py`, then `npx biome format --write results/` from the repository root.
Synthetic data only, so every row is published. The tables are recounted from these same rows by wcatbench's
`full_use_tables` (`trial full-use-tables r2 r4 --verdicts <Claude verdicts>`); this script copies, it computes
nothing. The scored answers of every contestant were judged in one combined blind batch after r4. Earlier judgings
are published as superseded.
"""

import csv
import json
import os
import shutil
import subprocess
from pathlib import Path

# The operator's run folder (stores, blind batches, tables, wcatbench-home) and the wcatbench checkout.
ROOT = Path(os.environ["WCATBENCH_FULL_USE_ROOT"])
HOME = ROOT / "wcatbench-home"
RUNS = {
    name: HOME / "runs" / name
    for name in ("r1", "r1-claude2", "r1-claude", "r1-apicheck", "r2", "r2-claude", "r2-gate1", "r3", "r4")
}
# The combined batch: sheets and GPT judge in one neutral folder, the Claude judge on a copy in another, the map
# outside both.
COMBINED = {
    "sheets": Path("/var/tmp/wcat-jx/sheets"),
    "map": ROOT / "blind-r4" / "blind-map.json",
    "agreement": ROOT / "blind-r4" / "agreement.json",
    "claude": ROOT / "blind-r4" / "claude-verdicts-unblinded.json",
    "claude_verdicts": Path("/var/tmp/wcat-jy/verdicts"),
    "claude_prompt": Path("/var/tmp/wcat-jy/prompt.md"),
    "gpt": Path("/var/tmp/wcat-jx/judge-g/verdicts-unblinded.json"),
    "gpt_verdicts": Path("/var/tmp/wcat-jx/judge-g/workspace/verdicts"),
    "gpt_prompt": Path("/var/tmp/wcat-jx/judge-g/prompt.txt"),
}
BLIND = ROOT / "blind-r2"
EARLIER = ("r1-all-v2", "r2-mem0-oss", "r2-openviking", "r2-claude-memo-full", "r2-claude-redo")
# Superseded judgings, published as the round config promised: the first r1 judge (one Claude agent, before the
# judge rule was written) and the r1-all batch under the first mask, and the r2 memo batch on the author-less notes.
SUPERSEDED = {"r1-first-judge": ROOT / "blind-1x", "r1-all-first-mask": None,
              "r2-memo-full-old-notes": None}
CLAUDE_PROMPTS = Path(os.environ["WCATBENCH_CLAUDE_JUDGE_ROOT"])
HOST_USER = Path.home().name
TABLES = ROOT / "tables-r4"
WCATBENCH_REPO = Path(os.environ["WCATBENCH_REPO"])
ROUND_CONFIG_COMMIT = os.environ["WCATBENCH_COMMIT"]
ROUND_CONFIG_PATH = "configs/rounds/full-use.yml"
OUT = Path(__file__).resolve().parent / "results"
SKIP = (".quota-", ".aborted-")


def results(size: str) -> list[dict]:
    rows = []
    for run, folder in RUNS.items():
        for path in sorted((folder / size / "trials").glob("*/*/result.json")):
            if any(mark in path.parent.name for mark in SKIP):
                continue
            row = json.loads(path.read_text())
            row["run"] = run
            row.setdefault("provider", "claude-subscription" if "claude" in run else "openai-codex")
            rows.append(row)
    return rows


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    done = results("1x")
    checks = []
    for row in done:
        extra = {e["check"]: e for e in row.get("extra", [])}
        for check in row.get("rows", []):
            checks.append(
                {
                    "run": row["run"],
                    "provider": row["provider"],
                    "contestant": row["contestant"],
                    "session": f"{row['unit']}.a{row['application']}",
                    **check,
                    **{k: v for k, v in extra.get(check["check"], {}).items() if k != "check"},
                }
            )
    write_csv(
        OUT / "1x-checks.csv",
        checks,
        ["run", "provider", "contestant", "session", "check", "kind", "rule", "status", "got", "outcome", "applied",
         "unknown_ok", "retrieved", "stale_used", "lookalike_used", "cited", "trap_used"],
    )
    sessions = [
        {
            "run": r["run"],
            "provider": r["provider"],
            "contestant": r["contestant"],
            "session": f"{r['unit']}.a{r['application']}",
            "outcome": r["outcome"],
            "valid": r["valid"],
            "seconds": r["seconds"],
            "input_tokens": r["usage"]["input_tokens"],
            "cache_read_tokens": r["usage"]["cache_read_tokens"],
            "output_tokens": r["usage"]["output_tokens"],
            "tool_calls": r["tool_calls"],
            "markers_seen": len(r["markers_seen"]),
            "leaks": len(r["leaks"]),
        }
        for r in done
    ]
    write_csv(OUT / "1x-sessions.csv", sessions, list(sessions[0]))
    answers = {(r["run"], r["contestant"], r["unit"]): r.get("answer", "") for r in done if "answer" in r}
    gpt = {(v["run"], v["contestant"], v["question"]): v for v in json.loads(COMBINED["gpt"].read_text())}
    verdicts = []
    for verdict in json.loads(COMBINED["claude"].read_text()):
        key = (verdict["run"], verdict["contestant"], verdict["question"])
        verdict["batch"] = "r4-combined"
        verdict["gpt_verdict"] = gpt.get(key, {}).get("verdict", "")
        verdict["gpt_source_ok"] = gpt.get(key, {}).get("source_ok", "")
        verdict["answer"] = answers.get(key, "")
        verdicts.append(verdict)
    target = OUT / "1x-blind"
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy(COMBINED["map"], target / "blind-map.json")
    shutil.copy(COMBINED["agreement"], target / "agreement.json")
    shutil.copytree(COMBINED["sheets"], target / "sheets", dirs_exist_ok=True)
    shutil.copytree(COMBINED["claude_verdicts"], target / "verdicts-claude", dirs_exist_ok=True)
    shutil.copytree(COMBINED["gpt_verdicts"], target / "verdicts-gpt", dirs_exist_ok=True)
    shutil.copy(COMBINED["claude_prompt"], target / "prompt-claude.md")
    shutil.copy(COMBINED["gpt_prompt"], target / "prompt-gpt.txt")
    for batch in EARLIER:
        target = OUT / "1x-blind-superseded" / batch
        target.mkdir(parents=True, exist_ok=True)
        for item in ("blind-map.json", "agreement.json"):
            if (BLIND / batch / item).exists():
                shutil.copy(BLIND / batch / item, target / item)
        shutil.copytree(BLIND / batch / "sheets", target / "sheets", dirs_exist_ok=True)
        for judge, sub in (("claude", "judge-claude-sub/verdicts"), ("gpt", "judge-gpt/workspace/verdicts")):
            if (BLIND / batch / sub).is_dir():
                shutil.copytree(BLIND / batch / sub, target / f"verdicts-{judge}", dirs_exist_ok=True)
        if (CLAUDE_PROMPTS / batch / "prompt.md").exists():
            shutil.copy(CLAUDE_PROMPTS / batch / "prompt.md", target / "prompt-claude.md")
        if (BLIND / batch / "judge-gpt" / "prompt.txt").exists():
            shutil.copy(BLIND / batch / "judge-gpt" / "prompt.txt", target / "prompt-gpt.txt")
    for name, folder in SUPERSEDED.items():
        folder = folder or BLIND / {"r1-all-first-mask": "r1-all", "r2-memo-full-old-notes": "r2-memo-full"}[name]
        target = OUT / "1x-blind-superseded" / name
        target.mkdir(parents=True, exist_ok=True)
        for item in ("blind-map.json", "agreement.json", "verdicts-unblinded.json", "precheck.json"):
            if (folder / item).exists():
                shutil.copy(folder / item, target / item)
        for sub in ("sheets", "verdicts", "judge-claude-sub/verdicts", "judge-gpt/workspace/verdicts"):
            if (folder / sub).is_dir():
                shutil.copytree(folder / sub, target / sub.replace("/workspace", "").replace("/", "-"), dirs_exist_ok=True)
    write_csv(
        OUT / "1x-questions.csv",
        verdicts,
        ["batch", "run", "contestant", "question", "letter", "verdict", "source_ok", "gpt_verdict", "gpt_source_ok",
         "stale_used", "lookalike_used", "note", "answer"],
    )
    for name in ("tables.md", "rows.json", "store-build.json", "tool-chars.json", "bank.json"):
        shutil.copy(TABLES / name, OUT / f"1x-{name}")
    shutil.copy(ROOT / "tables-r4-claude" / "tables.md", OUT / "1x-tables-claude.md")
    shutil.copy(RUNS["r1-apicheck"] / "homogeneity.json", OUT / "homogeneity.json")
    config = subprocess.run(
        ["git", "-C", str(WCATBENCH_REPO), "show", f"{ROUND_CONFIG_COMMIT}:{ROUND_CONFIG_PATH}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    (OUT / "round-config.yml").write_text(config)
    for name, source in {
        "1x-mem0-r1-memories.json": ROOT / "walcheck" / "mem0-r1-memories.json",
        "1x-mem0-r2-memories.json": ROOT / "walcheck" / "mem0-r2-memories.json",
        "1x-forget-openviking.json": ROOT / "tables-r2" / "forget-openviking.json",
    }.items():
        shutil.copy(source, OUT / name)
    # The host's user name shows in file paths and in answers that took a note's file owner for its author.
    for path in OUT.rglob("*"):
        if path.is_file() and path.suffix in (".json", ".csv", ".md", ".txt", ".yml"):
            text = path.read_text()
            if HOST_USER in text:
                path.write_text(text.replace(HOST_USER, "operator"))


if __name__ == "__main__":
    main()
