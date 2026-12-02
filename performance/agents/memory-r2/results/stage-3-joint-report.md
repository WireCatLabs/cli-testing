# Memory round 2, stage 3, 1x

Questions (15): k02, k08, k01, k05, k19, k10, k13, k24, k14, k28, k06, k09, k20, k16, k11

Agent: Hermes, gpt-5.6-terra, provider openai-codex. One session per row and question. Pilot numbers decide nothing (DESIGN 2).

- Canary (<run>/canary/canary.json, <run>/canary-rivals/canary.json): probes passed per row: wcat-a 23/23, wcat-b 23/23, ceiling 28/28, gate-key 7/7, gate-none 3/3, mem0-b 13/13, openviking-b 13/13.
- Judge calibration on the stage keys: claude 69/69, gpt 69/69 planted items judged as expected.
- Data checks failing (<round>/data/1x/checks/1x.md): roles. The owner decides on them; the data is not frozen, and a data change reruns the stages.

Finished sessions are recounted under the current counting rule whenever a report is written (memory_r2.recount), so a stage's numbers can differ from a report written under an older rule.
gate-key gets an empty memory/context.md on an unanswerable question: its «нет данных» there shows only that it invents nothing.

Wall time of this run: sessions 7 s (105 sessions, cached ones included, 5 at a time), judging 0 s (15 sheets per judge, 5 at a time per judge). The review's time is in reviews/.

Run dates (UTC) per row: wcat-a: 2026-12-01; wcat-b: 2026-12-01; ceiling: 2026-12-01; gate-key: 2026-12-01; gate-none: 2026-12-01; mem0-b: 2026-12-01; openviking-b: 2026-12-01

Web named in commands (the proxy refuses every host but the model's and the row's own): gate-none/k13: www.google.com; gate-none/k14: www.google.com; gate-none/k20: www.google.com

## Gates

| Gate | Status | Detail |
|---|---|---|
| G1 mechanics | pass | "" |
| G2 leaks | pass | "" |
| G3 parity | pass | "" |
| G4 behaviour | FAIL | wcat-a: median memory calls 6.0 > 5; wcat-a: P90 memory calls 10.0 > 8; wcat-a: a session used 6 orientation calls > 4; wcat-a: 13% of searches used --limit > 20; ceiling: median memory calls 6.0 > 5; ceiling: P90 memory calls 11.0 > 8; mem0-b: 33% of calls printed over 12,000 characters; openviking-b: P90 memory calls 10.0 > 8; openviking-b: a session used 5 orientation calls > 4; openviking-b: 2 |
| G5 gates and data | pass | "" |
| G6 setup health | pass | "" |
| G7 judges | pass | {"answers": 105, "verdict_same": 105, "source_same": 105, "kappa": 1.0} |
| G8 review | pass | <round>/reviews/stage-3-joint-1x.md: verdict: go |

## Scores, judge claude (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 15 | 4 | 4 | 1 | 1 | 12 | 12 | 4 |
| wcat-b | 15 | 7 | 6 | 4 | 3 | 13 | 12 | 6 |
| ceiling | 15 | 6 | 6 | 1 | 1 | 12 | 12 | 4 |
| gate-key | 15 | 15 | 15 | 14 | 14 | 15 | 15 | 15 |
| gate-none | 15 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| mem0-b | 15 | 11 | 11 | 4 | 4 | 14 | 14 | 8 |
| openviking-b | 15 | 8 | 8 | 0 | 0 | 15 | 15 | 2 |

## Scores, judge gpt (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 15 | 4 | 4 | 1 | 1 | 12 | 12 | 4 |
| wcat-b | 15 | 7 | 6 | 4 | 3 | 13 | 12 | 6 |
| ceiling | 15 | 6 | 6 | 1 | 1 | 12 | 12 | 4 |
| gate-key | 15 | 15 | 15 | 14 | 14 | 15 | 15 | 15 |
| gate-none | 15 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| mem0-b | 15 | 11 | 11 | 4 | 4 | 14 | 14 | 8 |
| openviking-b | 15 | 8 | 8 | 0 | 0 | 15 | 15 | 2 |

## Calls, tokens and time per row (medians)

| Row | memory med / P90 | orient. med | chars/call | input tok | output tok | s/task | s/mem call |
|---|---|---:|---:|---:|---:|---:|---:|
| wcat-a | 6.0 / 10.0 | 3.0 | 2808.0 | 53063.0 | 696.0 | 73.2 | 2.31 |
| wcat-b | 5.0 / 8.0 | 1.0 | 2658.5 | 33353.0 | 421.0 | 55.2 | 3.41 |
| ceiling | 6.0 / 11.0 | 0.0 | 4476.0 | 61768.0 | 729.0 | 49.4 | 0.01 |
| gate-key | 1.0 / 2.0 | 0.0 | 580.0 | 9635.0 | 177.0 | 26.8 | 0.0 |
| gate-none | 0.0 / 0.0 | 0.0 | 8545.0 | 13452.0 | 244.0 | 28.0 | None |
| mem0-b | 3.0 / 7.0 | 1.0 | 10025.0 | 36903.0 | 307.0 | 34.8 | 1.17 |
| openviking-b | 5.0 / 10.0 | 4.0 | 3687.0 | 75266.0 | 682.0 | 34.9 | 0.13 |
