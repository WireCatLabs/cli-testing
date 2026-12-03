# Memory round 2, stage 2, 10x

Questions (8): u01, u02, u03, u04, u05, u06, u07, u08

Agent: Hermes, gpt-5.6-terra, provider openai-codex. One session per row and question. Pilot numbers decide nothing (DESIGN 2).

- Canary (<round>/runs/10x/unseen/canary-rivals/canary.json): probes passed per row: wcat-b 23/23, mem0-b 13/13.
- Judge calibration on the stage keys: claude 35/35, gpt 35/35 planted items judged as expected.
- Data checks failing (<round>/data/unseen/10x/checks/10x.md): roles. The owner decides on them; the data is not frozen, and a data change reruns the stages.

Finished sessions are recounted under the current counting rule whenever a report is written (memory_r2.recount), so a stage's numbers can differ from a report written under an older rule.
gate-key gets an empty memory/context.md on an unanswerable question: its «нет данных» there shows only that it invents nothing.

Wall time of this run: sessions 122 s (16 sessions, cached ones included, 5 at a time), judging 17 s (8 sheets per judge, 5 at a time per judge). The review's time is in reviews/.
Preflight passed: every row's own search ran on the known record (k26, «621») and every store matched its build, in 11.7 s; what each row found is in <round>/runs/10x/unseen/stage-2-unseen-run-1/preflight/preflight.json.

Run dates (UTC) per row: wcat-b: 2026-12-03; mem0-b: 2026-12-03

Web named in commands (the proxy refuses every host but the model's and the row's own): none

## Gates

| Gate | Status | Detail |
|---|---|---|
| G1 mechanics | pass | "" |
| G2 leaks | pass | "" |
| G3 parity | pass | "" |
| G4 behaviour | FAIL | mem0-b: 10% of calls printed over 12,000 characters |
| G5 gates and data | pass | "" |
| G6 setup health | pass | "" |
| G7 judges | pending | {"answers": 16, "verdict_same": 16, "source_same": 15, "kappa": 1.0} |
| G8 review | pending | reviews/stage-<n>-<size>.md by an independent agent |
| G9 tool errors | pass | "" |
| G10 expectations | pass | "" |

## Scores, judge claude, big-output form, the headline (out of n)

A call's output counts as ⌈characters / 12,000⌉ calls, for every row. Acc@10 is the same in both forms: it is limited by the hard stop of 10 calls only.

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src |
|---|---:|---:|---:|---:|---:|---:|---:|
| wcat-b | 8 | 5 | 4 | 4 | 3 | 6 | 5 |
| mem0-b | 8 | 6 | 6 | 2 | 2 | 6 | 6 |

## Scores, judge gpt, big-output form, the headline (out of n)

A call's output counts as ⌈characters / 12,000⌉ calls, for every row. Acc@10 is the same in both forms: it is limited by the hard stop of 10 calls only.

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src |
|---|---:|---:|---:|---:|---:|---:|---:|
| wcat-b | 8 | 5 | 3 | 4 | 2 | 6 | 4 |
| mem0-b | 8 | 6 | 6 | 2 | 2 | 6 | 6 |

## Scores, judge claude, plain form (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src |
|---|---:|---:|---:|---:|---:|---:|---:|
| wcat-b | 8 | 5 | 4 | 4 | 3 | 6 | 5 |
| mem0-b | 8 | 6 | 6 | 2 | 2 | 6 | 6 |

## Scores, judge gpt, plain form (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src |
|---|---:|---:|---:|---:|---:|---:|---:|
| wcat-b | 8 | 5 | 3 | 4 | 2 | 6 | 4 |
| mem0-b | 8 | 6 | 6 | 2 | 2 | 6 | 6 |

## Calls, tokens and time per row (medians)

| Row | memory med / P90 | orient. med | chars/call | input tok | output tok | s/task | s/mem call |
|---|---|---:|---:|---:|---:|---:|---:|
| wcat-b | 2.0 / 6.0 | 1.0 | 3756.5 | 24775.5 | 355.0 | 38.05 | 0.75 |
| mem0-b | 3.0 / 3.0 | 1.0 | 6894.0 | 24965.0 | 267.0 | 27.85 | 1.05 |
