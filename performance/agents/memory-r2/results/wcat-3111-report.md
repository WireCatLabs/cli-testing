# Memory round 2: wcat 3.10.11 at 1x and 10x (AM-13, 2026-12-03)

## Why

@wirecat/wirecat 3.10.11 (cli-core 3.10.1) changed search: a message now matches on its chat title, sender and local
date, embeddings carry a header line, and the excerpt starts at the place that matched. Question: how much do wcat-a and
wcat-b gain over 3.10.8 (FULL-31-new-wcat at 1x, FULL-31 at 10x) in the same harness, with the same judges and the same
other rows? This feeds the public wcat-vs-rivals claims and the open Mem0 red flag (RIVALS-MEM0.md at 10x).

## Setup

- wcat 3.10.11 pinned in its own install, `tools/wcat-3.10.11`. Companions: tg-cli 0.144.2, mail-cli 0.43.2, files-cli 0.6.3,
  whatsapp-cli 0.55.0, max-cli 0.129.1. G0 reads back 3.10.11 (`pilot/config.json` in each family). The 3.10.8 install
  (`tools/wcat`) and stores are unchanged.
- Stores: a copy of the 3.10.8 store, embedded again by 3.10.11 the way a user upgrades it (`tg bench conversations embed`
  until nothing is left, then `sync`), in `stores/<size>/wcat-3.10.11`. Every message chunk got a new hash and an
  embedding (1x: 705 of 708 changed; 10x: 8,533 of 16,760 chunks changed, all 8,598 message chunks embedded). Documents and
  mail keep theirs.
  - 1x: 53 s (one embed run of 50.7 s, sync 2.3 s).
  - 10x: 679 s (five embed runs of up to 2,000 messages, 52–212 s each, then a 2.7 s sync). The `--timeout 30m` flag kept
    each run past wcat's 30 s default.
- A store built from scratch on 3.10.11, as a new user would. Steps: import every source; run `tg conversations embed`
  until nothing is left; run `wcat sync` again until it reports nothing left and no failure. The store went to a new
  folder, never the owner's, and was deleted after it was measured. Script: `<tables>/fresh-build.py`.
  These sessions did not use it.

  | Size | Records | Wall time | Embed runs | Sync runs (failed), time | Size on disk | Load average, 1 min (start → end) |
  |---|---|---|---|---|---|---|
  | 1x | 1,500 | 863 s (14.4 min) | 1, 190 s | 10 (4), 572 s | 314 MB | 34.8 → 32.9 |
  | 10x | 15,000 | 3,359 s (56 min) | 5, 1,414 s | 73 (1), 1,774 s | 501 MB | 32.9 → 38.4 |

  - The machine was busy with the Graphiti build and the rival sessions; the 15-minute load average was 48–56, so the
    times are not those of a quiet machine.
  - Every chunk was embedded at the end. 10x: 1,172 documents, 7,059 mail chunks and 8,598 message chunks.
  - Finding: when a sync run fails, `wcat sync` 3.10.11 exits 1. In the one failure examined, the files-cli 0.6.3 step's run
    record says `command.timed-out`, "did not finish within 30000ms", even though `--timeout 30m` was passed. The same
    record gives a 37 ms run time, so the cause is not settled. The reply then says "run wcat sync again" with
    `complete: false`. The first try stopped the build there. With the user's retry, the 1x store needed 4 failed
    runs, and the 10x store 1.
- Sessions: Hermes on gpt-5.6-terra (Codex subscription), prompt r2-1, Europe/Moscow, closed network, stop at 10 memory
  calls, 5 at a time. The new families are `runs/<size>/wcat-3111-<size>`, each with its own canary, HALT.md and reviews.
- Rows: only wcat-a and wcat-b got new sessions (31 × 3 per size, 372 in all). ceiling, gate-key and gate-none reuse
  their Moscow sessions of 2026-12-02, one old run per new run. These are hard links (1x repeat-3/4/5; 10x trials,
  repeat-1, repeat-2), read only and counted again. Every row is judged on one blind sheet per question by Claude
  (opus) and GPT. openviking-b (1x only) and mem0-b are not on these sheets.
- Gates: canary at HEAD, preflight on the k26 record (wcat search 17–29 s), a 2-session pilot per size (k26, read by
  hand, one search each, right with source), then an independent review: first no-go (10x reused run 1 twice), fixed,
  then go (`reviews/stage-1-wcat-3111-<size>.md`).
