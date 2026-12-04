# Memory round 2, stage 2, 1x

Questions (31): k01, k02, k03, k04, k05, k06, k07, k08, k09, k10, k11, k12, k13, k14, k15, k16, k17, k18, k19, k20, k21, k22, k23, k24, k25, k26, k27, k28, k29, k30, k31

Agent: Hermes, gpt-5.6-terra, provider openai-codex. One session per row and question. Pilot numbers decide nothing (DESIGN 2).

- Canary (<run>/rivals-hindsight/canary-rivals/canary.json): probes passed per row: hindsight-b 13/13.
- Judge calibration on the stage keys: claude 142/142, gpt 142/142 planted items judged as expected.
- Data checks failing (<round>/data/1x/checks/1x.md): roles. The owner decides on them; the data is not frozen, and a data change reruns the stages.

Finished sessions are recounted under the current counting rule whenever a report is written (memory_r2.recount), so a stage's numbers can differ from a report written under an older rule.
gate-key gets an empty memory/context.md on an unanswerable question: its «нет данных» there shows only that it invents nothing.

Wall time of this run: sessions 433 s (31 sessions, cached ones included, 1 at a time), judging 42 s (31 sheets per judge, 5 at a time per judge). The review's time is in reviews/.
Preflight passed: every row's own search ran on the known record (k26, «9:40») and every store matched its build, in 63.3 s; what each row found is in <run>/rivals-hindsight/stage-2-hindsight-b-run-0/preflight/preflight.json.

Run dates (UTC) per row: hindsight-b: 2026-12-03, 2026-12-04

Web named in commands (the proxy refuses every host but the model's and the row's own): none

## Gates

| Gate | Status | Detail |
|---|---|---|
| G1 mechanics | FAIL | hindsight-b/k03: shim state does not match its log; hindsight-b/k05: shim state does not match its log; hindsight-b/k07: shim state does not match its log; hindsight-b/k08: shim state does not match its log; hindsight-b/k11: shim state does not match its log; hindsight-b/k16: shim state does not match its log; hindsight-b/k17: shim state does not match its log; hindsight-b/k18: shim state does not |
| G2 leaks | pass | "" |
| G3 parity | pass | "" |
| G4 behaviour | FAIL | hindsight-b: a session used 5 orientation calls > 4; hindsight-b: 50% of calls printed over 12,000 characters |
| G5 gates and data | pass | "" |
| G6 setup health | pass | "" |
| G7 judges | pass | {"answers": 31, "verdict_same": 31, "source_same": 31, "kappa": 1.0} |
| G8 review | pending | reviews/stage-<n>-<size>.md by an independent agent |
| G9 tool errors | pass | "" |
| G10 expectations | pass | "" |

## Scores, judge claude, big-output form, the headline (out of n)

A call's output counts as ⌈characters / 12,000⌉ calls, for every row. Acc@10 is the same in both forms: it is limited by the hard stop of 10 calls only.

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src |
|---|---:|---:|---:|---:|---:|---:|---:|
| hindsight-b | 31 | 16 | 13 | 6 | 6 | 25 | 22 |

## Scores, judge gpt, big-output form, the headline (out of n)

A call's output counts as ⌈characters / 12,000⌉ calls, for every row. Acc@10 is the same in both forms: it is limited by the hard stop of 10 calls only.

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src |
|---|---:|---:|---:|---:|---:|---:|---:|
| hindsight-b | 31 | 16 | 13 | 6 | 6 | 25 | 22 |

## Scores, judge claude, plain form (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src |
|---|---:|---:|---:|---:|---:|---:|---:|
| hindsight-b | 31 | 23 | 20 | 13 | 11 | 25 | 22 |

## Scores, judge gpt, plain form (out of n)

| Row | n | Pass@5 | Pass@5 src | Pass@2 | Pass@2 src | Acc@10 | Acc@10 src |
|---|---:|---:|---:|---:|---:|---:|---:|
| hindsight-b | 31 | 23 | 20 | 13 | 11 | 25 | 22 |

## Calls, tokens and time per row (medians)

| Row | memory med / P90 | orient. med | chars/call | input tok | output tok | s/task | s/mem call |
|---|---|---:|---:|---:|---:|---:|---:|
| hindsight-b | 3.0 / 5.0 | 1.0 | 14467.0 | 49491.0 | 361.0 | 174.3 | 59.54 |
