"""Copy the wcatbench full-use results into this folder: per-check rows, both judges' blind verdicts, the recounted
tables, the store builds and the tool output sizes.

Run after the wcatbench commands in README.md as `python3 collect.py`, then `npx biome format --write results/` from the repository root.
Synthetic data only, so every row is published. The tables are recounted from these same rows by wcatbench's
`full_use_tables` (driven by tables_r2.py in the run folder); this script copies, it computes nothing.
"""

import csv
import json
import shutil
import subprocess
from pathlib import Path

HOME = Path("/home/leemour/.cache/wcat-dapi-full/wcatbench-home")
RUNS = {
    name: HOME / "runs" / name
    for name in ("r1", "r1-claude2", "r1-claude", "r1-apicheck", "r2", "r2-claude", "r2-gate1")
}
BLIND = Path("/home/leemour/.cache/wcat-dapi-full/blind-r2")
BATCHES = ("r1-all", "r2-memo-full", "r2-mem0-oss", "r2-openviking", "r2-claude-memo-full")
TABLES = Path("/home/leemour/.cache/wcat-dapi-full/tables-r2")
WCATBENCH_REPO = Path("/home/leemour/.cache/wcat-dapi-full/wt-wcatbench")
ROUND_CONFIG_COMMIT = "f421bb2"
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
    verdicts = []
    for batch in BATCHES:
        gpt = {
            (v["run"], v["contestant"], v["question"]): v
            for v in json.loads((BLIND / batch / "judge-gpt" / "verdicts-unblinded.json").read_text())
        }
        for verdict in json.loads((BLIND / batch / "judge-claude-sub" / "verdicts-unblinded.json").read_text()):
            second = gpt.get((verdict["run"], verdict["contestant"], verdict["question"]), {})
            verdict["batch"] = batch
            verdict["gpt_verdict"] = second.get("verdict", "")
            verdict["gpt_source_ok"] = second.get("source_ok", "")
            verdict["answer"] = answers.get((verdict["run"], verdict["contestant"], verdict["question"]), "")
            verdicts.append(verdict)
        target = OUT / "1x-blind" / batch
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy(BLIND / batch / "blind-map.json", target / "blind-map.json")
        shutil.copy(BLIND / batch / "agreement.json", target / "agreement.json")
        shutil.copytree(BLIND / batch / "sheets", target / "sheets", dirs_exist_ok=True)
    write_csv(
        OUT / "1x-questions.csv",
        verdicts,
        ["batch", "run", "contestant", "question", "letter", "verdict", "source_ok", "gpt_verdict", "gpt_source_ok",
         "stale_used", "lookalike_used", "note", "answer"],
    )
    for name in ("tables.md", "rows.json", "store-build.json", "tool-chars.json"):
        shutil.copy(TABLES / name, OUT / f"1x-{name}")
    shutil.copy(RUNS["r1-apicheck"] / "homogeneity.json", OUT / "homogeneity.json")
    config = subprocess.run(
        ["git", "-C", str(WCATBENCH_REPO), "show", f"{ROUND_CONFIG_COMMIT}:{ROUND_CONFIG_PATH}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    (OUT / "round-config.yml").write_text(config)


if __name__ == "__main__":
    main()