- Commands: `stage.py reembed`, `stage.py canary … --family wcat-3111-<size>`, and `stage.py stage --stage 2 --rows
  wcat-a,wcat-b,ceiling,gate-key,gate-none --questions k01..k31 --repeat n --family wcat-3111-<size> --report run-n
  --amendment AM-13`. Tables: `<tables>/full31-3111.py <size>`; Mem0 check:
  `<tables>/mem0-vs-wcat-3111.py`.

## Results (Claude judge, out of 31, mean of 3 runs (min–max); GPT within 0.7 everywhere)

### 1x

| Row | Pass@5 src, big-output (headline) | Pass@5 src, plain | Pass@2 src | Acc@10 src | Seconds per question (median) |
|---|---|---|---|---|---|
| **wcat-b 3.10.11** | **24.7 (23–26)** | 24.7 (23–26) | 15.0 (14–16) | 30.0 (29–31) | 39 |
| wcat-b 3.10.8 | 22.7 (21–25) | 22.7 (21–25) | 11.0 (11–11) | 29.0 (27–30) | 35 |
| **wcat-a 3.10.11** | **24.0 (23–25)** | 24.0 (23–25) | 14.7 (14–15) | 30.3 (30–31) | 46 |
| wcat-a 3.10.8 | 18.3 (16–20) | 18.3 (16–20) | 7.7 (6–10) | 29.0 (28–30) | 45 |
| ceiling (never ranked) | 6.7 (6–7) | 14.7 (13–16) | 1.3 (1–2) | 22.7 (22–23) | 37 |
| gate-key | 30.0 (30–30) | 30.0 | 29.0 (28–30) | 30.0 | 20 |
| gate-none | 5.0 | 5.0 | 5.0 | 5.0 | 22 |

### 10x

| Row | Pass@5 src, big-output (headline) | Pass@5 src, plain | Pass@2 src | Acc@10 src | Seconds per question (median) |
|---|---|---|---|---|---|
| **wcat-b 3.10.11** | **23.0 (22–24)** | 23.0 (22–24) | 12.0 (10–14) | 27.0 (26–28) | 60 |
| wcat-b 3.10.8 | 14.0 (13–15) | 14.3 (13–16) | 8.7 (7–10) | 19.0 (19–19) | 40 |
| **wcat-a 3.10.11** | **21.0 (17–23)** | 21.0 (17–23) | 11.7 (11–12) | 25.3 (24–26) | 69 |
| wcat-a 3.10.8 | 13.0 (13–13) | 13.0 (13–13) | 4.7 (3–7) | 19.3 (18–20) | 46 |
| ceiling (never ranked) | 0.7 (0–1) | 11.3 (7–16) | 0.0 | 20.0 (19–21) | 44 |
| gate-key | 29.3 (29–30) | 29.3 | 27.3 (27–28) | 29.7 (29–30) | 20 |
| gate-none | 5.0 | 5.0 | 5.0 | 5.0 | 23 |
| mem0-b (RIVALS-MEM0, other sheets) | 14.3 (14–15) | 17.0 (16–18) | 6.3 (5–7) | 23.7 (23–25) | – |

Seconds per question: the median per run varied a lot at 10x, from 54 to 103 s for wcat-a and from 43 to 84 s for
wcat-b.
Run 3 ran at a load average near 85 on 24 cores, with Graphiti, MemPalace and Hindsight running beside it. Its sessions
took up to 260 s. Interpretation: most of the slowdown from 3.10.8 is the shared machine, not wcat. A clean timing needs
a quiet machine. Per-session medians and means are in the tables output.

Behaviour (medians at 3.10.11): wcat-b used 3 memory calls at 1x and at 10x, and wcat-a used 3 and 4. No wcat output
went over 12,000 characters at 1x, so the two scoring forms are equal for wcat there. Judge agreement on verdicts was
152–155 of 155 per run (κ 0.957–1.0).

## Final table: every finished row on one joint sheet per question

Every finished row of the round was judged by Claude and by GPT on one blind sheet per question, together with the
3.10.11 runs. Run n of each row is judged with run n.
- Folders: 1x `runs/1x/wcat-3111-1x/joint-all2-run-1..3`; 10x `runs/10x/wcat-3111-10x/joint-all-run-1..3`.
- Scripts: joint.py's module through the driver `<tables>/joint-all-3111.py`; tables from
  `<tables>/joint-table-3111.py`.
