# Memory round 2, stage 2, 1x

Questions (8): u01, u02, u03, u04, u05, u06, u07, u08

Agent: Hermes, gpt-5.6-terra, provider openai-codex. One session per row and question. Pilot numbers decide nothing (DESIGN 2).

- Canary (<run>/unseen/canary-rivals/canary.json): probes passed per row: wcat-b 23/23, mem0-b 13/13.
- Judge calibration on the stage keys: claude 34/34, gpt 34/34 planted items judged as expected.
- Data checks failing (<round>/data/unseen/1x/checks/1x.md): roles. The owner decides on them; the data is not frozen, and a data change reruns the stages.

Finished sessions are recounted under the current counting rule whenever a report is written (memory_r2.recount), so a stage's numbers can differ from a report written under an older rule.
gate-key gets an empty memory/context.md on an unanswerable question: its «нет данных» there shows only that it invents nothing.

Wall time of this run: sessions 102 s (16 sessions, cached ones included, 5 at a time), judging 18 s (8 sheets per judge, 5 at a time per judge). The review's time is in reviews/.
Preflight passed: every row's own search ran on the known record (k26, «9:40») and every store matched its build, in 10.1 s; what each row found is in <run>/unseen/stage-2-unseen-run-1/preflight/preflight.json.

Run dates (UTC) per row: wcat-b: 2026-12-03; mem0-b: 2026-12-03

Web named in commands (the proxy refuses every host but the model's and the row's own): none

## Gates

| Gate | Status | Detail |
|---|---|---|
| G1 mechanics | pass | "" |
| G2 leaks | pass | "" |
| G3 parity | pass | "" |
| G4 behaviour | FAIL | mem0-b: 33% of calls printed over 12,000 characters |
| G5 gates and data | pass | "" |
| G6 setup health | pass | "" |
| G7 judges | pending | {"answers": 16, "verdict_same": 14, "source_same": 16, "kappa": 0.746} |
| G8 review | pending | reviews/stage-<n>-<size>.md by an independent agent |
| G9 tool errors | pass | "" |
| G10 expectations | pass | "" |

## Scores, judge claude, big-output form, the headline (out of n)

A call's output counts as ⌈characters / 12,000⌉ calls, for every row. Acc@10 is the same in both forms: it is limited by the hard stop of 10 calls only.

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src |
|---|---:|---:|---:|---:|---:|---:|---:|
| wcat-b | 8 | 5 | 4 | 5 | 4 | 5 | 4 |
| mem0-b | 8 | 5 | 5 | 2 | 2 | 7 | 7 |

## Scores, judge gpt, big-output form, the headline (out of n)

A call's output counts as ⌈characters / 12,000⌉ calls, for every row. Acc@10 is the same in both forms: it is limited by the hard stop of 10 calls only.

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src |
|---|---:|---:|---:|---:|---:|---:|---:|
| wcat-b | 8 | 4 | 3 | 4 | 3 | 4 | 3 |
| mem0-b | 8 | 4 | 4 | 1 | 1 | 6 | 6 |

## Scores, judge claude, plain form (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src |
|---|---:|---:|---:|---:|---:|---:|---:|
| wcat-b | 8 | 5 | 4 | 5 | 4 | 5 | 4 |
| mem0-b | 8 | 5 | 5 | 2 | 2 | 7 | 7 |

## Scores, judge gpt, plain form (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src |
|---|---:|---:|---:|---:|---:|---:|---:|
| wcat-b | 8 | 4 | 3 | 4 | 3 | 4 | 3 |
| mem0-b | 8 | 4 | 4 | 1 | 1 | 6 | 6 |

## Calls, tokens and time per row (medians)

| Row | memory med / P90 | orient. med | chars/call | input tok | output tok | s/task | s/mem call |
|---|---|---:|---:|---:|---:|---:|---:|
| wcat-b | 1.5 / 4.0 | 1.0 | 3649.5 | 21239.0 | 206.5 | 23.95 | 2.44 |
| mem0-b | 3.0 / 6.0 | 1.0 | 10025.0 | 30577.5 | 263.5 | 25.35 | 1.0 |
