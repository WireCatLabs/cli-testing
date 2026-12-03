# Memory round 2 at 1x: more rivals (2026-12-02)

> **wcat rows here are wcat 3.10.8, superseded.** The current numbers for every row are the joint sheets with wcat
> 3.10.11: see wcat-3111-report.md (FULL-31-wcat-3.10.11.md in the round folder), which replace this file's tables.

Status (2026-12-03): **done for memory-bank-b, mem0-b, mempalace-b, basic-memory-b, zep-a and supermemory-a**, each
31 questions × 3 runs in Europe/Moscow (AM-9), judged on shared sheets. **Not finished: hindsight-b** (its store is
still consolidating) **and graphiti-a** (its build is at 80 of 773 units). Cognee has not started. Every rival row is an
**unranked pilot**.

## Why

The owner asked why Hindsight and other local memory tools were not compared, and why Memory Bank was missing
("почему мы не сравнивали hindsight и др?", "почему-то вообще нет memory bank"). The question: how do more memory
tools, each set up the way its own docs say, do on the same 1x archive and 31 questions as wcat and the earlier
rivals? Candidates in or out, with reasons: `rivals/PLAN.md` in the round folder.

## Setup (once per store; not part of any test number)

| Store | Row | Build wall time | Model use | Disk | Result of the build |
|---|---|---:|---|---:|---|
| Memory Bank, dapi/memory-bank e1b428d | memory-bank-b | 609 s, one Codex CLI 0.172.0 session (gpt-5.6-terra) | 1.99M input tokens (1.89M cache reads), 23.7K output; Codex subscription, $0 | 581 KB, 101 files | **0 of 31 answer values in the bank** |
| Hindsight 1.3.0 (own server, embedded Postgres) | hindsight-b | **not finished**: retain 5,137 s for 773 units (all in, 0 failed); consolidation still running (2,979 facts pending at 14:13) | so far 2,160 LLM requests, 5.13M input / 0.92M output tokens on gpt-5.6-luna (Codex subscription, $0); embeddings and reranker local (bge-m3, bge-reranker-v2-m3) | 342 MB store; 6.8 GB install incl. 4.4 GB models | 3,051 facts and 1,031 observations so far, 0 failed operations |

- **Memory Bank** was installed and filled the way its README installs it in an existing project: the README's
  command ("This is an existing project. Follow brownfield-adaptation-protocol.md") with the protocol read from a
  local copy of the repository (no network, so no `--search`), plus one paragraph saying the project is the owner's
  archive in `raw/` and the bank will be the memory of an agent answering his questions. The protocol forbids copying
  personal data and asks for references to sources, so the bank describes the archive (portfolio, glossary, source
  map) instead of holding its facts. A first build with an ADR-focused prompt over a pre-installed template (3 of 31
  values) was rejected by the review as not the README's way and set aside.
- Sessions: Hermes on gpt-5.6-terra, prompt r2-1 plus the row's tool sentence, Europe/Moscow, closed network, 5 at a
  time, stop at 10 memory calls. memory-bank-b reads `memory-bank/` (read-only) and `AGENTS.md` with the bank's managed block,
  which Hermes loads as project context. Reading the four files that block names counts as orientation, as a skill
  read does for other rows (AM-9).
- Judging: each run on its own sheets, then run n on shared blind sheets with run n of the other rows' Moscow
  re-measure (`full31-new-wcat-run-n`, reused, not rerun), Claude and GPT judges; every reused verdict that changes
  is listed. Script `scripts/memory-r2/joint.py`.

## Results: 31 questions × 3 runs

Questions out of 31 per run, right **and** citing the right record. Each run judged on its own blind sheets by both
judges; Claude and GPT gave identical numbers for memory-bank-b.

| memory-bank-b, Europe/Moscow | Run 1 | Run 2 | Run 3 | Mean (min–max) |
|---|---:|---:|---:|---|
| Pass@5 src, big-output form (headline) | 2 | 0 | 2 | 1.3 (0–2) |
| Pass@5 src, plain form | 3 | 4 | 2 | 3.0 (2–4) |
| Pass@2 src, plain form | 1 | 0 | 0 | 0.3 (0–1) |
| Acc@10 src | 4 | 5 | 5 | 4.7 (4–5) |

