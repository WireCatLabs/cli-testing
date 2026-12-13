"""Print the provider-tier tables.json as Markdown tables for the README (read-only)."""

import json
import sys

t = json.load(open(sys.argv[1]))
names = {
    "cc-opus": "Claude Code + Opus 5.5", "cc-sonnet": "Claude Code + Sonnet 5.5", "cc-haiku": "Claude Code + Haiku 5.5",
    "cx-astra": "Codex CLI + gpt-6.2-astra", "cx-sol": "Codex CLI + gpt-6.2-sol", "cx-luna": "Codex CLI + gpt-6-luna",
    "oc-k31pro": "opencode + Kimi k3.1-pro", "oc-k3": "opencode + Kimi k3",
    "ctl-key": "Control: answer key given (Haiku)", "ctl-none": "Control: no memory (Haiku)",
    "ctl-idk": "Control: always \"I don't know\"",
}


def k(v):
    return "" if v is None else f"{round(v / 1000)}k"


print("| Row | Right on 20 answerable (mean of runs) | 95% CI | Run 1 / run 2 (of 20) | Said no answer on 4 | "
      "Input tokens median / p90 | Uncached input median | Output median | Input per right answer | "
      "wcat calls median / p90 | Seconds median / p90 | Valid / invalid sessions | Other tools |")
print("| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
for cell, v in t["cells"].items():
    lo, hi = v["ci95"]
    br = v["by_run"]
    print(f"| {names.get(cell, cell)} | {v['correct_mean']} ({round(100 * (v['correct_share'] or 0))}%) | "
          f"{round(100 * lo)}-{round(100 * hi)}% | {br.get('1')} / {br.get('2')} | {v['no_answer_said']} | "
          f"{k(v['input_tokens_median'])} / {k(v['input_tokens_p90'])} | {k(v['uncached_input_median'])} | "
          f"{k(v['output_tokens_median'])} | {k(v['input_tokens_per_correct'])} | "
          f"{v['memory_calls_median']} / {v['memory_calls_p90']} | {v['seconds_median']} / {v['seconds_p90']} | "
          f"{v['sessions_valid']} / {v['sessions_invalid']} | {v['other_tool_calls']} |")
print()
print("| Pair (A - B) | Questions | Difference, points | 95% CI | Sign test p |")
print("| --- | ---: | ---: | --- | ---: |")
for label, p in {**t["pairs"], **t["pooled"]}.items():
    a = " - ".join(names.get(x.strip(), x.strip()) for x in label.split(" - ")) if " - " in label else label
    print(f"| {a} | {p['n']} | {p['diff_points']} | {p['ci95_points'][0]} to {p['ci95_points'][1]} | {p['sign_test_p']} |")
print()
print("planted", t["planted"], "splits", t["judge_splits"], "accepts wrong by family", t["judge_accepts_wrong_by_family"])