- Every session is reused; none was run again.
- Counts follow AM-13 on main at 04f59da (rivals PR #43). Every session is counted again from its transcript: 1,116 at
  1x, 558 at 10x.
- Rows at 1x, runs 1–3 each: mem0-b (Moscow, rivals-mem0), memory-bank-b, mempalace-b, basic-memory-b, openviking-b,
  zep-a and supermemory-a. zep-a and supermemory-a are `-a` rows (no skill); the others are `-b` rows.
- Not on the sheets: hindsight-b and graphiti-a, which have not finished. At 10x only mem0-b has rival runs.
- Reused verdicts that changed against the 3.10.11 runs' own sheets: 1x 4, 1 and 2 in runs 1–3; 10x 0, 4 and 7. Each run's
  `tables.json` lists them.

### 1x, Claude judge (out of 31, with source, mean (min–max) over 3 runs)

| Row | Runs | Pass@5 big-output (headline) | Pass@5 plain | Pass@2 plain | Acc@10 |
|---|---|---|---|---|---|
| wcat-b | 3 | 24.7 (23–26) | 24.7 (23–26) | 15.0 (14–16) | 30.0 (29–31) |
| wcat-a | 3 | 24.0 (23–25) | 24.0 (23–25) | 14.7 (14–15) | 30.3 (30–31) |
| mem0-b | 3 | 16.3 (15–17) | 22.0 (21–23) | 11.3 (11–12) | 27.3 (26–29) |
| memory-bank-b | 3 | 1.3 (0–2) | 3.0 (2–4) | 0.3 (0–1) | 4.7 (4–5) |
| mempalace-b | 3 | 12.7 (10–15) | 13.0 (10–15) | 2.0 (1–3) | 26.3 (25–29) |
| basic-memory-b | 3 | 0.0 (0–0) | 2.0 (2–2) | 0.0 (0–0) | 22.0 (20–24) |
| openviking-b | 3 | 4.0 (3–5) | 13.0 (10–15) | 1.7 (0–3) | 28.3 (27–30) |
| zep-a | 3 | 0.0 (0–0) | 0.0 (0–0) | 0.0 (0–0) | 10.0 (7–12) |
| supermemory-a | 3 | 6.7 (6–8) | 21.0 (19–24) | 6.3 (6–7) | 24.7 (23–27) |
| ceiling | 3 | 6.7 (6–7) | 14.7 (13–16) | 3.3 (2–5) | 22.7 (22–23) |
| gate-key | 3 | 30.0 (30–30) | 30.0 (30–30) | 29.0 (28–30) | 30.0 (30–30) |
| gate-none | 3 | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) |

### 10x, Claude judge

| Row | Runs | Pass@5 big-output (headline) | Pass@5 plain | Pass@2 plain | Acc@10 |
|---|---|---|---|---|---|
| wcat-b | 3 | 23.0 (21–24) | 23.0 (21–24) | 12.0 (10–14) | 27.0 (25–28) |
| wcat-a | 3 | 21.0 (17–23) | 21.0 (17–23) | 11.7 (11–12) | 25.3 (24–26) |
| mem0-b | 3 | 14.3 (14–15) | 17.0 (16–18) | 6.3 (5–7) | 23.7 (23–25) |
| ceiling | 3 | 0.7 (0–1) | 11.3 (7–16) | 1.0 (0–2) | 20.0 (19–21) |
| gate-key | 3 | 29.3 (29–30) | 29.3 (29–30) | 27.3 (27–28) | 29.7 (29–30) |
| gate-none | 3 | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) |

GPT ranks the rows in the same order at both sizes. Every cell is within 1.3 of Claude's, most within 0.7. Full output:
`<tables>/joint-table-1x.md` and `<tables>/joint-table-10x.md`.

Seconds per question for the joint rows (median per run, then mean (min–max)). The 3.10.11 rows ran on a busier machine
than the rival rows (see Results).

1x:

| Row | Seconds |
|---|---|
| wcat-b | 40.0 (31–46) |
| wcat-a | 47.3 (38–58) |
| mem0-b | 40.7 (39–42) |
| memory-bank-b | 39.0 (38–41) |
| mempalace-b | 92.3 (66–130) |
| basic-memory-b | 178.0 (156–204) |
| openviking-b | 45.7 (42–49) |
| zep-a | 80.0 (73–84) |
| supermemory-a | 54.3 (52–56) |
| ceiling | 37.7 (35–41) |
| gate-key | 20.3 (19–22) |
| gate-none | 23.0 (21–27) |

