# Memory round 2, stage 1, 1x

Questions (2): k02, k08

Agent: Hermes, gpt-5.6-terra, provider openai-codex. One session per row and question. Pilot numbers decide nothing (DESIGN 2).

- Canary (<run>/canary/canary.json): probes passed per row: wcat-a 23/23, wcat-b 23/23, ceiling 28/28, gate-key 7/7, gate-none 3/3.
- Judge calibration on the stage keys: claude 65/65, gpt 65/65 planted items judged as expected.
- Data checks failing (<round>/data/1x/checks/1x.md): roles, style.giveaway. The owner decides on them; the data is not frozen, and a data change reruns the stages.

## Gates

| Gate | Status | Detail |
|---|---|---|
| G1 mechanics | pass | "" |
| G2 leaks | pass | "" |
| G3 parity | pass | "" |
| G4 behaviour | pass | ceiling: 33% of calls printed over 12,000 characters (reported: the ceiling's raw search output) |
| G5 gates and data | pass | "" |
| G6 setup health | pass | "" |
| G7 judges | pass | {"answers": 10, "verdict_same": 10, "source_same": 10, "kappa": 1.0} |
| G8 review | pass | <round>/reviews/stage-1-1x.md: verdict: go |

## Scores, judge claude (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 2 | 2 | 2 | 1 | 1 | 2 | 2 | 2 |
| wcat-b | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| ceiling | 2 | 2 | 2 | 1 | 1 | 2 | 2 | 1 |
| gate-key | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| gate-none | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Scores, judge gpt (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src | Pass@5 big src |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| wcat-a | 2 | 2 | 2 | 1 | 1 | 2 | 2 | 2 |
| wcat-b | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| ceiling | 2 | 2 | 2 | 1 | 1 | 2 | 2 | 1 |
| gate-key | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| gate-none | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Calls, tokens and time per row (medians)

| Row | memory med / P90 | orient. med | chars/call | input tok | output tok | s/task | s/mem call |
|---|---|---:|---:|---:|---:|---:|---:|
| wcat-a | 2.5 / 4.0 | 3.0 | 2808.0 | 34366.5 | 503.5 | 35.15 | 0.81 |
| wcat-b | 1.0 / 1.0 | 1.0 | 3834.0 | 16582.0 | 144.5 | 18.9 | 2.38 |
| ceiling | 3.5 / 5.0 | 0.0 | 9608.5 | 67680.0 | 450.0 | 23.15 | 0.01 |
| gate-key | 1.0 / 1.0 | 0.0 | 409.0 | 8961.0 | 141.0 | 14.65 | 0.01 |
| gate-none | 0.0 / 0.0 | 1.5 | 8545.0 | 30952.0 | 365.0 | 24.2 | None |