**On the same sheets as the other rows** (`runs/1x/rivals-2/joint-msk-run-1..3`, each with base
`full31-new-wcat-run-1..3`, Claude). The cells are Pass@5 src in the big-output form, Pass@5 src in the plain form and
Acc@10 src, each as the mean of 3 runs (min–max):

| Row | Pass@5 src, big-output | Pass@5 src, plain | Acc@10 src |
|---|---|---|---|
| wcat-b | 22.7 (21–25) | 22.7 (21–25) | 29.3 (28–30) |
| wcat-a | 18.3 (16–20) | 18.3 (16–20) | 29.0 (27–30) |
| ceiling (raw export + grep, never ranked) | 6.7 (6–7) | 14.7 (13–16) | 22.0 (21–23) |
| openviking-b | 4.0 (3–5) | 13.0 (10–15) | 28.3 (27–30) |
| mem0-b (raw adds, `infer=False`; AM-14) | 16.3 (15–17) | 22.0 (21–23) | 27.7 (26–29) |
| **memory-bank-b** | **1.3 (0–2)** | **3.0 (2–4)** | **4.7 (4–5)** |
| mempalace-b (AM-12; joint `rivals-3/joint-msk-mempalace-b-run-1..3`) | 12.7 (10–15) | 13.0 (10–15) | 26.0 (25–28) |
| supermemory-a (hosted; AM-15; `rivals-hosted/joint-msk-supermemory-a-run-1..3`) | 6.7 (6–8) | 21.0 (19–24) | 24.7 (23–27) |
| basic-memory-b (AM-12; `rivals-3/joint-msk-basic-memory-b-run-1..3`) | 0.0 (0–0) | 2.0 (2–2) | 22.0 (20–24) |
| zep-a (hosted; AM-16; `rivals-hosted/joint-msk-zep-a-run-1..3`) | 0.0 (0–0) | 0.0 (0–0) | 10.0 (7–12) |
| gate-key | 30.0 | 30.0 | 30.0 |
| gate-none | 5.0 | 5.0 | 5.0 |

