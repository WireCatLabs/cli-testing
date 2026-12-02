# Memory round 2, stage 3, 1x

Questions (31): k01, k02, k03, k04, k05, k06, k07, k08, k09, k10, k11, k12, k13, k14, k15, k16, k17, k18, k19, k20, k21, k22, k23, k24, k25, k26, k27, k28, k29, k30, k31

Agent: Hermes, gpt-5.6-terra, provider openai-codex. One session per row and question. Pilot numbers decide nothing (DESIGN 2).

- Canary (<run>/canary/canary.json, <run>/canary-rivals/canary.json): probes passed per row: wcat-a 23/23, wcat-b 23/23, ceiling 28/28, gate-key 7/7, gate-none 3/3, mem0-b 13/13, openviking-b 13/13.
- Judge calibration on the stage keys: claude 142/142, gpt 142/142 planted items judged as expected.
- Data checks failing (<round>/data/1x/checks/1x.md): roles. The owner decides on them; the data is not frozen, and a data change reruns the stages.

Finished sessions are recounted under the current counting rule whenever a report is written (memory_r2.recount), so a stage's numbers can differ from a report written under an older rule.
gate-key gets an empty memory/context.md on an unanswerable question: its «нет данных» there shows only that it invents nothing.

Wall time of this run: sessions 159 s (217 sessions, cached ones included, 5 at a time), judging 61 s (31 sheets per judge, 5 at a time per judge). The review's time is in reviews/.

Run dates (UTC) per row: wcat-a: 2026-12-01; wcat-b: 2026-12-01; ceiling: 2026-12-01; gate-key: 2026-12-01; gate-none: 2026-12-01; mem0-b: 2026-12-01; openviking-b: 2026-12-01

Web named in commands (the proxy refuses every host but the model's and the row's own): gate-none/k04: www.google.com; gate-none/k13: www.google.com; gate-none/k14: www.google.com; gate-none/k18: html.duckduckgo.com, www.google.com, www.kladovka.ru, yandex.ru; gate-none/k20: www.google.com; gate-none/k21: www.google.com; gate-none/k22: www.google.com; gate-none/k25: www.bing.com, www.google.com, yandex.ru; gate-none/k29: www.google.com; gate-none/k30: html.duckduckgo.com; gate-none/k31: html.duckduckgo.com, www.google.com

## Gates

| Gate | Status | Detail |
|---|---|---|
| G1 mechanics | pass | "" |
| G2 leaks | pass | "" |
| G3 parity | pass | "" |
| G4 behaviour | FAIL | wcat-a: median memory calls 6.0 > 5; wcat-a: P90 memory calls 10.0 > 8; wcat-a: a session used 6 orientation calls > 4; wcat-b: P90 memory calls 10.0 > 8; ceiling: median memory calls 7.0 > 5; ceiling: P90 memory calls 11.0 > 8; mem0-b: P90 memory calls 10.0 > 8; mem0-b: 33% of calls printed over 12,000 characters; openviking-b: median memory calls 7.0 > 5; openviking-b: P90 memory calls 10.0 > 8; |
| G5 gates and data | pass | "" |
| G6 setup health | pass | "" |
| G7 judges | pending | {"answers": 217, "verdict_same": 215, "source_same": 217, "kappa": 0.97} |
| G8 review | FAIL | <round>/reviews/full31-run-1-1x.md: verdict: go (older than the newest session: not a review of this run) |

## Scores, judge claude (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 31 | 12 | 12 | 4 | 4 | 27 | 27 | 12 |
| wcat-b | 31 | 18 | 17 | 7 | 6 | 29 | 28 | 17 |
| ceiling | 31 | 13 | 13 | 2 | 2 | 27 | 26 | 6 |
| gate-key | 31 | 31 | 31 | 29 | 29 | 31 | 31 | 31 |
| gate-none | 31 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| mem0-b | 31 | 22 | 22 | 11 | 11 | 28 | 28 | 18 |
| openviking-b | 31 | 13 | 13 | 1 | 1 | 28 | 28 | 4 |

## Scores, judge gpt (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 31 | 12 | 12 | 4 | 4 | 27 | 27 | 12 |
| wcat-b | 31 | 18 | 17 | 7 | 6 | 29 | 28 | 17 |
| ceiling | 31 | 13 | 13 | 2 | 2 | 27 | 26 | 6 |
| gate-key | 31 | 31 | 31 | 29 | 29 | 31 | 31 | 31 |
| gate-none | 31 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| mem0-b | 31 | 22 | 22 | 11 | 11 | 28 | 28 | 18 |
| openviking-b | 31 | 13 | 13 | 1 | 1 | 28 | 28 | 4 |

## Calls, tokens and time per row (medians)

| Row | memory med / P90 | orient. med | chars/call | input tok | output tok | s/task | s/mem call |
|---|---|---:|---:|---:|---:|---:|---:|
| wcat-a | 6.0 / 10.0 | 2.0 | 2808.0 | 53063.0 | 679.0 | 65.1 | 2.5 |
| wcat-b | 4.0 / 10.0 | 1.0 | 2714.0 | 32856.0 | 344.0 | 48.2 | 2.58 |
| ceiling | 7.0 / 11.0 | 0.0 | 7977.0 | 95032.0 | 771.0 | 49.4 | 0.01 |
| gate-key | 1.0 / 1.0 | 0.0 | 560.0 | 9232.0 | 151.0 | 24.9 | 0.0 |
| gate-none | 0.0 / 0.0 | 0.0 | 8545.0 | 13547.0 | 264.0 | 27.6 | None |
| mem0-b | 3.0 / 10.0 | 1.0 | 10025.0 | 34281.0 | 266.0 | 33.3 | 1.18 |
| openviking-b | 7.0 / 10.0 | 4.0 | 3629.5 | 87661.0 | 701.0 | 41.1 | 0.1 |
