# Memory round 2, stage 3, 1x

Questions (15): k02, k08, k01, k05, k19, k10, k13, k24, k14, k28, k06, k09, k20, k16, k11

Agent: Hermes, gpt-5.6-terra, provider openai-codex. One session per row and question. Pilot numbers decide nothing (DESIGN 2).

- Canary (<run>/canary/canary.json): probes passed per row: wcat-a 23/23, wcat-b 23/23, ceiling 28/28, gate-key 7/7, gate-none 3/3.
- Judge calibration on the stage keys: claude 69/69, gpt 69/69 planted items judged as expected.
- Data checks failing (<round>/data/1x/checks/1x.md): roles, style.giveaway. The owner decides on them; the data is not frozen, and a data change reruns the stages.

Finished sessions are recounted under the current counting rule whenever a report is written (memory_r2.recount), so a stage's numbers can differ from a report written under an older rule.
gate-key gets an empty memory/context.md on an unanswerable question: its «нет данных» there shows only that it invents nothing.

Run dates (UTC) per row: wcat-a: 2026-11-30, 2026-12-01; wcat-b: 2026-11-30, 2026-12-01; ceiling: 2026-11-30, 2026-12-01; gate-key: 2026-11-30, 2026-12-01; gate-none: 2026-12-01

Web named in commands (the proxy refuses every host but the model's and the row's own): gate-none/k13: html.duckduckgo.com; gate-none/k14: www.google.com; gate-none/k20: www.google.com

## Gates

| Gate | Status | Detail |
|---|---|---|
| G1 mechanics | pass | "" |
| G2 leaks | pass | "" |
| G3 parity | pass | "" |
| G4 behaviour | FAIL | wcat-a: median memory calls 7.0 > 5; wcat-a: P90 memory calls 10.0 > 8; wcat-a: a session used 5 orientation calls > 4; ceiling: P90 memory calls 10.0 > 8; ceiling: 36% of calls printed over 12,000 characters (reported: the ceiling's raw search output) |
| G5 gates and data | pass | "" |
| G6 setup health | pass | "" |
| G7 judges | pending | {"answers": 75, "verdict_same": 74, "source_same": 75, "kappa": 0.971} |
| G8 review | pass | <round>/reviews/stage-3-1x.md: verdict: go |

## Scores, judge claude (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 15 | 4 | 4 | 1 | 1 | 11 | 11 | 4 |
| wcat-b | 15 | 10 | 10 | 4 | 4 | 11 | 11 | 10 |
| ceiling | 15 | 10 | 10 | 5 | 5 | 13 | 12 | 2 |
| gate-key | 15 | 15 | 15 | 15 | 15 | 15 | 15 | 15 |
| gate-none | 15 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |

## Scores, judge gpt (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 15 | 4 | 4 | 1 | 1 | 11 | 11 | 4 |
| wcat-b | 15 | 10 | 10 | 4 | 4 | 11 | 11 | 10 |
| ceiling | 15 | 10 | 10 | 5 | 5 | 13 | 12 | 2 |
| gate-key | 15 | 15 | 15 | 15 | 15 | 15 | 15 | 15 |
| gate-none | 15 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |

## Calls, tokens and time per row (medians)

| Row | memory med / P90 | orient. med | chars/call | input tok | output tok | s/task | s/mem call |
|---|---|---:|---:|---:|---:|---:|---:|
| wcat-a | 7.0 / 10.0 | 3.0 | 2808.0 | 54166.0 | 656.0 | 51.6 | 1.76 |
| wcat-b | 3.0 / 7.0 | 1.0 | 2840.0 | 32372.0 | 310.0 | 29.7 | 0.94 |
| ceiling | 5.0 / 10.0 | 0.0 | 10855.0 | 64615.0 | 649.0 | 31.7 | 0.01 |
| gate-key | 1.0 / 2.0 | 0.0 | 892.0 | 9521.0 | 186.0 | 17.2 | 0.0 |
| gate-none | 0.0 / 0.0 | 0.0 | 8545.0 | 9013.0 | 200.0 | 34.5 | None |
