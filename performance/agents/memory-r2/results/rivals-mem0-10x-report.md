# Memory round 2 at 10x: Mem0 (raw adds) against the 10x Moscow runs (2026-12-03)

> **wcat rows here are wcat 3.10.8, superseded.** The current numbers for every row are the joint sheets with wcat
> 3.10.11: see wcat-3111-report.md (FULL-31-wcat-3.10.11.md in the round folder), which replace this file's tables.

## Why

FULL-31 at 10x ran without Mem0: its free plan was read as 1,000 reads a month. The owner's dashboard showed 10,000
(AM-14), so mem0-b ran at 10x too. Question: does wcat's lead over Mem0 hold when the archive grows to 15,000 records?

## Setup

- Store: hosted Mem0, `infer=False` (raw adds, not its best; its extraction was piloted and not built, AM-19), 6,042 units
  of 6,042 added, 14,991 memories (9 records repeat another's text), user `r2-10x-3e811c73-raw`.
- Sessions as in FULL-31 at 10x: Hermes on gpt-5.6-terra, prompt r2-1, Europe/Moscow, closed network, stop at 10
  memory calls. Canary and a 2-session pilot (k02, k08), then an independent review (`reviews/stage-1-rivals-mem0.md`,
  go), then 31 × 3 in `rivals-mem0/stage-2-rivals`, `stage-2-repeat-1`, `stage-2-repeat-2`. Preflight passed each run.
- Judging: run n on shared blind sheets with the 10x run n (`base-run-1` = batch-1 + batch-2 copied unchanged,
  `run-2`, `run-3`), Claude and GPT. Output `rivals-mem0/joint-msk-run-1..3`. Reused verdicts that changed: 6, 6, 0.

## Results: mean of 3 runs (min–max), Claude judge

| Row | Pass@5 src, big-output | Pass@5 src, plain | Pass@2 src, plain | Acc@10 src |
|---|---|---|---|---|
| **mem0-b** | **14.3 (14–15)** | **17.0 (16–18)** | **6.3 (5–7)** | **23.7 (23–25)** |
| wcat-b | 14.0 (13–15) | 14.3 (13–16) | 8.7 (7–10) | 19.0 (19–19) |
| wcat-a | 12.7 (12–13) | 13.0 (13–13) | 4.7 (3–7) | 19.3 (18–20) |
| ceiling (never ranked) | 0.7 (0–1) | 11.3 (7–16) | 1.0 (0–2) | 20.0 (19–21) |
| gate-key | 29.3 (29–30) | 29.3 (29–30) | 27.3 (27–28) | 29.7 (29–30) |
| gate-none | 5.0 | 5.0 | 5.0 | 5.0 |

GPT gives the same picture (mem0-b 14.0 big-output, 16.7 plain, 23.7 Acc@10; wcat-b 14.3, 14.7, 19.7).

Behaviour: G4 fails in every run (18–28% of calls print over 12,000 characters; Mem0 returns whole documents, top-k
10), so the big-output form charges it; G1, G9, G10 pass.

## What it showed

- At 10x, Mem0 with raw adds is level with wcat-b on the headline (14.3 vs 14.0) and ahead in the plain form (17.0 vs
  14.3) and on Acc@10 (23.7 vs 19.0). wcat-b stays ahead on Pass@2 (8.7 vs 6.3).
- At 1x, mem0-b was below wcat-b (16.3 vs 22.7 headline; RIVALS-2.md at 1x). Interpretation: wcat loses more than
  Mem0 as the archive grows; worth a look at wcat's 10x misses before any public claim. Not a ranking yet: one rival
  configuration, 3 runs.

## Not measured

Mem0 at its best (`infer=True`); Mem0's cost per read (free plan); 10x reads used against the plan (estimated 370–560).
