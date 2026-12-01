"""Copy the memory-r2 1x stage results into this folder: the three stage reports and score tables, the 15 questions
of stage 3, one row per session of stage 3 with both judges' verdicts and the counted calls, the run-to-run noise
tables and the report of the joint run with the rivals.

Run as `WCATBENCH_R2_ROOT=<round folder> python3 collect.py`, then `pnpm exec biome format --write
performance/agents/memory-r2/results` from the repository root. Synthetic data only. Not copied: the keys, the judge
sheets and verdict notes (the same question types run again at 10x and 100x), the transcripts, and anything from the
round folder's private/ subfolder.
"""

import csv
import json
import os
from pathlib import Path

ROOT = Path(os.environ["WCATBENCH_R2_ROOT"])
RUN = ROOT / "runs" / "1x"
# The open-network stage 3 was set aside when the key picker changed k08, k09 and k28; its questions are the old ones.
STAGE_DIRS = {
    "stage-1": RUN / "stage-1",
    "stage-2": RUN / "stage-2",
    "stage-3": RUN / "aside-2026-12-01-before-key-picker" / "stage-3",
}
QUESTIONS = ROOT / "data" / "1x-before-2026-12-01-key-fix" / "questions.json"
EXTRA = {"noise-1x.md": RUN / "NOISE.md", "stage-3-joint-report.md": RUN / "stage-3-joint" / "REPORT.md"}
OUT = Path(__file__).resolve().parent / "results"
ROWS = ("wcat-a", "wcat-b", "ceiling", "gate-key", "gate-none")
JUDGES = ("claude", "gpt")


def scrub(text: str) -> str:
    return text.replace(str(RUN), "<run>").replace(str(ROOT), "<round>")


def verdicts(stage: Path) -> dict[tuple[str, str], dict[str, tuple[str, bool]]]:
    letters = json.loads((stage / "blind-map.json").read_text())
    out: dict[tuple[str, str], dict[str, tuple[str, bool]]] = {}
    for judge in JUDGES:
        for path in sorted((stage / "verdicts" / judge).glob("*.json")):
            sheet = json.loads(path.read_text())
            question = sheet["question"]
            for item in sheet["verdicts"]:
                row = letters[question][item["letter"]]
                out.setdefault((row, question), {})[judge] = (item["verdict"], item["source_ok"])
    return out


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, stage in STAGE_DIRS.items():
        (OUT / f"{name}-report.md").write_text(scrub((stage / "REPORT.md").read_text()))
        (OUT / f"{name}-tables.json").write_text(scrub((stage / "tables.json").read_text()))
    for name, source in EXTRA.items():
        (OUT / name).write_text(scrub(source.read_text()))

    stage = STAGE_DIRS["stage-3"]
    sessions = [json.loads(line) for line in (stage / "results.jsonl").read_text().splitlines() if line]
    order = list(dict.fromkeys(s["question"] for s in sessions))
    bank = {q["id"]: q for q in json.loads(QUESTIONS.read_text())}
    # k28 was rerun with a fixed date after the bank was set aside, so the asked text comes from the judge sheets.
    asked = {sheet["question"]: sheet["asked"] for sheet in json.loads((stage / "sheets.json").read_text())}
    questions = [{"id": q, "category": bank[q]["category"], "text": asked[q]} for q in order]
    (OUT / "stage-3-questions.json").write_text(json.dumps(questions, ensure_ascii=False, indent=2) + "\n")

    judged = verdicts(stage)
    with (OUT / "stage-3-sessions.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "question", "category", "row", "claude_verdict", "claude_source_ok", "gpt_verdict", "gpt_source_ok",
            "memory_calls", "memory_calls_big", "orientation_calls", "stopped_calls", "over_stop", "input_tokens",
            "output_tokens", "seconds", "provider",
        ])
        by_key = {(s["row"], s["question"]): s for s in sessions}
        for question in order:
            for row in ROWS:
                s = by_key[(row, question)]
                calls = s["calls"]
                claude, gpt = judged[(row, question)]["claude"], judged[(row, question)]["gpt"]
                writer.writerow([
                    question, bank[question]["category"], row, claude[0], claude[1], gpt[0], gpt[1],
                    calls["counted"], calls["counted_big"], calls["orientation"], calls["stopped"], calls["over_stop"],
                    s["usage"]["input_tokens"], s["usage"]["output_tokens"], s["seconds"], s["provider"],
                ])


if __name__ == "__main__":
    main()