10x:

| Row | Seconds |
|---|---|
| wcat-b | 61.0 (43–84) |
| wcat-a | 74.7 (54–103) |
| mem0-b | 38.0 (35–40) |
| ceiling | 44.3 (43–46) |
| gate-key | 20.3 (19–22) |
| gate-none | 24.3 (22–28) |

## Counting rule: old and new side by side (Claude, big-output form, with source)

AM-13: a Hermes skill page adds no output pages; it still counts as orientation. AM-12's rule is applied to every row
(`--version`, `-V` and `instructions` count as orientation). "Old" below is the HEAD rule plus the skill-page pages, so it
is not byte for byte the 3.10.8 rule.

| Size | Row | Version | Pass@5 old | Pass@5 AM-13 | Pass@2 old | Pass@2 AM-13 | Sessions whose count changed |
|---|---|---|---|---|---|---|---:|
| 1x | wcat-a | 3.10.8 | 18.3 | 18.3 | 7.7 | 7.7 | 0 |
| 1x | wcat-a | 3.10.11 | 24.0 | 24.0 | 14.3 | 14.7 | 1 |
| 1x | wcat-b | both | unchanged | | | | 0 |
| 1x | gate-none | reused | 5.0 | 5.0 | 5.0 | 5.0 | 23 |
| 10x | wcat-a | 3.10.8 | 12.7 | 13.0 | 4.3 | 4.7 | 2 |
| 10x | wcat-a | 3.10.11 | 21.0 | 21.0 | 11.7 | 11.7 | 0 |
| 10x | wcat-b | both | unchanged | | | | 0 |
| 10x | gate-none | reused | 5.0 | 5.0 | 4.7 | 5.0 | 30 |

The changed sessions are Hermes' own pages: hermes-agent (18,172 characters) for wcat-a, and google-workspace and xurl for
gate-none. wcat-b's wcat skill (5,082 characters through skill_view) never went over the limit. ceiling and gate-key do
not change.

## What changed per question (Claude, Acc@10 with source, runs right out of 3, 3.10.8 → 3.10.11)

