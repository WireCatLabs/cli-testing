# Reranker in `search all`: why it lost answers, and how fast it can be

## Why this was run

Core's `search all` got the mMARCO reranker behind an experiment switch (`WIRECAT_EXPERIMENT_RERANK=1`, local
branch, not released). In a paired agent run on 26 questions it raised "both judges correct" from 19 to 22, but it
also lost two answers: one reply that stood third went off the page, and one first answer became second. It also
added about 2 s to a one-shot call. The owner asked two questions before anything ships: can it be faster, and can
it stop making those errors? The answers decide which variant goes to the next paid agent round.

## Setup

- Machine: 24 threads (AMD Ryzen AI 9 HX 370, AVX-512 VNNI), Linux, Node 24, native ONNX Runtime 1.30.0. Other
  benchmarks ran on the machine at the same time (load average 2–12), so wall times are medians, not lab numbers.
- Data: the owner's real Telegram store, 65 questions with known answer messages. Only totals are published here;
  per-question rows stay private.
- Build: cli-core 3.21.4 plus the experiment and the study's knobs (local commits `1d025fa`, `62c349a` on
  `feat/search-all-rerank`), wirecat 3.13.1 and tg-cli 0.147.2 tarballs. Knobs, read only under the switch:
  `_DEPTH` (hits reranked), `_FUSION` (`mix:<w>` min-max mix, or `rrf:<w>` rank mix), `_PROTECT <top>:<within>`
  (the original first hits end no lower than a place), `_SHORT <beta>:<words>` (bonus for short messages),
  `_STAGE=merged` (rerank after the cross-lane merge), `_DUMP` (write each call's pairs and scores).
- Page check: `wcat search all '<question>' --compact`, the page an agent reads, in a sandbox with no network and a
  throwaway copy of the store ([pages.py](pages.py), [queue.py](queue.py)); scored by the page scorer with the
  one-chat grouped-page fix ([table.py](table.py)). No model calls, no agent.
- Speed: Core's own `openReranker` in the same sandbox, one process, the model loaded once, on the build's own 61×50
  pairs taken from the dumps ([score.mjs](score.mjs), [rr2.py](rr2.py), [speed.py](speed.py)). One-shot timing: 20
  questions per arm, one call at a time.

## Results

### What broke: the reranker's order did not survive the merge

`search all` reranks inside the messages lane, then merges every lane by cosine similarity. A hit found only by
words has no cosine of its own and takes the cosine of the hit above it in its lane. Dumps of the reranker's input
and output ([dumps.py](dumps.py)) on 61 questions:

- Of the reranker's own first 10 messages, on average **5 of 10** were still in the final first 10.
- The lost reply was found by words only. Lane place 9 → reranker place 14 → final place 69: under its new
  neighbours it inherited a low cosine and the merge sank it. Without the reranker the same rule had lifted it to 3.
- With `_STAGE=merged` (rerank after the merge) the reranker's first 10 survive **10 of 10**.

So the "short message" loss was not the model under-scoring a short reply. A length bonus did not help (below).

### Rounds 1–3: page check (65 keyed questions, the agent's page)

Rows are arms; "on page" = a key message is on the 20-hit page as a hit or a later line; "first" = it is the first
hit; "lost" / "gained" count questions on the page in one arm and not the other, against switch off.
Round 2 refined the best of round 1; round 3 tested a fix for the cause found in the dumps.

| Arm | Round | On page | First | In first 10 | Page gained / lost | First gained / lost | One-shot median s (2 at once) |
|---|---|---:|---:|---:|---|---|---:|
| switch off | — | 55 | 21 | 48 | — | — | 5.4 |
| current experiment (top 50, mix 0.7) | — | 55 | 29 | 50 | +1 / −1 | +11 / −3 | 7.6 |
| top 30 | 1 | 55 | 28 | 48 | 0 / 0 | +10 / −3 | 7.2 |
| keep original top 3 within 10 | 1 | **56** | **29** | **51** | +1 / **0** | +11 / −3 | 7.5 |
| rank mix (RRF) 0.5 | 1 | 54 | 28 | 49 | 0 / −1 | +8 / −1 | 7.1 |
| short-message bonus (2 logits under 15 words) | 1 | 54 | 26 | 47 | +1 / −2 | +11 / −6 | 7.0 |
| rerank after the merge | 1 | 55 | 27 | 49 | +2 / −2 | +10 / −4 | 6.9 |
| keep top 3 within 10, top 30 | 2 | 55 | 28 | 48 | 0 / 0 | +10 / −3 | 6.2 |
| keep original top 5 within 10 | 2 | **56** | **29** | **51** | +1 / **0** | +11 / −3 | 6.6 |
| after the merge + keep top 3 | 2 | 55 | 27 | 50 | +2 / −2 | +10 / −4 | 6.4 |
| after the merge + RRF 0.5 | 2 | 55 | 26 | 49 | +2 / −2 | +7 / −2 | 6.4 |
| carry cosines in reranked order | 3 | **56** | **29** | 50 | +2 / −1 | +11 / −3 | 6.4 |
| carry cosines + keep top 3 | 3 | 56 | 29 | 48 | +2 / −1 | +11 / −3 | 6.4 |
| carry cosines + keep top 3, top 30 | 3 | 54 | 28 | 48 | 0 / −1 | +10 / −3 | 6.3 |

- Keeping the original top 3 (or top 5) within the first 10 is the only change with no page loss and the most
  first places. Top 3 and top 5 give the same totals.
- Reranking after the merge keeps the reranker's order, but at depth 50 one answer that the switch-off page shows
  first sits 81st in the merged list, so the reranker never reads it and it falls off. Its gains are real, its losses
  too; it needs a deeper or lane-aware candidate list before it can win.
- Keeping the top 3 fixes the lost reply only by side effect: the protected hits changed which neighbour the reply
  inherits its cosine from (lane 9 → reranker 14 → final 9 instead of 69). Round 3 fixes the cause instead
  (`_STAGE=cosine`, commit `ac1bbba`): after the rerank, the lane's cosines are handed back sorted high to low in the
  reranker's order, so the merge keeps that order (9.9 of the reranker's first 10 survive) while messages keep the
  same set of cosines against other lanes. It shows as many answers (56) and first places (29) as keeping the top 3;
  it trades one answer that was a later line under a hit for another.
