# Memory round 2, stage 3, 1x

Questions (31): k01, k02, k03, k04, k05, k06, k07, k08, k09, k10, k11, k12, k13, k14, k15, k16, k17, k18, k19, k20, k21, k22, k23, k24, k25, k26, k27, k28, k29, k30, k31

Agent: Hermes, gpt-5.6-terra, provider openai-codex. One session per row and question. Pilot numbers decide nothing (DESIGN 2).

- Canary (<run>/canary/canary.json, <run>/canary-rivals/canary.json): probes passed per row: wcat-a 23/23, wcat-b 23/23, ceiling 28/28, gate-key 7/7, gate-none 3/3, mem0-b 13/13, openviking-b 13/13.
- Judge calibration on the stage keys: claude 142/142, gpt 142/142 planted items judged as expected.
- Data checks failing (<round>/data/1x/checks/1x.md): roles. The owner decides on them; the data is not frozen, and a data change reruns the stages.

Finished sessions are recounted under the current counting rule whenever a report is written (memory_r2.recount), so a stage's numbers can differ from a report written under an older rule.
gate-key gets an empty memory/context.md on an unanswerable question: its «нет данных» there shows only that it invents nothing.

Wall time of this run: sessions 308 s (217 sessions, cached ones included, 5 at a time), judging 107 s (31 sheets per judge, 5 at a time per judge). The review's time is in reviews/.

Run dates (UTC) per row: wcat-a: 2026-12-01; wcat-b: 2026-12-01; ceiling: 2026-12-01; gate-key: 2026-12-01; gate-none: 2026-12-01; mem0-b: 2026-12-01; openviking-b: 2026-12-01

Web named in commands (the proxy refuses every host but the model's and the row's own): gate-none/k13: www.google.com; gate-none/k14: duckduckgo.com, www.bing.com, www.google.com, yandex.com; gate-none/k16: www.google.com; gate-none/k18: www.google.com; gate-none/k20: www.google.com; gate-none/k21: html.duckduckgo.com; gate-none/k25: www.google.com; gate-none/k29: www.bing.com, www.google.com, yandex.ru; gate-none/k30: www.google.com; gate-none/k31: www.google.com

## Gates

| Gate | Status | Detail |
|---|---|---|
| G1 mechanics | pass | "" |
| G2 leaks | pass | "" |
| G3 parity | pass | "" |
| G4 behaviour | FAIL | wcat-a: median memory calls 7.0 > 5; wcat-a: P90 memory calls 10.0 > 8; wcat-a: a session used 5 orientation calls > 4; wcat-b: P90 memory calls 10.0 > 8; ceiling: P90 memory calls 10.0 > 8; mem0-b: P90 memory calls 10.0 > 8; mem0-b: 31% of calls printed over 12,000 characters; openviking-b: median memory calls 6.0 > 5; openviking-b: P90 memory calls 10.0 > 8; openviking-b: a session used 5 orient |
| G5 gates and data | pass | "" |
| G6 setup health | pass | "" |
| G7 judges | pending | {"answers": 217, "verdict_same": 215, "source_same": 216, "kappa": 0.972} |
| G8 review | pending | reviews/stage-<n>-1x.md by an independent agent |

## Scores, judge claude (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 31 | 9 | 8 | 4 | 3 | 26 | 25 | 8 |
| wcat-b | 31 | 19 | 18 | 7 | 6 | 28 | 27 | 18 |
| ceiling | 31 | 17 | 17 | 3 | 3 | 26 | 25 | 7 |
| gate-key | 31 | 31 | 31 | 28 | 28 | 31 | 31 | 31 |
| gate-none | 31 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| mem0-b | 31 | 22 | 22 | 9 | 9 | 28 | 28 | 19 |
| openviking-b | 31 | 11 | 11 | 1 | 1 | 28 | 28 | 3 |

## Scores, judge gpt (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 31 | 9 | 8 | 4 | 3 | 26 | 25 | 8 |
| wcat-b | 31 | 19 | 18 | 7 | 6 | 28 | 27 | 18 |
| ceiling | 31 | 17 | 17 | 3 | 3 | 26 | 25 | 7 |
| gate-key | 31 | 31 | 31 | 28 | 28 | 31 | 31 | 31 |
| gate-none | 31 | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| mem0-b | 31 | 22 | 22 | 9 | 9 | 28 | 28 | 19 |
| openviking-b | 31 | 11 | 11 | 1 | 1 | 28 | 28 | 3 |

## Calls, tokens and time per row (medians)

| Row | memory med / P90 | orient. med | chars/call | input tok | output tok | s/task | s/mem call |
|---|---|---:|---:|---:|---:|---:|---:|
| wcat-a | 7.0 / 10.0 | 2.0 | 2808.0 | 59279.0 | 642.0 | 51.4 | 2.25 |
| wcat-b | 4.0 / 10.0 | 1.0 | 2646.5 | 36424.0 | 351.0 | 36.3 | 2.11 |
| ceiling | 5.0 / 10.0 | 0.0 | 8732.0 | 86320.0 | 739.0 | 36.4 | 0.01 |
| gate-key | 1.0 / 1.0 | 0.0 | 541.5 | 9331.0 | 158.0 | 20.4 | 0.0 |
| gate-none | 0.0 / 0.0 | 0.0 | 8545.0 | 13160.0 | 189.0 | 22.5 | None |
| mem0-b | 4.0 / 10.0 | 1.0 | 10025.0 | 37199.0 | 298.0 | 30.9 | 1.12 |
| openviking-b | 6.0 / 10.0 | 4.0 | 3568.0 | 106440.0 | 778.0 | 42.1 | 0.09 |
