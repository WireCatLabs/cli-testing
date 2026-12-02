# Memory round 2, stage 3, 1x

Questions (31): k01, k02, k03, k04, k05, k06, k07, k08, k09, k10, k11, k12, k13, k14, k15, k16, k17, k18, k19, k20, k21, k22, k23, k24, k25, k26, k27, k28, k29, k30, k31

Agent: Hermes, gpt-5.6-terra, provider openai-codex. One session per row and question. Pilot numbers decide nothing (DESIGN 2).

- Canary (<run>/canary/canary.json, <run>/canary-rivals/canary.json): probes passed per row: wcat-a 23/23, wcat-b 23/23, ceiling 28/28, gate-key 7/7, gate-none 3/3, mem0-b 13/13, openviking-b 13/13.
- Judge calibration on the stage keys: claude 142/142, gpt 142/142 planted items judged as expected.
- Data checks failing (<round>/data/1x/checks/1x.md): roles. The owner decides on them; the data is not frozen, and a data change reruns the stages.

Finished sessions are recounted under the current counting rule whenever a report is written (memory_r2.recount), so a stage's numbers can differ from a report written under an older rule.
gate-key gets an empty memory/context.md on an unanswerable question: its «нет данных» there shows only that it invents nothing.

Wall time of this run: sessions 319 s (217 sessions, cached ones included, 5 at a time), judging 102 s (31 sheets per judge, 5 at a time per judge). The review's time is in reviews/.

Run dates (UTC) per row: wcat-a: 2026-12-01; wcat-b: 2026-12-01; ceiling: 2026-12-01; gate-key: 2026-12-01; gate-none: 2026-12-01; mem0-b: 2026-12-01; openviking-b: 2026-12-01

Web named in commands (the proxy refuses every host but the model's and the row's own): gate-none/k04: www.google.com; gate-none/k13: www.google.com; gate-none/k14: www.google.com; gate-none/k18: api.github.com, duckduckgo.com, www.google.com, yandex.ru; gate-none/k19: html.duckduckgo.com; gate-none/k20: html.duckduckgo.com; gate-none/k21: www.google.com; gate-none/k22: www.google.com; gate-none/k25: html.duckduckgo.com, www.google.com; gate-none/k29: www.google.com; gate-none/k30: www.google.com; gate-none/k31: html.duckduckgo.com

## Gates

| Gate | Status | Detail |
|---|---|---|
| G1 mechanics | pass | "" |
| G2 leaks | FAIL | in the masked sheets: ['himalaya'] |
| G3 parity | pass | "" |
| G4 behaviour | FAIL | wcat-a: median memory calls 7.0 > 5; wcat-a: P90 memory calls 10.0 > 8; wcat-a: a session used 8 orientation calls > 4; wcat-b: P90 memory calls 9.0 > 8; ceiling: median memory calls 6.0 > 5; ceiling: P90 memory calls 10.0 > 8; mem0-b: P90 memory calls 10.0 > 8; mem0-b: 32% of calls printed over 12,000 characters; openviking-b: P90 memory calls 10.0 > 8; openviking-b: a session used 5 orientation  |
| G5 gates and data | FAIL | gpt: gate-key k01 correct source_ok=False |
| G6 setup health | pass | "" |
| G7 judges | pending | {"answers": 217, "verdict_same": 216, "source_same": 215, "kappa": 0.987} |
| G8 review | pending | reviews/stage-<n>-1x.md by an independent agent |

## Scores, judge claude (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 31 | 10 | 10 | 2 | 2 | 28 | 28 | 10 |
| wcat-b | 31 | 21 | 20 | 6 | 5 | 26 | 25 | 20 |
| ceiling | 31 | 14 | 14 | 4 | 4 | 25 | 24 | 4 |
| gate-key | 31 | 31 | 31 | 28 | 28 | 31 | 31 | 31 |
| gate-none | 31 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| mem0-b | 31 | 20 | 20 | 8 | 8 | 28 | 28 | 15 |
| openviking-b | 31 | 14 | 14 | 1 | 1 | 27 | 26 | 5 |

## Scores, judge gpt (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 31 | 10 | 10 | 2 | 2 | 28 | 28 | 10 |
| wcat-b | 31 | 21 | 20 | 6 | 5 | 26 | 25 | 20 |
| ceiling | 31 | 14 | 14 | 4 | 4 | 25 | 24 | 4 |
| gate-key | 31 | 31 | 30 | 28 | 27 | 31 | 30 | 30 |
| gate-none | 31 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| mem0-b | 31 | 20 | 20 | 8 | 8 | 28 | 28 | 15 |
| openviking-b | 31 | 14 | 14 | 1 | 1 | 27 | 26 | 5 |

## Calls, tokens and time per row (medians)

| Row | memory med / P90 | orient. med | chars/call | input tok | output tok | s/task | s/mem call |
|---|---|---:|---:|---:|---:|---:|---:|
| wcat-a | 7.0 / 10.0 | 2.0 | 2808.0 | 60350.0 | 663.0 | 55.8 | 1.94 |
| wcat-b | 4.0 / 9.0 | 1.0 | 2683.5 | 32606.0 | 385.0 | 36.5 | 2.06 |
| ceiling | 6.0 / 10.0 | 0.0 | 8963.0 | 96989.0 | 737.0 | 38.8 | 0.01 |
| gate-key | 1.0 / 2.0 | 0.0 | 516.5 | 9483.0 | 159.0 | 19.3 | 0.0 |
| gate-none | 0.0 / 0.0 | 0.0 | 8545.0 | 13593.0 | 250.0 | 22.0 | None |
| mem0-b | 4.0 / 10.0 | 1.0 | 10025.0 | 37761.0 | 304.0 | 30.4 | 1.16 |
| openviking-b | 5.0 / 10.0 | 4.0 | 3572.0 | 85099.0 | 677.0 | 48.0 | 0.11 |