- No variant kept the "first place became second" answer first: the reranker puts that message second in every arm.

### Speed (warm, one process, the build's own pairs, 61 questions × 50)

| Model / setting | Load | 50 pairs median / p90 | 30 pairs median / p90 | Agreement with L12 (Spearman / top-10 overlap) | Key first / in first 10 in the reranked list (of 56) |
|---|---:|---:|---:|---:|---:|
| mMARCO L12, AVX2 file, 8 threads (current) | 0.60 s | 0.59 / 0.82 s | 0.36 / 0.50 s | 1.000 / 10.0 | 31 / 49 |
| same, WebAssembly | 0.95 s | 1.46 / 1.92 s | 0.91 / 1.18 s | 0.979 / 9.1 | 28 / 50 |
| same, 4 threads | 0.66 s | 0.76 / 1.19 s | 0.48 / 0.74 s | 1.000 / 10.0 | 31 / 49 |
| same, 12 threads | 0.55 s | 0.57 / 0.75 s | 0.35 / 0.47 s | 1.000 / 10.0 | 31 / 49 |
| L12, VNNI file (`model_qint8_avx512_vnni.onnx`) | 0.56 s | 0.49 / 0.66 s | 0.30 / 0.41 s | 0.972 / 9.0 | 27 / 49 |
| L12, max 256 tokens | 0.58 s | 0.59 / 0.76 s | 0.37 / 0.48 s | 0.965 / 9.4 | 31 / 51 |
| mMARCO L6 (`nreimers/…-L6-H384-v1`, own int8 export) | 0.50 s | 0.33 / 0.47 s | 0.21 / 0.29 s | 0.415 / 4.0 | 8 / 41 |
| L6, VNNI export | 0.51 s | 0.27 / 0.37 s | 0.16 / 0.22 s | 0.429 / 4.0 | 6 / 40 |

One-shot `search all` page, one call at a time, 20 questions per arm: switch off **4.5 s** median, keep-top-3 at
depth 50 **5.9 s** (+1.4 s), keep-top-3 at depth 30 **5.5 s** (+1.0 s).

### Fine-tuning cost on this machine