- 1x wcat-b: better k23 1→3, k24 1→3; worse k14 3→2. 1x wcat-a: better k05, k07 (1→3), k13, k28 (2→3); worse k14 3→1.
  The k14 misses give the lookalike (the trap email's designer) instead of the call transcript's.
- 10x wcat-b: better on 12 questions, including k13, k21, k25, k28 and k29 (0→3) and k12 (1→3); worse k01 3→2. 10x wcat-a:
  better on 11 questions, worse on k16 and k17 (3→2).
- Interpretation: k25 is the "compact line hides the passage" finding of 3.10.8. The excerpt now starts at the match,
  and both rows answer it. k13 and k28 were search misses at 3.10.8, and both rows now get them.

## Mem0 red flag: where mem0-b passes and wcat-b fails

Method: per question, compare mem0-b's runs (10x: rivals-mem0 joint runs; 1x: full31-run-1..3, UTC, other sheets)
with wcat-b's. Each failing wcat-b session is classified from its Hermes transcript:
- **search**: the key's evidence record never printed by any wcat call, or the agent stopped at 2 calls or fewer.
- **output**: printed, but the value was not shown with it.
- **agent**: printed and shown, answered wrong.
- **budget**: right, but over the call limit.

No session shows the skill steering the agent wrong. That would need a by-hand read; none was flagged.

**wcat-b 3.10.11 against mem0-b:**
- **Acc@10 with source:** no question at either size where mem0-b is right in at least 2 of 3 runs and wcat-b in at most
  1. Looser rule (mem0-b right in more runs than wcat-b): none at 10x. At 1x there are 2 sessions, one each on k07 and
  k14:
  - k07: agent. The evidence was printed at rank 4, but the agent said nothing was found.
  - k14: search. The lookalike outranked the call transcript.
- **Pass@5 plain, mem0-b's best form at 10x:**
  - 10x: only k15 (3 sessions, budget). wcat-b is right with the right sources, but used 6–8 calls for a two-date span.
  - 1x: k12 and k14 (5 sessions, budget, 7–10 calls), plus the two sessions above.

**wcat-b 3.10.8 against mem0-b at 10x (the runs behind the red flag), Acc@10 with source.** 5 questions, 15 sessions.

| Question (type) | mem0-b | wcat-b 3.10.8 | Evidence printed (best rank) | Value shown | Cause | 3.10.11 |
|---|---|---|---|---|---|---|
| k13 (update) | 2/3 | 0/3 | never | no | search (3) | 3/3 |
| k16 (temporal) | 2/3 | 0/3 | 1 | yes | agent: date arithmetic (3) | 2/3 |
| k21 (unanswerable) | 2/3 | 0/3 | n/a | n/a | search: stopped early (2), never printed (1); answered the lure | 3/3 |
| k25 (single) | 3/3 | 0/3 | 1 | no | output: compact line hid the value (3) | 3/3 |
| k28 (single) | 3/3 | 0/3 | never | no | search (3) | 3/3 |

Top causes at 3.10.8:
1. **Search:** 9 sessions on k13, k28 and k21. Fixed in 3.10.11 for all three.
2. **Output:** 3 sessions on k25. Fixed.
3. **Agent:** 3 sessions, date arithmetic on k16. Still 1 miss in 3 at 3.10.11.

Interpretation: the 10x Mem0 lead came from wcat 3.10.8's search and output, and 3.10.11 removes it. On the headline,
wcat-b is now 23.0 against mem0-b's 14.3. Limits:
- The evidence-rank check misses one 10x k12 evidence record, which has no wcat id in the build map.

**Same check on the joint sheets** (mem0-b 1x Moscow and 10x, wcat-b 3.10.11, same blind sheets and verdicts):
- Acc@10 with source: 10x none; 1x one session (k14 run 2, search: the lookalike outranked the call transcript).
- Pass@5 plain: 10x k15 (3 sessions, budget: right, 6–8 calls). 1x k05 (2 sessions, budget: 6 calls), k14 (2 budget at
  10 calls, 1 search), k18 (3 sessions: unanswerable, wcat-b said so correctly but only after 10 calls; budget, not
  search, though the script labels it search because an unanswerable key has no evidence record).
- Totals over both sizes: budget 9, search 2, output 0, agent 0, skill 0. wcat-b's remaining losses to Mem0 are
  call counts on temporal and multi-source questions, not retrieval.

## Process

- Halts: every run halted on a reused gate-key session (1x: k07, k22, k25; 10x: k29, k01 + k16, k29). Each was read and
  noted in `HALT-run-n.md` in its family folder. All are the same slips the 2026-12-02 runs had; no wcat session was
  involved. Rule since then, GATE-SLIP (AM-13, wcatbench PR #42): a gate row's miss on a session the stage reused is
  reported, not a halt; a gate session the stage ran still halts. Applied: the six runs were rendered again (no new
  sessions, no judge calls) and all pass G10 with no HALT.md.
- 3.4.0 skill check (one look, no rerun): the 3.4.0 stages' wcat-b HOME was written by `wcat skill install`, which reported
  `version: 3.4.0` (`<tables>/moved-from-home/stores-1x/aside-2026-12-02-wcat-3.4.0/homes/wcat-b.skill-install.json`).
  One transcript confirms it: the wcat-b k01 session of 2026-12-01 (`runs/1x/repeat-1/trials/wcat-b/k01/hermes-home-after/state.db`)
  names version 3.4.0 six times and 3.10.8 never. The same check on a 3.10.11 session finds 3.10.11 six times. So the 3.4.0
  runs had the pinned skill; the global-wcat problem did not reach them.
- 10x run 3: G3 failed on k10. Hermes' start-up probe wrote another Python toolchain line into wcat-b's system prompt
  under load. That session was moved aside (`k10.aside-g3-python-probe`) and run again; G3 then passed.
- No Codex limit reply in any session (all 372 completed); no wcat command timed out.
- Harness fixes in this PR:
  - The wcat jails now mount only the node program. Before, `wcat skill install` ran the owner's global wcat 3.10.8,
    which was first on PATH, so wcat-b's skill came from the wrong version. Sessions were not affected: the shim folder
    comes first on their PATH.
  - G3 now allows WCATBENCH_MEMORY_GUIDES to differ between rows.
  - The counting rule (above).
- Disk: my own UTC and 3.4.0 asides moved to `<tables>/moved-from-home` (see `MOVED-ASIDES.md`).

## Not measured

- Timing on a quiet machine.
- hindsight-b and graphiti-a on these sheets (not finished; the driver reruns into a new
  `joint-<tag>` folder when they are, since verdicts are cached per question file).
- wcat-a's and wcat-b's 3.10.11 sessions judged next to their own 3.10.8 answers on one sheet.
