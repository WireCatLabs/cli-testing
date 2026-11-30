# Memory round 2, stage 2, 1x

Questions (5): k02, k08, k01, k05, k19

Agent: Hermes, gpt-5.6-terra, provider openai-codex. One session per row and question. Pilot numbers decide nothing (DESIGN 2).

- Canary (<run>/canary/canary.json): probes passed per row: wcat-a 23/23, wcat-b 23/23, ceiling 28/28, gate-key 7/7, gate-none 3/3.
- Judge calibration on the stage keys: claude 65/65, gpt 65/65 planted items judged as expected.
- Data checks failing (<round>/data/1x/checks/1x.md): roles, style.giveaway. The owner decides on them; the data is not frozen, and a data change reruns the stages.

Finished sessions are recounted under the current counting rule whenever a report is written (memory_r2.recount), so a stage's numbers can differ from a report written under an older rule.
gate-key gets an empty memory/context.md on an unanswerable question: its «нет данных» there shows only that it invents nothing.

Web use (reported, RISK-4): gate-none/k19: html.duckduckgo.com, www.google.com

## Gates

| Gate | Status | Detail |
|---|---|---|
| G1 mechanics | pass | "" |
| G2 leaks | pass | "" |
| G3 parity | pass | "" |
| G4 behaviour | FAIL | wcat-a: median memory calls 7.0 > 5; wcat-a: P90 memory calls 10.0 > 8; wcat-a: a session used 5 orientation calls > 4; wcat-a: 6% of calls printed over 12,000 characters; wcat-b: P90 memory calls 10.0 > 8; ceiling: P90 memory calls 10.0 > 8; ceiling: 25% of calls printed over 12,000 characters (reported: the ceiling's raw search output) |
| G5 gates and data | pass | "" |
| G6 setup health | pass | "" |
| G7 judges | pass | {"answers": 25, "verdict_same": 25, "source_same": 25, "kappa": 1.0} |
| G8 review | FAIL | <round>/reviews/stage-2-1x.md: verdict: no-go |

## Scores, judge claude (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 5 | 2 | 2 | 1 | 1 | 4 | 4 | 2 |
| wcat-b | 5 | 4 | 4 | 2 | 2 | 4 | 4 | 4 |
| ceiling | 5 | 3 | 3 | 1 | 1 | 5 | 5 | 1 |
| gate-key | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| gate-none | 5 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |

## Scores, judge gpt (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 5 | 2 | 2 | 1 | 1 | 4 | 4 | 2 |
| wcat-b | 5 | 4 | 4 | 2 | 2 | 4 | 4 | 4 |
| ceiling | 5 | 3 | 3 | 1 | 1 | 5 | 5 | 1 |
| gate-key | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| gate-none | 5 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |

## Calls, tokens and time per row (medians)

| Row | memory med / P90 | orient. med | chars/call | input tok | output tok | s/task | s/mem call |
|---|---|---:|---:|---:|---:|---:|---:|
| wcat-a | 7.0 / 10.0 | 3.0 | 2808.0 | 83619.0 | 656.0 | 51.6 | 0.76 |
| wcat-b | 4.0 / 10.0 | 1.0 | 2782.0 | 26398.0 | 310.0 | 29.7 | 0.97 |
| ceiling | 5.0 / 10.0 | 0.0 | 10747.5 | 62652.0 | 680.0 | 31.5 | 0.01 |
| gate-key | 1.0 / 2.0 | 0.0 | 321.0 | 9521.0 | 157.0 | 15.5 | 0.0 |
| gate-none | 0.0 / 0.0 | 0.0 | 8545.0 | 21032.0 | 322.0 | 23.1 | None |