No usable GPU for training (integrated Radeon only). One training step of the L12 cross-encoder (batch 16, 256
tokens, synthetic Cyrillic text, AdamW) takes **2.7–3.0 s** on 8–12 CPU threads ([ft_speed.py](ft_speed.py)).

### Agent round: the two fixes with an agent (19 questions, 2026-12-13)

Why: the page check cannot tell whether an agent answers better. The owner picked both fixes for one paid round.

- Arms, all on one build: cli-core `feat/search-all-rerank-main` (local, not released) = origin/main at 3.21.7 (warm
  models in the MCP server) plus the experiment and the knobs (commit `ea3342c`), wirecat 3.13.1, tg-cli 0.147.2,
  cli-base 3.7.1 ([build_prefix.py](build_prefix.py)).
  - **switch off**: no reranker. The page is the same as on 3.21.4 for all 65 questions (checked after the rebase),
    so the 17 earlier switch-off sessions (1 per question, same model, same day, cli-core 3.21.4) are the control
    there. For the two new questions, 2 new switch-off sessions each.
  - **keep top 3**: reranker on, the original first 3 hits end in the first 10 (`_PROTECT=3:10`).
  - **carry cosines**: reranker on, the lane's cosines handed back in the reranked order (`_STAGE=cosine`).
- Agent: Hermes with Codex gpt-5.6-terra (subscription), 2 sessions per question per arm, at most 2 at a time,
  in the no-network sandbox, through the shared harness
  ([memory-real-r1](../../agents/memory-real-r1/README.md)). Driver: [rr2_run.py](rr2_run.py), stop at 3.7M input.
- Canary first: one session per arm, then [canary2.py](canary2.py) replays the session's first `search all` with that
  arm's settings and with the switch off. It passed: each session's page equals its own replay and differs from off.
- Questions: the 17 of the 65 where the reranker moved a key message the most on the page check, plus the 2 where
  "carry cosines" lost and gained an answer. They were picked because the arms differ there, not at random.
- Judging: two judges (Claude and GPT) with the frozen judge text and keys; "correct" = both judges say correct.
  Table: [rr2_table.py](rr2_table.py).

Rows are arms; every count is over that arm's sessions on the 19 questions.

| Arm | Sessions | Both judges correct | Either judge correct | Key message on the first `search all` page | Input tokens, mean | Tool calls, mean | Seconds, mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| switch off | 21 | 14 (67%) | 19 | 18 | 44.1k | 4.24 | 45 |
| keep top 3 | 38 | 32 (84%) | 34 | 36 | 35.9k | 3.37 | 41 |
| carry cosines | 38 | **35 (92%)** | 35 | 36 | **35.7k** | **3.32** | **40** |

Per question (share of sessions with both judges correct, arm against switch off): "carry cosines" is better on
7 questions and worse on 1; "keep top 3" better on 6, worse on 1 (sign test, two-sided: p = 0.07 and p = 0.13).
The one loss is the same question in both arms: the reranker puts a newer, longer message on the same topic first
and the true answer second, and the agent quotes the first. That is the reranker's own order, not the merge.
Total input for the round: 2.99M tokens (80 new sessions), under the 3.09M estimate.

### One-shot speed: load and score while the other sources are searched (2026-12-14)