mem0-b came back under AM-14 (2026-12-03): hosted Mem0, raw adds (`infer=False`, not its best: extraction needs the
owner's paid LLM key), the 1x store of AM-4, Europe/Moscow, 31 × 3 in `runs/1x/rivals-mem0/stage-2-*`, judged on
shared sheets as `runs/1x/rivals-mem0/joint-msk-run-1..3` (Claude; GPT gives 14, 17, 17 big-output). Per run:

| mem0-b, Europe/Moscow | Run 1 | Run 2 | Run 3 | Mean (min–max) |
|---|---:|---:|---:|---|
| Pass@5 src, big-output form (headline) | 15 | 17 | 17 | 16.3 (15–17) |
| Pass@5 src, plain form | 23 | 22 | 21 | 22.0 (21–23) |
| Pass@2 src, plain form | 11 | 12 | 11 | 11.3 (11–12) |
| Acc@10 src | 29 | 28 | 26 | 27.7 (26–29) |

Reused verdicts that changed on mem0-b's shared sheets: 10, 7 and 7 (`changed` in each tables.json). In the plain form
mem0-b is level with wcat-b; the big-output form charges its long outputs (whole documents are single memories, top-k
10), which puts it below wcat-a. Mem0 at its best (`infer=True`, AM-19) was priced by a 20-unit pilot at $0.0109 a unit
on the owner's OpenRouter key (model deepseek/deepseek-v4.1-flash, synthetic data only). It is not built because
extraction kept almost nothing: 1 memory from 20 units in the first pilot, and 4 memories in 2 units in a second pilot
with Mem0's `custom_instructions`, against a bar of 15 of 20 units set before the pilot (AM-19).

**By question type:** every memory-bank-b point is an unanswerable question (15 right-with-source verdicts over the
3 runs, Claude, all on k17–k21); single 0/7, lookalike 0/4, update 0/3, cancel 0/3, nearname 0/3, temporal 0/3,
multisource 0/2, aggregation 0/1 in every run. Its "не нашёл" scores there only because the bank is empty (review
RISK-1); gate-none, with no memory at all, gets 5 of 5.

**Behaviour** (93 sessions): median 5 memory calls (7 in the big-output form), P90 8–11, 3 orientation calls (the
managed block's reads), median 34.2K input and 0.8K output tokens, median 38 s per session; 2 sessions hit the stop;
22–28% of calls printed over 12,000 characters (G4 fails on that). Agent total 3.31M input and 72K output tokens on
the Codex subscription.

**Reused verdicts that changed on the shared sheets:** 11 in run 1, 6 in run 2 and 1 in run 3, out of 2 judges × 186 each. Run 1 in detail: Claude: ceiling k18 correct→partial,
wcat-a k07 and wcat-b k07 partial→correct. GPT: wcat-a k07 and wcat-b k07 no_data→correct, ceiling k15
no_data→correct, openviking-b k18 wrong→correct, and source flags on ceiling k06, ceiling k18, gate-key k01, wcat-b
k08. Full list: `joint-msk-run-1/tables.json`, key `changed`.

**UTC sessions, set aside.** The first 93 memory-bank-b sessions ran in UTC before AM-9 reached this branch; judged
with `full31-run-1..3` they gave the same picture (Pass@5 src 1.3 big-output, 3.0 plain, Acc@10 src 4.7). They are in
`runs/1x/rivals-2/aside-2026-12-02-utc-sessions`.

## Rivals 3 and hosted (2026-12-03)

Same harness, prompt, judges and shared sheets as above; each row judged on its own joint sheets
(`joint-msk-<row>-run-n`, base `full31-new-wcat-run-n`), one row per invocation. Claude numbers; GPT gives the same
big-output scores for basic-memory-b (0, 0, 0) and supermemory-a (8, 6, 6) and 15, 13, 10 for mempalace-b.

| Row | Pass@2 src, plain | Median memory calls (P90) | Median orientation calls | Median input / output tokens | Median s per session | Calls over 12K chars |
|---|---|---|---:|---|---:|---:|
| mempalace-b | 2.0 (1–3) | 6–7 (10) | 3 | 49K–54K / 0.55K | 66–130 | 5–9% |
| supermemory-a | 6.3 (6–7) | 3 (6–8) | 2 | 54K–63K / 0.42K | 52–56 | 52–57% |
| basic-memory-b | 0.0 (0–0) | 10 (11–13) | 5 | 244K–263K / 0.87K | 156–204 | 32–35% |
| zep-a | 0.0 (0–0) | 10 (11–12) | 9–10 | 77K–88K / 1.1K | 73–84 | 10–13% |

Ranges are over the 3 runs. Reused verdicts that changed on the shared sheets: mempalace-b 10, 2, 3;
supermemory-a 6, 1, 4; basic-memory-b 9, 3, 6; zep-a 6, 3, 2 (`changed` in each tables.json).

- **supermemory-a** (interpretation): few calls and good plain-form answers (21.0, level with mem0-b), but more than
  half its calls print over 12,000 characters, so the big-output form charges it down to 6.7.
- **basic-memory-b** (interpretation): it finds answers (Acc@10 22.0) but only late: its median session uses all 10
  memory calls, so almost nothing is right within 5. Its `--json` escapes Cyrillic, which inflates its output
  (review MIN-3), and the top-level `bm project list` is refused and charged (MIN-1). It also uses about 250K input
  tokens per session, 5 times mempalace-b.
- **zep-a** (observed): 0 within 5 calls in every run. Most sessions spend 9–10 calls on orientation and help, and
  zepctl's own default search fails with "--limit is not supported with scope auto"; the prompt was not tuned
  beyond what Zep ships (AM-16).
- **G4** (over 12,000 characters per call) fails for supermemory-a and basic-memory-b; reported, not a stop.

## What it showed

- Memory Bank, installed as its README says, is a project-documentation system: on a personal archive it keeps a
  description of the archive and none of its facts, so an agent with only the bank answers nothing but "no data".
  Interpretation: it is not a rival for this job; with the archive mounted beside it, it would be the ceiling row
  plus documents (review NEED-1, not run).
- Hindsight: no result yet. Its consolidation of ~3,500 facts into observations runs about 4–8 facts a minute on
  one bank (batches of 1–13 facts, 20–80 s per LLM call), so the store needs many more hours.

## Not measured

- hindsight-b and graphiti-a sessions (stores not finished); Cognee (not started).
- Mem0 at its best (`infer=True`): two pilots, not built (AM-19).
- Memory Bank with `raw/` kept beside the bank; Memory Bank with another curating agent.
- Rivals other than mem0-b at 10x.
- Cost in money: the agent and judge calls ran on the Claude and Codex subscriptions, $0. The two Mem0-best pilots
  cost about $0.27 on OpenRouter; the hosted rivals stayed on their free plans.