Why: the owner chose to ship "carry cosines" on by default, but only once a one-shot CLI call costs under 0.5 s
more than with `--no-rerank`. The shipped candidate (cli-core PR #3964 as first pushed) cost 2.5 s more in the
65-question page check (7.6 → 10.1 s median, two calls at once). The question: where does the time go, and which
general fix brings it under 0.5 s without changing a single page.

Where the time went (shipped candidate, one call at a time, 12 questions, a local build with timing lines
([trace.py](trace.py)); fresh-process breakdown ([breakdown.mjs](breakdown.mjs) through `rr2.py breakdown`)):

- The model loaded only after the messages lane was done: tokenizer 0.49 s (mMARCO's is a 250k-piece Unigram
  tokenizer that Core's tokenizer cache does not cover; it covers BPE only), ONNX session 0.22 s.
- Scoring 50 pairs took 0.69 s, and mail, notes and events waited for it.
- Process start, the words and meaning lanes and the merge were the same in both arms.

Fixes tried, each measured as on/off pairs per question, arms alternating, one sandbox, a warm-up call first
([paired2.py](paired2.py), [paired_inner.py](paired_inner.py)). Rows are builds (local commits on cli-core
`feat/search-all-rerank-default`); "extra" is the median over questions of (default − `--no-rerank`) wall seconds,
24 pairs per row (12 questions × 2 rounds); "two at once" runs two questions in parallel, as two agents do.

Each cell is one run of 24 pairs; a second number is the second question set (12 other questions). Two-at-once
cells use each call's own time: a first version of the runner waited on the two calls in turn and gave the second
the slower one's time, so its two-at-once numbers were dropped and rerun.

| Build | Extra, one at a time | Extra, two at once |
|---|---:|---:|
| shipped candidate (load and score after the messages lane) | 2.14 s | 1.63 s |
| + model loads when the search starts, scores while the later lanes search, in this process | 1.51 s | not run |
| + the model in its own process | 0.75 s | not run |
| + every chunk sent to that process at once | 0.16 s | 0.45 s |
| same + ONNX threads block instead of spinning when idle (tried, dropped) | 0.16 s | 0.65 s, 0.39 s; 0.44 s |
| final: chunks at once, threads spinning as before, rebased on cli-core 3.22.2 | **0.32 s** | **0.34 s; 0.54 s** |

Across the seven runs of the last three rows: 0.16–0.32 s one at a time, 0.34–0.65 s two at once (median of the
runs 0.45 s), against 2.14 s and 1.63 s. The spread between runs of one build (up to 0.26 s) is larger than the
difference between blocking and spinning threads, so the setting was dropped. A side test had suggested otherwise
(two processes scoring 4 × 50 pairs at once, [breakdown.mjs](breakdown.mjs): 8.9–9.5 s spinning, 4.4 s blocking),
but it ran while two timing runs used the machine, and end to end the difference did not show.

Dropped too: batching pairs (8 per run 1.5×, 50 per run 3–4× slower, from padding); ORT's optimised-model file on
disk (session creation is 0.14–0.22 s, the file saved under 0.05 s, and ORT warns that it holds CPU-specific
layouts); 6 threads instead of 12 in the side test (not faster; the CLI uses 8).

Page check on the rebased build (cli-core `c4564a7` local, wirecat 3.15.0 branch with `--no-rerank`, tg-cli
0.149.0), 65 keyed questions, both arms two at once, no model calls ([pages.py](pages.py), [table.py](table.py)).
Rows are arms; counts are questions out of 65.

| Arm | Key on the page | Key first | Key in first 10 | Median s | p90 s |
|---|---:|---:|---:|---:|---:|
| `--no-rerank` | 55 | 21 | 48 | 5.1 | 7.6 |
| default (reranked) | **56** | **29** | **50** | 5.1 | 8.0 |

Every page of both arms is byte for byte the page the shipped candidate gave (65 of 65 each): the speed work moved
no result. The default still gains the page on two questions and loses it on one, gains first place on 11 and loses
it on 4, as before. The final build (threads spinning again, no change to the scores) gave the same pages in all
144 calls of its timing runs. Across all timing runs of the new builds, one call of about 600 returned a different
page: one question, two at once, under load, 20 hits instead of 22 with no note on stderr; the same question gave
the usual page in the next 36 calls. The cause was not found; a lane cut by its time limit under load is the likely
one.

## What it showed

- **The main error was integration, not the model.** Reranking inside the lane and then merging by inherited cosine
  scrambled half of the reranker's top 10 and sank a words-only answer. Two variants fix it on these 65 questions:
  keeping the original top 3 in the first 10 (56 shown, 29 first, no page lost), and carrying the cosines in the
  reranked order (56 shown, 29 first, one later line lost, one gained), which makes the page follow the reranker.
- **Speed: most of the 2 s is not scoring.** Warm native scoring of 50 pairs is ~0.6 s (0.36 s for 30). The rest is
  loading (0.6–1.0 s, gone in the MCP server that keeps the model warm since Core 3.21.5) and the deeper lane read.
  Threads past 8 do not help; 4 is slower here.
- **Smaller models cost answers.** The only multilingual L6 mMARCO agrees poorly with L12 (Spearman 0.42) and puts
  the answer first in 8 of 56 against 31; [l6_check.py](l6_check.py) shows its fp32 logits already separate weakly
  and int8 hurts it more. The VNNI file is 17% faster but moves first places (27 vs 31). Cutting input to 256 tokens
  (the model was trained at 250) kept first places at 31 and moved answers in the first 10 from 49 to 51, but saved
  no time (0.59 s median for 50 pairs, as now), because the median pair is short.
- **A one-shot call now pays 0.16–0.32 s for the reranker (0.34–0.65 s two at once, median 0.45 s), down from
  2.1 s (1.6 s).** Loading the model in its own process when the search starts, and scoring while mail, notes and
  events are searched, hid most of it, with every page unchanged.
- **Length bias was not the cause here.** A bonus for short messages lost two answers and three first places.
- **With an agent, "carry cosines" answers best.** On the 19 questions where the arms differ, both judges call its
  answer correct in 35 of 38 sessions, against 14 of 21 with the switch off, with a fifth less input and one call
  fewer. "Keep top 3" is close (32 of 38). Both lose the same one question, where the reranker's first message is a
  plausible but wrong answer.

## Not measured

- An agent on the other 46 of the 65 questions, where the page barely changed: the agent round ran only on the 19
  where the arms differ.
- The MCP server's warm path end to end; warm numbers here are one process scoring in a loop.
- Other rerankers the research found (Horizon-Labs multilingual-reranker-small, ru-reranker-edge-150m): larger
  than L12 per token, so not faster.
- Fine-tuning quality: no training data was built. The 65 questions are the test set and must stay out of training.
- Tuning was done on the same 65 questions it is reported on; the grid was kept coarse (three rounds, thirteen arms).
- One-shot speed: Linux only, this 24-thread machine, under other benchmarks' load. Not tried: a tokenizer cache for
  mMARCO's Unigram tokenizer (0.5 s of one core in the reranker's process, now spent while the other lanes search),
  and keeping the reranker in the warm embedding worker across CLI calls. The MCP server's warm reranker was not
  timed again: it already kept the model loaded, and now scores the same way.

## Known issue: a rare shorter page under load

Once in about 600 timed calls of the new builds (cli-core with the reranker in its own process, before the 3.22.4
release), `search all` returned a different page than every other call of the same question: 20 hits instead of 22,
a different set from the first line, and no note on stderr. It came with the reranker on, two searches at once, on a
busy machine (13.4 s against the usual 8-12 s for that question). The same question gave the usual page in the next
36 calls, alone and two at once, and the shipped build without the speed work never showed it in about 300 calls.

The cause is not known. The likely one is a source lane cut by its share of the search's time limit while the
reranker's process loads beside it, which would drop hits without a note; not checked. It does not change the
totals above, and release was not held for it.

To reproduce: build wcat on cli-core 3.22.4 or later, then run one question many times two at once with other load
on the machine, and compare the pages byte for byte:
`RR_PREFIX=<build> python3 -I paired2.py run <label> 2 20 <question>,<another question>`, then compare each row's
`stdout` with the page of the first call. A call whose page differs and whose time is well above the others is the
case. Next step when it is seen again: run with the lane timing lines of a trace build (`WIRECAT_RR_TRACE=1`, see
[trace.py](trace.py)) and look for a lane that stopped at its deadline.

## Reproduce

`python3 -I pages.py <label> page '<env json>'`, or `python3 -I queue.py plan1.json`, then
`python3 -I table.py off-page <labels…>`; speed: `python3 -I rr2.py score <label> pairs-cur <model> [threads]` and
`python3 -I speed.py s-l12-t8 <labels…>`; agent round: `python3 -I rr2_run.py H10 keep3-1,carry-1` (canary),
`python3 -I canary2.py H10 keep3-1,carry-1`, `python3 -I rr2_run.py`, the harness's `judge.py full rr2-<arm>-<n>`,
then `python3 -I rr2_table.py`; one-shot speed: `RR_PREFIX=<build> python3 -I paired2.py run <label> <1|2> 2
<questions>`, then `python3 -I paired2.py sum <label>`, and
`python3 -I rr2.py breakdown <build> 12 <none|nospin> seq <pair files>`. [trace.py](trace.py) reads timing lines
that only a local trace build writes (`WIRECAT_RR_TRACE=1`). The scripts expect the private store copy and paths of
the owner's machine.
