# LifeBench: does memo find the right phone records?

## Summary

**Why it was run.** The owner wants a public benchmark close to how WireCat is used (one person's messages, notes,
calendar and chats over a year) before choosing memo's search model and before quoting a score. [LifeBench
2.0](https://github.com/1754955896/LifeBench) is such a set: 10 synthetic people, a year of phone data, 3,380
questions, and for each question the records that answer it. The questions: scored the way LifeBench's leaderboard
scores a memory system, where does memo land, and is EmbeddingGemma better than e5-small?

**Setup.** memo 0.131.57 (cli-core 0.609.0). Two people, every question: fenghaoran (348) and maxiulan (352), 700 in
all. memo's hybrid search gets the question as typed, limited to records dated before the question; the first 20
distinct records go once to one model call. `deepseek/deepseek-v4-flash` answers with LifeBench_eval's gold-evidence
prompt word for word; `deepseek/deepseek-chat` judges, three votes, with LifeBench's judge prompt and its language line
set to English. Both run on OpenRouter at temperature 0. "Gold" gives the model LifeBench's own evidence records: the
ceiling of this flow.

**Headline results**, 700 questions, accuracy in percent (micro over all questions, macro the mean of the nine
categories):

| Setup | Micro | Macro |
| --- | ---: | ---: |
| Gold evidence | 97.6 | 96.5 |
| memo, EmbeddingGemma | 77.7 | 74.5 |
| memo, e5-small | 75.3 | 72.0 |
| *Published, all ten people, same answer model:* Hindsight | 72.0 | 66.6 |
| *Published:* Mem0 | 61.5 | 55.0 |
| *Published:* gold evidence | 97.3 | 95.9 |

**Measured noise.** The same question, with the same 20 records in the same order, answered and judged again: 49 of
280 verdicts changed (17.5%, 95% range 13.5–22.4), about 1 in 6. Per person: fenghaoran 30 of 140 (21.4%,
15.4–28.9), maxiulan 19 of 140 (13.6%, 8.9–20.2). The changes go both ways and cancel (213 right before, 210 after),
so a score over hundreds of questions holds to about a point, but a single verdict does not. The per-person swings of
up to 8 verdicts in the date-bounded run are within what a plain rerun gives (fenghaoran with e5-small lost 6 net on
70 questions by rerunning alone). Gemma's 4-point lead over e5-small is probably real but small: the paired test
behind its p = 0.045 counts every verdict as fixed.

**Not measured.**

- **8 of the 10 people.** Only fenghaoran and maxiulan ran; the published numbers cover all ten.
- **The newer memo release** (0.131.60 and later, on cli-core 0.611 and later). Every number here is memo 0.131.57.
- **Noise beyond a sample:** 70 seeded questions per person and model (280 in all), not every question and not per
  category.
- **Day-by-day loading.** Every record is in the store from the start; only the search is limited by date. memo does
  no processing at load time here, so this should not matter much, but it is not the leaderboard's flow.
- English data, 20 whole records as context, this fixture's record text, and the ask time added to the question.

**Claude Code, six setups, all 348 of fenghaoran's questions** (2026-11-27, [section](#claude-code-with-six-memory-setups-all-348-questions)):
files 88.8, WireCat 85.3 (−3.4 against files, interval −6.3…−0.6), Hindsight 88.5 (−0.3), Honcho 91.4 (+2.6, 0.0…+5.2).
Mem0 stalled while it extracted and Supermemory was out of credits, so neither ran. At this level the setups are within
about 6 points, and WireCat is the one below files.

Spent on the whole page: about $17.8 before the Claude Code section (the agent pilot $9.54 at list price, the rest billed
by OpenRouter), and for that section about $1 of judge on DeepSeek's API and $4.44 of gpt-4o-mini for Hindsight (Honcho's
spend not measured). The sections below are the full record, in the order they were run.

The first part, search recall alone, was measured 2026-11-08 on one LifeBench persona. No answer model, no paid API call: only search, and how many of the
records LifeBench marks as the evidence for a question come back in the first 1, 5 and 10 hits.

## Why this was run

The owner wants a public benchmark that is close to how WireCat is used (one person's messages, notes, calendar and
chats over a year) before paying for agent runs on it. [LifeBench 2.0](https://github.com/1754955896/LifeBench)
([paper](https://arxiv.org/abs/2603.03781), Apache-2.0) is such a set: 10 synthetic people, all of 2025, nine phone
sources, 3,380 questions in nine categories, and for each question the exact phone records that answer it.

The question here: if an agent asks memo the LifeBench question as written, does memo return those records? An answer
model cannot answer from records it never sees, so this sets the ceiling for the paid run, and it costs nothing.

## Setup

- Data: `life_bench_data/version2/data_en/<persona>/phone_data/*.json` and `QA_all/QA.json` from LifeBench branch
  `lifebench2.0` at `b4adbe3`. Only the English text files were downloaded (69 MB for all 10 people, no images
  exist in the set: photos are text metadata). The generator's own files (`daily_event`, `event_tree`,
  `daily_draft`) are not read: they are not something a phone holds.
- Persona: `fenghaoran` (Feng Haoran), 4,986 records, 348 questions. All 10 were converted; only this one was run
  (see "What was not measured").
- memo 0.131.50, mail CLI 0.18.0, e5-small in memo; fastembed 0.9.1, onnxruntime 1.31.1 for vectors alone.
  memo ships e5-small in 8 bits; the vectors-alone run loads the full-precision ONNX, so the two e5-small columns
  do not use the same weights.
  Python 3.14.4, AMD Ryzen AI 9 HX 470 (24 threads), 30 GB, Linux 7.0. One worker.
- Store runs use moved folders and `DBUS_SESSION_BUS_ADDRESS=disabled:`, so nothing reaches the owner's store or
  keyring.

Commands (`MEMO_BASELINE` is `performance/agents/knowledge-graph-memory/memo_baseline.py` from branch
`perf/kg-memory-10k-prep` at `c5eac56`; the copy on main cannot load mail on memo 0.131.50):

```sh
python3 -I adapter.py --data ~/.cache/wirecat-bench/lifebench/src/life_bench_data/version2/data_en \
  --persona fenghaoran --output ~/.cache/wirecat-bench/lifebench/fixtures/fenghaoran
NOISY=1 MEMO_BASELINE=… ./run-persona.sh fenghaoran
python3 -I score.py --fixtures ~/.cache/wirecat-bench/lifebench/fixtures \
  --run memo=~/.cache/wirecat-bench/lifebench-memo-fenghaoran/per-query.json \
  --run memo-rnnnn=~/.cache/wirecat-bench/lifebench-memo-fenghaoran-rnnnn/per-query.json \
  --run vectors=~/.cache/wirecat-bench/lifebench/vectors/fenghaoran-multilingual-e5-small.json \
  --run vectors=~/.cache/wirecat-bench/lifebench/vectors/fenghaoran-embeddinggemma-300m.json \
  --output results-fenghaoran.json
```

| File | What it does |
| --- | --- |
| [adapter.py](adapter.py) | one persona into `corpus.jsonl`, `queries.json`, `oracle.json` (gold evidence as corpus ids) |
| [memo_clean.py](memo_clean.py) | `memo_baseline.py` with each record's own sender, subject and note title |
| [eval_embeddings.py](eval_embeddings.py) | one vector per record, no store; a copy of the knowledge-graph one with @1 and saved rankings |
| [score.py](score.py) | recall, hit rate and ceiling per LifeBench category |
| [run-persona.sh](run-persona.sh) | the store runs and both vector runs for one persona (its steps were run one by one, not the script as a whole) |
| [results-fenghaoran.json](results-fenghaoran.json) | every number below |

### How LifeBench records became memo sources

memo has no SMS, call, contact or health importer, and its calendar search reads only what `gcal` stored. So:

| LifeBench source | Records (all 10) | Into memo as | What is lost |
| --- | ---: | --- | --- |
| `sms` | 5,923 | mail (mbox), one thread per contact; sender and recipient are the person and the contact | it is mail, not a messenger chat; the phone number is only in the text |
| `agent_chat` | 8,177 | a note per conversation, turns as `Name:` / `Assistant:` lines | the turn's `action` labels; a vector model reads only its first 512 (e5) or 2,048 (Gemma) tokens |
| `calendar` | 6,011 | a note: title, start, end, created, description | it is not an event: no date filter on start time |
| `note` | 7,836 | a note: title, time, content | nothing |
| `push` | 6,026 | a note: app, title, time, read state, target, content | nothing |
| `photo` | 5,604 | a note: file name, time, place, caption, faces, tags, text in the photo | shoot mode and image size |
| `call` | 3,947 | a note: contact, number, start, end, result, direction code | LifeBench does not say what direction 0/1/2 means |
| `fitness_health` | 3,641 | a note: every non-zero value of the day, as `key: value` lines | zero values |
| `contact` | 244 | a note: every field | no person record in memo; never cited as evidence |

Each record keeps its time: the note file's modification time and the mail `Date`. LifeBench times have no zone and
are read as UTC so a date never moves. Chats and health days have only a date and sit at 12:00. Contacts have no date
and sit at 2025-01-01. The generator's own links (`daily_event_id`, `event_id`, `phone_id`) are dropped from the text:
they would hand the search the answer key.

### The gold evidence

Each question's `evidence` is a list of full copies of phone records. Every copy matches exactly one record by
source and `phone_id` (30,075 of 30,075 items across the 10 people; nine of them drop an empty `summarized_info`
field). LifeBench_eval's own recall scripts also compare evidence by content: `recall_text_match.py` looks for the
evidence text in the top K, `recall_evaluator.py` asks an LLM.

- 585 of 3,380 questions (17%) have no evidence. All 585 are Unanswerable, and every Unanswerable question has none.
  They are left out of recall. For fenghaoran: 60 of 348, so 288 are scored.
- A question cites 1 to 232 records, median 5, mean 10.8. 692 of the 2,795 answerable questions cite more than 10,
  so no search can reach recall@10 = 1 on them. The tables show that ceiling.
- No cited record is dated after the question's `ask_time`.
- A question has one to four categories (1,539 one, 1,366 two, 475 three or four) and counts in each, so category
  rows add up to more than the total.

## Results (fenghaoran, 288 answerable questions)

recall@k: the share of a question's evidence records in the first k hits, averaged over questions (as
`memo_baseline.py` scores it). hit@k: the share of questions with at least one evidence record in the first k.
Ceiling: the best recall@10 any search could reach.

| Search | R@1 | R@5 | R@10 | Hit@1 | Hit@5 | Hit@10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| memo words only, question as typed (no model) | 0.03 | 0.19 | 0.26 | 0.13 | 0.50 | 0.56 |
| memo words only, content words joined by OR (`--exact`) | 0.04 | 0.23 | 0.32 | 0.16 | 0.59 | 0.69 |
| memo hybrid e5-small, question as typed | 0.10 | 0.23 | 0.32 | 0.35 | 0.60 | 0.70 |
| memo hybrid e5-small, content words joined by OR | 0.11 | 0.24 | 0.31 | 0.38 | 0.58 | 0.68 |
| vectors only, e5-small | 0.10 | 0.22 | 0.26 | 0.31 | 0.51 | 0.59 |
| vectors only, EmbeddingGemma 300m | 0.14 | 0.32 | 0.38 | 0.47 | 0.70 | 0.76 |
| ceiling | 0.30 | 0.77 | 0.87 | 1.00 | 1.00 | 1.00 |

The question as typed with `--exact` (every word must match) returns nothing for 345 of 348 questions; it is in
the JSON and left out here.

### By category, recall@10 (hit@10 in brackets)

| Category | Questions | memo words | memo hybrid | e5-small alone | Gemma alone | Ceiling |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Single-hop | 175 | 0.34 (0.55) | 0.43 (0.71) | 0.35 (0.63) | 0.51 (0.81) | 0.98 |
| Multi-hop | 104 | 0.16 (0.59) | 0.17 (0.68) | 0.13 (0.51) | 0.18 (0.69) | 0.73 |
| Temporal | 46 | 0.18 (0.70) | 0.15 (0.76) | 0.09 (0.37) | 0.16 (0.80) | 0.72 |
| Pattern recognition | 49 | 0.08 (0.35) | 0.14 (0.59) | 0.14 (0.45) | 0.18 (0.61) | 0.58 |
| Knowledge update | 48 | 0.06 (0.21) | 0.23 (0.44) | 0.23 (0.48) | 0.33 (0.54) | 0.99 |
| Causal | 39 | 0.05 (0.38) | 0.11 (0.59) | 0.12 (0.49) | 0.18 (0.64) | 0.67 |
| Conflict | 49 | 0.55 (0.90) | 0.58 (0.94) | 0.49 (0.94) | 0.55 (0.96) | 0.99 |
| Hidden information | 12 | 0.03 (0.25) | 0.03 (0.25) | 0.03 (0.25) | 0.02 (0.17) | 0.60 |
| All answerable | 288 | 0.26 (0.56) | 0.32 (0.70) | 0.26 (0.59) | 0.38 (0.76) | 0.87 |

"memo words" and "memo hybrid" are the question as typed. Recall@1 and @5 per category are in
[results-fenghaoran.json](results-fenghaoran.json).

### Titles "rNNNN" and "Synthetic Sender"

`memo_baseline.py` names every note and mail `rNNNN` and signs every mail "Synthetic Sender", so it can map a hit
back by its title. memo embeds the title and sender with the text, so every chunk carries the same noise; on the
knowledge-graph v3 reworded set that alone took vector recall from 0.765 to 0.559. The main rows above use
[memo_clean.py](memo_clean.py): each SMS is signed by its real sender, its subject is its first eight words, and a
note's file name is its source, date and title. The unchanged baseline on the same persona:

| Search | Titles | R@1 | R@5 | R@10 | Hit@1 | Hit@5 | Hit@10 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| memo words, question as typed | real | 0.03 | 0.19 | 0.26 | 0.13 | 0.50 | 0.56 |
| memo words, question as typed | rNNNN | 0.03 | 0.18 | 0.26 | 0.13 | 0.48 | 0.56 |
| memo hybrid e5-small, question as typed | real | 0.10 | 0.23 | 0.32 | 0.35 | 0.60 | 0.70 |
| memo hybrid e5-small, question as typed | rNNNN | 0.11 | 0.23 | 0.30 | 0.35 | 0.56 | 0.68 |

Here the difference is small: 0.02 recall@10 and 0.02 to 0.04 hit rate for hybrid, nothing for words. It is not a
pure noise test: the real titles also add words (source, date, title) that the rNNNN run does not have. Probably
because each LifeBench record is long and starts with its own source, people and time, so the shared title is a
small part of each chunk; the v3 records are one sentence. Not tested further.

## What it showed

1. **Most questions get at least one right record; few get all of them.** memo hybrid puts an evidence record in the
   first 10 for 70% of questions, but on average a question gets only 32% of its evidence records (ceiling 0.87).
   The answer model will usually see part of what it needs. Multi-hop, temporal, causal and pattern questions cite
   many records (the ceiling there is 0.58 to 0.73), and memo hybrid reaches recall@10 0.11 to 0.17 on them.
2. **EmbeddingGemma alone beats memo's hybrid search with e5-small** on every category except Conflict and Hidden
   information: 0.38 against 0.32 recall@10, 0.76 against 0.70 hit@10. It took 51 minutes to embed 4,986
   records on this machine, against 8 minutes for e5-small.
3. **Hybrid helps most where words fail.** Knowledge update goes from 0.06 (words) to 0.23 (hybrid). Probably
   because the question names the topic, not the words of the latest record.
4. **Conflict questions are the easy ones** (hit@10 0.90 to 0.96). Probably because the conflicting records share
   the question's words.
5. **Hidden information is nearly unreachable** (hit@10 0.17 to 0.25, 12 questions). Probably because the evidence does
   not use the question's words or meaning; 12 questions are too few to say more.
6. **The question as typed works without `--exact`.** With `--exact` every word must match and 345 of 348 searches
   come back empty; the default words search returns hits for 299.
7. **Real titles and senders help a little here.** Hybrid recall@10 0.32 with them, 0.30 with `rNNNN` and
   "Synthetic Sender"; much less than the 0.21 drop on the knowledge-graph set
   (and not a pure noise test, see above).

## What was not measured

- **Nine of the ten people.** They are converted and checked (every evidence item resolves, every question without
  evidence is Unanswerable) but not searched. One memo run takes 32 minutes and one Gemma run 51; all ten is about
  14 hours on this machine. One person's 348 questions give the shape, not a tight number per category: Hidden
  information has 12 questions.
- **Search as of the question's date.** LifeBench_eval adds records and asks questions day by day, so a system never
  holds a record dated after the question. Here the store holds the whole year, so later records compete with the
  evidence. That probably makes this harder than the official setup, most of all for Knowledge update (not
  measured).
- **The question's date.** Questions say "last week" or "today" relative to `ask_time`; nothing here tells memo
  that date.
- **LifeBench_eval's own recall.** Its `recall_evaluator.py` asks an LLM which hits cover which evidence (union over
  all hits, no ranking). Its zero-model `recall_text_match.py` matches evidence text in the top K. This page counts
  exact records instead; a chunk of the right record counts, a different record with the same fact does not.
- **Answer accuracy.** No answer model and no judge ran.
- The Chinese data, other memo options (`--project`, other models in memo), and memo's chunking against one vector
  per record.

## Before the paid agent run

From LifeBench_eval `master` at `7f16350` (files read, not run):

- **The judge is an LLM, prompted in Chinese.** `src/evaluators/llm_judge.py` tells the judge "被评内容为中文" (the content
  is Chinese). `config/datasets/lifebench.yaml` takes the model from `${LLM_MODEL}` (the code falls back to
  `deepseek-chat`), sends it through OpenRouter by default, three votes per question, majority wins. An English run
  needs either that prompt as is (the judge is told the content is Chinese) or an English copy. Which language the
  leaderboard ran on is not stated next to it; the default config is Chinese, so an English score may not be
  comparable.
- **The dataset config is Chinese.** `lifebench.yaml` sets `memory_language: zh` and points at the Chinese LoCoMo
  file; the English one is `locomo_format/lifebench_locomo_conversation_format_v2.0_3380QA_en.json`.
- **The judge reads the score points and `ask_time`.** Knowledge update is judged "as of the question's time", so
  the agent must get `ask_time` with the question (`build_question_evidence_mapping.py` strips an ask-time prefix
  from the Chinese LoCoMo questions; the English file was not checked).
- **Answers are free text**, judged CORRECT or WRONG on "the core of the question"; an Unanswerable question is
  correct only when the answer declines. No fixed format.
- **The leaderboard feeds records day by day** (ADD and SEARCH interleaved by date). A fair comparison builds the
  store the same way, or says it does not.
- Gold evidence given straight to the answer model scores 97.3% (DeepSeek-V4-Flash, LifeBench README), so the gap
  between that and an agent run is retrieval plus reasoning.

## Agent pilot, 50 questions

Run 2026-11-08. The first paid run on LifeBench: OpenClaw answering with Claude Sonnet 5.5, once with WireCat Memo and
once with the records as plain files, judged by LifeBench_eval's own judge.

### Why this was run

The search numbers above say what memo finds, not whether an agent answers right. Before a run on all 348 questions
(or all ten people), the owner wanted a small paid run to see how an agent with memo does, what it costs and what
breaks. Budget: $10 in total for answers and judge.

### Setup

- **Questions**: 50 of fenghaoran's 348 (seed 20261108, [pilot-subset-fenghaoran-50.json](pilot-subset-fenghaoran-50.json)).
  Each question sits in the stratum of its rarest category, and the strata get seats in proportion to their size,
  at least two each. Unanswerable gets a fixed 5 seats, not its share of 9, so the declines do not carry the score.
  **46 were answered**: the memo run hit its spending cap 4 questions early (q317, q331, q334, q339), and the files
  run was then given the same 46, so both setups answer the same questions.
- **Agents**: OpenClaw 2026.10.9, `anthropic/claude-sonnet-5-5`, default thinking, one fresh session per question,
  600 s limit. The prompt gives the owner's name, "Today is <ask_time>", says records dated later did not exist yet,
  and asks for `{"answer": "..."}` in plain English, or a refusal if the records do not hold the answer
  ([openclaw_lifebench.py](openclaw_lifebench.py)).
  - **memo**: memo 0.131.50, the store built as above with [memo_clean.py](memo_clean.py) (real senders and titles,
    e5-small vectors), reached through the `memo` command and its cli-memo skill.
  - **files**: the 4,986 records as Markdown files (`date:` line, then the record) in OpenClaw's memory folder,
    indexed by OpenClaw's own memory search.
  - Both hold the whole year, not a store that grows day by day.
- **Runner**: `openclaw_runner.py` from `perf/kg-memory-10k-prep` at `2a59831` (unchanged since `676e46a`), wrapped by
  [openclaw_lifebench.py](openclaw_lifebench.py) for the prompt, the record names and a spending cap. Its OpenClaw
  root is a copy of `openclaw-10k` (Node, OpenClaw, llama.cpp and its model; no sign-in, no transcripts), so the
  files workspace and memory index of the 10k runs were not touched. D-Bus is off for OpenClaw and memo.
- **Judge**: LifeBench_eval's own (`master` at `7f16350`): `deepseek/deepseek-chat` on OpenRouter (DeepSeek V3, the
  OpenRouter name of `deepseek-chat`), temperature 0, three votes, majority wins, its system and user prompt word for
  word ([judge-prompt-zh.txt](judge-prompt-zh.txt), read out of `llm_judge.py` with `ast`). One change:
  "被评内容为中文" (the content is Chinese) became "被评内容为英文" (the content is English). LifeBench_eval has no English
  prompt. The prompt asks for reasoning in Chinese; it was left so. [judge.py](judge.py).
- **Cost**: from each answer's token counts at Anthropic's list price for Sonnet 5.5 ($2 in, $10 out, $0.20 cache
  read, $2.50 cache write per million tokens). OpenClaw's own estimate is shown beside it; it is about 20% lower,
  for a reason not checked. Cache writes are the 5-minute kind: the stored usage shows no 1-hour write in 701 answer
  messages, and OpenClaw's `resolveCacheRetention` falls back to "short" for Anthropic when nothing is configured.
  The judge at OpenRouter's list price ($0.32 in, $0.89 out). All are list prices, not the billed amounts.
- **The `computer` tool**: OpenClaw offers its agents a desktop tool. Sonnet called it 3 times (once for memo, twice
  for files: a screenshot and a wait); each call failed because the throwaway root has no gateway credentials, so
  nothing reached a desktop. A full run should deny the tool.

```sh
python3 -I pilot.py --fixture ~/.cache/wirecat-bench/lifebench/fixtures/fenghaoran \
  --qa ~/.cache/wirecat-bench/lifebench/src/life_bench_data/version2/data_en/fenghaoran/QA_all/QA.json \
  --size 50 --seed 20261108 --output ~/.cache/wirecat-bench/lifebench/pilots/fenghaoran-50u5
./run-pilot.sh --agents memo,files --only <ids> --label <batch> --max-usd <cap> --no-judge --yes
python3 -I judge.py validate --items judge-validation.json --output judge-validation-deepseek.json
python3 -I judge.py judge --fixture <pilot> --run memo=<answers> --run files=<answers> --output pilot-judge-deepseek.json
python3 -I pilot_report.py --judged pilot-judge-deepseek.json --run memo=<answers> --run files=<answers> \
  --extra-usd 0.071 --output pilot-results.json
```

The answers ran in three batches per setup (2 smoke questions, then two halves of the rest, taken alternately in id
order so each half covers every category), so spend could be checked between them. The batches were merged before
judging.

| File | What it does |
| --- | --- |
| [pilot.py](pilot.py) | the stratified subset |
| [openclaw_lifebench.py](openclaw_lifebench.py) | the kg runner with the LifeBench prompt, record names and a spending cap |
| [run-pilot.sh](run-pilot.sh) | subset, OpenClaw root, store and index, answers, judge |
| [judge.py](judge.py) | LifeBench_eval's judge (`judge`), its check on hand-labelled answers (`validate`), a cost estimate |
| [judge-prompt-zh.txt](judge-prompt-zh.txt) | the judge prompt in use; [judge-prompt.txt](judge-prompt.txt) is an English translation, not used for scores |
| [judge-validation.json](judge-validation.json) | 22 hand-labelled answers |
| [pilot_report.py](pilot_report.py) | the tables below |
| [pilot-judge-deepseek.json](pilot-judge-deepseek.json), [pilot-results.json](pilot-results.json) | every verdict, answer, vote, cost and time |

### Is the judge right?

22 answers written by hand on 8 subset questions: for 6 answerable ones the gold answer, a paraphrase, and one with a
wrong key value (a date two days off, another pace, a made-up reason); for 2 unanswerable ones a refusal and a
made-up answer. deepseek-chat labelled all 22 as a careful reader would, with no split vote
([judge-validation-deepseek.json](judge-validation-deepseek.json), $0.04). The items are short and clear-cut. The real
answers run to several paragraphs; long answers that mix right and wrong claims were not tested this way. In the run, no answer got a split vote (CORRECT and WRONG on the same answer); 4
votes failed (empty or unparseable reply after three tries) on 4 files answers, and the other two votes decided.

A side note: an earlier draft of this pilot judged with Claude Haiku 5.5 and the English translation. It also agreed
on 22 of 22 ([judge-validation-haiku-en.json](judge-validation-haiku-en.json)) and on both smoke answers. No score
here uses it.

Hand reading of the 5 WRONG verdicts and 6 random CORRECT ones: all 11 match the gold answer. One WRONG is probably the data's fault:
for q294 ("my personal best pace for a 10 km run?") the gold is 5:58/km from 31 August, but a record of 10 August
holds a 10 km at 4:53/km, which the files agent found and gave.

### Results (46 questions)

| Category | Questions | OpenClaw + memo | OpenClaw + files |
| --- | ---: | ---: | ---: |
| All | 46 | 43 (93%) | 44 (96%) |
| Answerable | 41 | 38 (93%) | 39 (95%) |
| Single-hop | 24 | 22 | 23 |
| Multi-hop | 14 | 13 | 13 |
| Temporal | 8 | 8 | 8 |
| Pattern recognition | 7 | 6 | 5 |
| Knowledge update | 6 | 5 | 5 |
| Causal | 4 | 4 | 4 |
| Conflict | 8 | 7 | 8 |
| Hidden information | 1 | 1 | 1 |
| Unanswerable | 5 | 5 | 5 |

A question can have several categories, so the rows add up to more than 46. 95% intervals (Wilson): memo 82–98%,
files 86–99%. One question apart is no difference at this size.

| Setup | Answers, list price | OpenClaw estimate | A question, mean / max | Median seconds (max) | Median tool calls | Failed runs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| memo | $5.05 | $3.97 | $0.110 / $0.462 | 50 (243) | 18 | 0 |
| files | $4.23 | $3.37 | $0.092 / $0.201 | 35 (79) | 13 | 0 |

Total spent: answers $9.28, judge $0.19 (both runs), judge checks and drafts $0.07: **$9.54**.

The questions both setups got wrong, or one did:

| Question | memo | files | What went wrong |
| --- | --- | --- | --- |
| q164 April health habits (Multi-hop, Pattern) | WRONG | WRONG | both described the parents' blood-pressure care; the gold is the owner's own five habits |
| q173 date of the Cotti Coffee meeting (Conflict) | WRONG | right | memo saw both dates and chose a note written on 20 March that gives 16 March; files weighed the calendar, photo and chat (15 March) |
| q300 recently completed photo project (Knowledge update) | WRONG | right | memo named another street series and said it could not confirm one was finished |
| q294 best 10 km pace (Knowledge update) | right | WRONG | files gave a faster run from the records; probably a gold flaw, see above |

### What it showed

1. **A strong agent answers almost everything, with or without memo.** 93% and 96% on 46 questions; every
   unanswerable question was declined. The search numbers above (memo hybrid finds an evidence record in the first 10
   for 70% of questions) are not a ceiling for an agent: it makes 13 to 18 tool calls per question (median), reads
   what it finds and searches again.
2. **The plain files did as well for less.** Same accuracy within one question, 16% cheaper, 30% faster at the
   median, 634 tool calls against 1,376. The files agent never called OpenClaw's memory search tool: apart from two
   failed `computer` calls (see below), every tool call was `exec`, shell commands over the 4,986 small dated files. Probably that works because the records fit in one
   folder with a date on each; it would probably not hold for a store of years of real mail.
3. **memo's cost has a long tail.** One unanswerable question (q272) took 176 tool calls, 243 s and $0.46 before the
   agent declined; the files agent's worst was $0.20. Probably a refusal is expensive when every search returns
   something close.
4. **The misses look like reasoning more than retrieval.** On q173 the memo agent quoted the records with the right
   date and still chose the other one; q164 and q300 answered about something next to the gold (the parents' health,
   another photo series); q294's gold is doubtful.

### Against LifeBench's published numbers

LifeBench_eval's leaderboard (its README at `7f16350`) gives, over all 3,380 questions: gold evidence 97.3%, the best
memory system 74.4% (Hindsight, GLM-5.2 answering), Mem0 61.5% (DeepSeek-V4-Flash). Our 93% and 96% are **not
comparable** with those, for these reasons:

- **The answer side differs.** There, a memory system returns context and one model call answers. Here an agent
  with Sonnet 5.5 searches as long as it likes (median 13 to 18 tool calls).
- **The store differs.** There, records are added day by day and each question is asked on its date. Here the
  store holds the whole year and the prompt says "today is …". Probably harder here for Knowledge update, but the
  agent may also see later records.
- **The data and judge differ.** Here the data is English and the judge's language line says English; the
  leaderboard's language is not stated next to it (the default config is Chinese). The judge model is
  `deepseek/deepseek-chat` on OpenRouter; the leaderboard does not say which model judged it.
- **The sample differs.** 46 questions of one person, with Unanswerable fixed at 5 of 50 (it is 17% of the full
  set), not 3,380 questions over ten people.

### Before a full run

- **Deny the `computer` tool**: done. [openclaw_lifebench.py](openclaw_lifebench.py) now denies it for both agents on
  every run (`tools.deny` per agent; OpenClaw's `config validate` accepts it; no paid run has used it yet).
- **Cap the spend per question, not only per run.** One memo question cost $0.46. A cap per question (or a
  tool-call limit) would stop runs like q272. The run cap stopped memo 4 questions early; a full run needs the
  budget set from these numbers: about $0.10 a question per setup, so $35 per setup for this person's 348.
- **Cap on the list price, not OpenClaw's estimate.** The estimate runs about 20% under the list price, so the cap
  lets more through than it says.
- **Add a harder setup or a smaller model.** At 93–96% the two setups cannot be told apart. A model that answers in
  one call from what memo returns (as the leaderboard does), or a smaller answer model, would show where memo's
  search matters.
- **Feed the store by date** if the score is to be put next to the leaderboard.
- **Look at the gold.** q294's gold looks wrong; on a full run, a hand check of every WRONG verdict is cheap.
- **Run the judge in parallel.** It calls deepseek-chat one vote at a time, and OpenRouter answers slowly; 3,380
  questions would probably take hours.

## Leaderboard-style: memo's search once, one model call answers

Run 2026-11-08, on the same 46 questions. No agent loop: the way LifeBench_eval scores a memory system.

### Why this was run

At 93% and 96% the agent pilot could not tell memo from plain files: an agent that searches as often as it likes
makes up for a weak search. The owner chose (NEED-1, option A) a setup where search matters: the memory system
returns context once and one model call answers, as on LifeBench's leaderboard. Three contexts: the gold evidence
(the ceiling, which should come out near LifeBench's 97.3%), memo with e5-small, memo with EmbeddingGemma.
Budget $5 for this step.

### Setup

- **Answer flow**: LifeBench_eval's gold-evidence baseline (`src/utils/direct_evidence_baseline.py` at `7f16350`),
  its system and user prompt word for word ([answer-prompt-zh.txt](answer-prompt-zh.txt), read out of the source with
  `ast`), temperature 0, max_tokens 32,768, "（无证据记录）" (no evidence records) when a question has none. Each
  memory system's adapter has its own answer prompt (Mem0's is an English seven-step one); the baseline's is the only
  one no system owns, so all three setups use it. [context_answer.py](context_answer.py).
- **Answer model**: `deepseek/deepseek-v4-flash` on OpenRouter, the baseline's default (`deepseek-v4-flash`, line 67)
  and the leaderboard's base model. The prompt is Chinese, so the answers are Chinese; the judge reads them.
- **Two changes from the baseline**: the ask time follows the question as "提问时间：<date>" (the baseline passes no
  date; Mem0's adapter passes the date of the last day it was fed, which day-by-day loading makes the ask time). And
  each record is this fixture's text under `[E<n>] <source> | <time> | <title>`, not LifeBench's own `format_evidence`.
- **Context size**: 40 records, LifeBench_eval's `config/systems/mem0.yaml` `search.top_k`. The leaderboard sets no
  shared size; each system has its own. memo was asked for 40 hits (`memo search all <question> --limit 40`, hybrid,
  the question as typed), and every hit list held 40 distinct records. Gold gives a question its own evidence records
  (median 4).
- **memo**: 0.131.57 from npm (cli-core 0.609.0), mail CLI 0.20.0, the store rebuilt with
  [memo_clean.py](memo_clean.py) (`--limit 40`; recall is still scored on the first 10) and `memo_baseline.py` of
  `perf/kg-memory-10k-prep` at `2a59831`. Gemma: `models download embeddinggemma --accept-terms` and
  `MEMO_EMBEDDING_MODEL=embeddinggemma` for the sync (the baseline's way; it sets the same model `memo models set`
  would). Both stores hold 6,070 vectors of their model (`embeddings.model` is `local:e5-small:384` and
  `local:embeddinggemma:768`). Embedding took 2 minutes with e5-small (102 s, 10 sync runs) and 16 minutes with Gemma (959 s, 142 sync runs).
- **Judge**: as in the pilot, deepseek-chat on OpenRouter, three votes, LifeBench's prompt with the language line set
  to English. Now six questions at a time (`--workers 6`); the votes of one question still run in order.
- **Cost**: OpenRouter's billed cost (`usage.cost` on every reply), not a list price.

```sh
export PATH=~/.cache/wirecat-bench/memo-pkg-0.131.57/node_modules/.bin:$PATH
flock heavy.lock python3 -I -B memo_clean.py --baseline <kg>/memo_baseline.py --limit 40 \
  --fixture ~/.cache/wirecat-bench/lifebench/pilots/fenghaoran-46 --output <store> --memo memo --mail mail \
  --model e5-small        # then --model embeddinggemma
python3 -I context_answer.py --fixture <pilot-46> --setup gold --output <gold>
python3 -I context_answer.py --fixture <pilot-46> --setup "memo=<store>/per-query.json#hybrid (e5-small), question verbatim" \
  --output <memo-e5>
python3 -I judge.py judge --fixture <pilot-46> --run gold=<gold> --workers 6 --output <judge-gold.json>
python3 -I context_report.py --fixture <pilot-46> --run gold=<gold>:<judge-gold.json> --run memo-e5=... \
  --run memo-gemma=... --output context-results.json
```

### Results (46 questions)

| Category | Questions | Gold evidence | memo e5-small | memo Gemma | Gold (published) | Hindsight (published) | Mem0 (published) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 46 | 44 (96%) | 39 (85%) | 37 (80%) | 97.3% | 72.0% | 61.5% |
| Single-hop | 24 | 24 | 21 | 19 | 98.1% | 83.4% | 78.1% |
| Multi-hop | 14 | 12 | 11 | 11 | 94.8% | 54.0% | 41.4% |
| Temporal | 8 | 6 | 6 | 5 | 94.9% | 44.3% | 32.5% |
| Pattern recognition | 7 | 7 | 6 | 6 | 93.7% | 58.8% | 48.5% |
| Knowledge update | 6 | 6 | 4 | 3 | 96.1% | 85.1% | 75.8% |
| Causal | 4 | 4 | 4 | 4 | 94.1% | 67.8% | 52.5% |
| Conflict | 8 | 8 | 8 | 7 | 98.1% | 80.7% | 78.1% |
| Hidden information | 1 | 0 | 0 | 0 | 93.3% | 49.5% | 32.5% |
| Unanswerable | 5 | 5 | 4 | 4 | 100% | 75.6% | 55.7% |

Published: LifeBench_eval's README at `7f16350`, all 3,380 questions over ten people, DeepSeek-V4-Flash answering.
Hindsight's best is 74.4% with GLM-5.2 answering; 72.0% is its DeepSeek-V4-Flash row, the same answer model as here.
95% intervals (Wilson) on 46 questions: 39 is 72–92%, 37 is 67–89%.

| Setup | Evidence records in the context (mean share) | Questions with some evidence in the context | Prompt tokens (median) | Answers, billed | Judge, billed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gold evidence | 1.00 | 100% | 912 | $0.008 | $0.082 |
| memo e5-small | 0.47 | 85% | 8,276 | $0.038 | $0.088 |
| memo Gemma | 0.48 | 90% | 6,868 | $0.035 | $0.088 |

Total billed for this step: **$0.34**. Failures: one memo e5-small answer (q129) came back empty: the model spent all
32,768 output tokens thinking (LifeBench_eval's limit, so it would fail there too) and is judged WRONG. Two judge
votes failed on gold answers; the other two decided. All per-question answers, verdicts and judge reasons are in
[context-results.json](context-results.json).

### What it showed

1. **The flow reproduces LifeBench's ceiling.** Gold evidence: 44 of 46 (96%) against the published 97.3%. The two
   misses are q068 (ordering eight events) and q321 (the dinner plan, Hidden information); the same answer model
   and prompt, so the rest of the table is on the same footing as theirs, apart from the caveats below.
2. **memo with e5-small: 85%,** above the published DeepSeek-V4-Flash rows of every memory system (Hindsight 72.0%,
   Mem0 61.5%). It is 11 points under the gold ceiling; 40 records hold about half of a question's evidence, and some
   of it for 85% of questions.
3. **Gemma finds more but did not score more.** It puts evidence in the context for 90% of questions (e5-small 85%)
   and its recall@10 is 0.42 (e5-small 0.34), but it answered 37 against 39. Two questions is inside the noise at
   this size; this does not show Gemma is worse, only that better recall did not show up as accuracy here.
4. **The whole-year store costs answers.** q300 ("the photography project I recently completed", asked 19 February)
   got a November exhibition from the Gemma context; LifeBench's day-by-day loading would never hold that record.
   q221 (unanswerable, "the film watched this afternoon") got "Interstellar" from a June record in both memo setups:
   not a later record, but a wrong day the model did not rule out.
5. **Both memo setups miss where gold does not:** q097, q129, q300, q304 and q221. Probably the evidence was not
   among the 40 records, or the model chose a nearby record (q221, q300 above); the other three were not read.

### Against LifeBench's published numbers

Closer than the agent pilot: the same answer model, the same answer prompt and the same judge prompt. Still not the
same contest:

- **Whole-year store** (NEED-2, the owner's choice): memo holds all of 2025; LifeBench adds records day by day and
  asks each question on its date. Later records compete with the evidence (q300 above). The question carries its ask
  time instead.
- **Context size**: 40 full records (median about 7,000 to 8,000 prompt tokens). LifeBench's systems return their own units (Mem0
  40 short facts); a whole record carries more than a fact, so 40 records is probably more context than theirs.
- **English data**, with the judge's language line set to English; the leaderboard's language is not stated next to
  it. The judge model is `deepseek/deepseek-chat` on OpenRouter; the leaderboard does not name its judge model.
- **One person, 46 questions** (Unanswerable 5 of 46), against ten people and 3,380 questions.
- **Record format**: this fixture's text, not LifeBench's `format_evidence`.

### Next

- The same flow with `--top 10` and `--top 20`, to see what accuracy costs per token of context (a few cents).
- Day-by-day loading, if a number is to stand next to the leaderboard.
- All 348 questions of this person: about $3 for the three setups at these prices (answers and judge). The stores
  already hold all 4,986 records, so no new embedding.

## Context size, and all 348 questions

Run 2026-11-08, the same flow as above (memo's hits once, `deepseek-v4-flash` answers, the deepseek-chat judge).

### Why this was run

Two questions from the 46-question run: does memo's score depend on giving the model 40 whole records (NEED-4), and
does it hold on the whole person rather than 46 questions (NEED-3)? Budget about $3.

### Is the Gemma store searched with Gemma?

Checked before the full run, because `MEMO_EMBEDDING_MODEL` (which `memo_baseline.py` sets for the sync) may not be
read by memo 0.131.57. In the Gemma store `memo models list --json` shows `embeddinggemma` as the default text model
and the only one downloaded (e5-small is not there), and every vector is `local:embeddinggemma:768`. `memo models set
embeddinggemma` was then run in that store, and the 46 searches repeated: all 46 hit lists came back identical to the
ones the answers used. So the Gemma numbers are Gemma's on both the store and the query side; probably Gemma became the
default because it was the only text model the store had.

### Context size (46 questions)

The first 10, 20 or 40 records of the same ranked hit lists. Accuracy, with the 95% interval (Wilson):

| Records | memo e5-small | memo Gemma | Evidence in the context, e5 / Gemma (mean share) | Prompt tokens, e5 / Gemma (median) |
| ---: | ---: | ---: | ---: | ---: |
| 10 | 70% (55–81) | 70% (55–81) | 0.34 / 0.42 | 2,430 / 1,996 |
| 20 | 80% (67–89) | 76% (62–86) | 0.42 / 0.45 | 4,694 / 3,807 |
| 40 | 85% (72–92) | 80% (67–89) | 0.47 / 0.48 | 8,276 / 6,868 |

From 10 to 20 records e5-small gains 5 questions and Gemma 3; from 20 to 40 both gain 2, inside the noise. 40 is not clearly
better than 20, so the full run uses **20**. Per category: [context-topk-results.json](context-topk-results.json).

### All 348 questions (20 records)

[pilot-subset-fenghaoran-348.json](pilot-subset-fenghaoran-348.json) is every question of fenghaoran (60
unanswerable). memo's searches of the two stores built above, repeated for 348 questions by
[context_search.py](context_search.py) without rebuilding them (it checks that the corpus is the one the store was
built from; 0 unmapped hits; the 46 questions searched before came back unchanged).

| Category | Questions | Gold evidence | memo e5-small | memo Gemma | Gold (published) | Hindsight (published) | Mem0 (published) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 348 | 97% (95–99) | 76% (71–80) | 80% (76–84) | 97.3% | 72.0% | 61.5% |
| Single-hop | 175 | 97% (93–98) | 77% (70–83) | 84% (78–89) | 98.1% | 83.4% | 78.1% |
| Multi-hop | 104 | 97% (92–99) | 62% (53–71) | 64% (55–73) | 94.8% | 54.0% | 41.4% |
| Temporal | 46 | 93% (82–98) | 57% (42–70) | 63% (49–75) | 94.9% | 44.3% | 32.5% |
| Pattern recognition | 49 | 98% (89–100) | 67% (53–79) | 76% (62–85) | 93.7% | 58.8% | 48.5% |
| Knowledge update | 48 | 96% (86–99) | 77% (63–87) | 83% (70–91) | 96.1% | 85.1% | 75.8% |
| Causal | 39 | 97% (87–100) | 72% (56–83) | 72% (56–83) | 94.1% | 67.8% | 52.5% |
| Conflict | 49 | 96% (86–99) | 80% (66–89) | 86% (73–93) | 98.1% | 80.7% | 78.1% |
| Hidden information | 12 | 83% (55–95) | 50% (25–75) | 50% (25–75) | 93.3% | 49.5% | 32.5% |
| Unanswerable | 60 | 100% (94–100) | 95% (86–98) | 93% (84–97) | 100% | 75.6% | 55.7% |

| Setup | Evidence in the context (mean share) | Questions with some evidence in the context | Prompt tokens (median) | Answers, billed | Judge, billed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gold evidence | 1.00 | 100% | 880 | $0.052 | $0.666 |
| memo e5-small | 0.34 | 76% | 4,588 | $0.165 | $0.667 |
| memo Gemma | 0.42 | 83% | 3,720 | $0.126 | $0.670 |

Billed for this section: 10- and 20-record runs on 46 questions $0.43, the 348-question runs $2.34; **$2.77**. No
failed answer and no failed judge vote in the 348-question runs. Every answer and verdict:
[context-348-results.json](context-348-results.json).

### What it showed

1. **Gold evidence reproduces LifeBench's ceiling on the whole person:** 97% against the published 97.3%.
2. **memo with Gemma: 80%, with e5-small: 76%,** at 20 records. The published DeepSeek-V4-Flash rows: Hindsight
   72.0%, Mem0 61.5%. Both memo setups are 17 to 21 points under the gold ceiling.
3. **Gemma leads on 348 questions; on 46 it trailed.** Of the 54 questions the two setups disagree on, Gemma alone
   was right on 34 and e5-small alone on 20 (exact McNemar test p = 0.08): probably a real gain, not yet a certain
   one. It follows retrieval: Gemma puts some evidence in the context for 83% of questions, e5-small for 76%. The 46
   questions pointed the other way, which is what 46 questions are worth.
4. **Where memo loses most is where evidence is spread:** Multi-hop (62–64% against 97% with gold) and Temporal
   (57–63%), whose questions cite many records. Over all questions, 20 records hold 34% (e5-small) and 42% (Gemma)
   of a question's evidence.
5. **memo declines well:** 93–95% on Unanswerable, against 75.6% (Hindsight) and 55.7% (Mem0) published.

### Against LifeBench's published numbers

The same answer model, answer prompt and judge prompt; the remaining differences:

- **Whole-year store** (the owner's choice, NEED-2): records dated after a question compete with its evidence; the
  question carries its ask time instead. Probably hardest on Knowledge update; it is the gap to day-by-day loading,
  not a measured penalty.
- **Context**: 20 whole records (median about 4,000 prompt tokens), against each system's own units (Mem0: 40 short
  facts).
- **English data**, the judge's language line set to English; the judge model is `deepseek/deepseek-chat` on
  OpenRouter, and the leaderboard names no judge model.
- **One person** of ten (348 of 3,380 questions); the published rows are over all ten.
- **Record format**: this fixture's text, not LifeBench's `format_evidence`; and the ask time is added to the question.
- Not run: 40 records on 348 questions (about $1.9 more, mostly the judge). The owner chose 20 records as the
  standard context (NEED-5).

## A second person: maxiulan

Run 2026-11-08, the same flow and the same 20 records, on every question of a second person.

### Why this was run

On fenghaoran, Gemma led e5-small 80% to 76%, with p = 0.08: probably real, not certain. The owner chose (NEED-6,
option C) one more person before deciding which model memo should recommend.

### Setup

- **Persona**: maxiulan (Ma Xiulan), 4,605 records, 352 questions (58 unanswerable,
  [pilot-subset-maxiulan-352.json](pilot-subset-maxiulan-352.json)). Of the nine others, her mix of sources differs
  most from fenghaoran's (sum of the differences in each source's share: 0.185; the next is 0.156): more photos (15%
  against 10%) and text messages (13% against 11%), fewer calendar entries (12% against 15%) and notifications (10%
  against 14%).
- **memo 0.131.57** for both persons, so they compare. The newest on npm is 0.131.59, but it is built on cli-core
  0.610.0; the cli-core 0.611.0 bump (with #2667) had not landed.
- **Gemma through `memo models set embeddinggemma`**: [memo_clean.py](memo_clean.py) now runs it before the
  embedding sync. The store's only and default text model is `embeddinggemma`, and its 5,453 vectors are
  `local:embeddinggemma:768`. Embedding: e5-small 80 s, Gemma 632 s.
- Everything else as for fenghaoran: 40 hits per search, the first 20 distinct records as context,
  `deepseek-v4-flash` answering with LifeBench's gold-evidence prompt, the deepseek-chat judge.

### Results

Accuracy with the 95% interval (Wilson). "Both" counts all 700 questions once.

| Category | fenghaoran gold | fenghaoran e5-small | fenghaoran Gemma | maxiulan gold | maxiulan e5-small | maxiulan Gemma | Both: gold | Both: e5-small | Both: Gemma |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 97% (95–99) | 76% (71–80) | 80% (76–84) | 98% (96–99) | 73% (68–77) | 75% (71–80) | 98% (96–98) | 74% (71–78) | 78% (74–81) |
| Single-hop | 97% (93–98) | 77% (70–83) | 84% (78–89) | 98% (95–99) | 75% (68–81) | 81% (75–87) | 97% (95–99) | 76% (71–80) | 83% (78–86) |
| Multi-hop | 97% (92–99) | 62% (53–71) | 64% (55–73) | 97% (92–99) | 63% (55–71) | 66% (57–74) | 97% (94–98) | 63% (57–69) | 65% (59–71) |
| Temporal | 93% (82–98) | 57% (42–70) | 63% (49–75) | 98% (91–100) | 59% (47–71) | 64% (52–75) | 96% (91–99) | 58% (49–67) | 64% (54–72) |
| Pattern recognition | 98% (89–100) | 67% (53–79) | 76% (62–85) | 96% (88–99) | 63% (50–74) | 65% (52–76) | 97% (92–99) | 65% (56–73) | 70% (61–78) |
| Knowledge update | 96% (86–99) | 77% (63–87) | 83% (70–91) | 96% (85–99) | 76% (62–86) | 70% (55–81) | 96% (90–98) | 77% (67–84) | 77% (67–84) |
| Causal | 97% (87–100) | 72% (56–83) | 72% (56–83) | 96% (85–99) | 67% (53–79) | 74% (60–84) | 96% (90–99) | 69% (59–78) | 73% (63–81) |
| Conflict | 96% (86–99) | 80% (66–89) | 86% (73–93) | 98% (88–100) | 80% (65–89) | 86% (73–94) | 97% (91–99) | 80% (70–87) | 86% (78–92) |
| Hidden information | 83% (55–95) | 50% (25–75) | 50% (25–75) | 96% (80–99) | 75% (55–88) | 75% (55–88) | 92% (78–97) | 67% (50–80) | 67% (50–80) |
| Unanswerable | 100% (94–100) | 95% (86–98) | 93% (84–97) | 100% (94–100) | 84% (73–92) | 78% (65–86) | 100% (97–100) | 90% (83–94) | 86% (78–91) |

Gemma against e5-small, question by question (exact McNemar test on the questions where only one is right):

| Person | Only e5-small right | Only Gemma right | p |
| --- | ---: | ---: | ---: |
| fenghaoran | 20 | 34 | 0.076 |
| maxiulan | 29 | 38 | 0.33 |
| Both | 49 | 72 | 0.045 |

maxiulan: evidence in the context (mean share) 0.32 with e5-small and 0.43 with Gemma; some evidence for 70% and 83%
of questions. Recall@10 0.28 and 0.37. No failed answer or vote. Billed $2.49 (answers $0.45, judge $2.04).
[context-maxiulan-results.json](context-maxiulan-results.json), [persons-results.json](persons-results.json),
from [persons_report.py](persons_report.py).

### What it showed

1. **Gemma is better than e5-small over both persons:** 78% against 74%, p = 0.045 on 700 questions. Each person on
   their own leans the same way without settling it (p 0.076 and 0.33). The gain follows retrieval: with Gemma some
   evidence reaches the model for 83% of questions in both persons, with e5-small for 70% to 76%.
2. **It gains most on Single-hop and Conflict** (+7 and +6 points pooled) and nothing on Knowledge update or Hidden
   information.
3. **Gemma declines a little worse:** Unanswerable 86% against 90% pooled (78% against 84% for maxiulan). Probably
   because its hits are closer in meaning, so the model finds something that looks like an answer more often. It is
   the one category where e5-small is ahead in both persons.
4. **The gold ceiling holds on the second person:** 98%, so the flow and the judge behave the same on her data.
5. **memo is 17 to 25 points under the ceiling** (Gemma 17 and 23, e5-small 21 and 25), most on Multi-hop and Temporal.

The leaderboard caveats above all still hold: a whole-year store, 20 whole records, English, two people of ten.

## Date-bounded search: only records from before the question

Run 2026-11-08 to 11-09: the leaderboard-fairness check.

### Why this was run

LifeBench feeds a memory system day by day, so a search never sees a record dated after its question. The runs above
search the whole year, and the caveat on every number has been "later records compete with the evidence". This run
removes that difference for search, on the two persons already built, to see how much it moves the score.

### Setup

- **Same** stores (memo 0.131.57, e5-small and Gemma, both persons), 20 records, `deepseek-v4-flash` answering with
  LifeBench's prompt, the deepseek-chat judge.
- **The bound is memo's own**: `<question> date<<day after ask_time>` with `--timezone UTC`
  (cli-core `docs/search/query-language.md`: notes and mail take a `date` field; a date-only bound means the start of
  that day, so `date<=<ask day>` would drop the ask day itself). Meaning search still runs with the bound (every hit
  `found_by: meaning` in a check); the reply says `complete: false` only because memo's CRM source rejects the field,
  and this store has no CRM data. The script drops any hit dated later as a check: memo returned none in 1,400
  searches. No over-fetching was needed.
- **Only changed contexts are re-asked**: a question whose 20 records came out the same, in the same order, keeps its
  earlier answer and verdict ("reused"). The 20 records changed for 130 to 141 questions per person and model (268 to
  275 of 700 per model).
- **Resumable**: [run-date-bounded.sh](run-date-bounded.sh) `search`, `changed`, `answer`; search rows, answers and
  verdicts land one per line as they finish and a rerun skips them. One answer run was cut by a dropped connection
  (now retried, `http.client.HTTPException`) and resumed from 347 of 348 saved answers.
- Gold evidence does not depend on search and is reused.

### Results

Both persons pooled (700 questions), in the leaderboard's row format (accuracy per category in percent, micro over
all questions, macro the mean of the nine categories):

| Setup | SH | MH | TR | ND | KU | CR | CD | HI | UA | Micro | Macro |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gold evidence | 97.4 | 96.9 | 96.2 | 97.2 | 95.7 | 96.5 | 96.8 | 91.7 | 100.0 | 97.6 | 96.5 |
| memo Gemma, date-bounded | 82.7 | 66.1 | 63.8 | 68.9 | 79.8 | 72.9 | 86.0 | 66.7 | 83.9 | 77.7 | 74.5 |
| memo Gemma, whole year | 82.7 | 65.2 | 63.8 | 69.8 | 76.6 | 72.9 | 86.0 | 66.7 | 85.6 | 77.7 | 74.4 |
| memo e5-small, date-bounded | 78.0 | 63.0 | 58.1 | 66.0 | 77.7 | 69.4 | 79.6 | 66.7 | 89.8 | 75.3 | 72.0 |
| memo e5-small, whole year | 76.2 | 63.0 | 58.1 | 65.1 | 76.6 | 69.4 | 79.6 | 66.7 | 89.8 | 74.4 | 71.6 |
| *Published, all ten people:* Hindsight (DeepSeek-V4-Flash) | 83.43 | 53.98 | 44.34 | 58.75 | 85.09 | 67.83 | 80.66 | 49.48 | 75.56 | 71.98 | 66.57 |
| *Published:* Mem0 (DeepSeek-V4-Flash) | 78.09 | 41.41 | 32.45 | 48.48 | 75.84 | 52.55 | 78.07 | 32.47 | 55.73 | 61.54 | 55.01 |
| *Published:* gold evidence | 98.14 | 94.85 | 94.91 | 93.73 | 96.14 | 94.10 | 98.11 | 93.30 | 100.00 | 97.28 | 95.92 |

SH single-hop, MH multi-hop, TR temporal, ND pattern recognition, KU knowledge update, CR causal, CD conflict, HI
hidden information, UA unanswerable.

Question by question, against the whole-year run (exact McNemar test on the verdicts that changed):

| Person | Setup | Whole year | Date-bounded | Contexts changed | Wrong to right | Right to wrong | p |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| fenghaoran | memo e5-small | 265 | 264 | 141 | 5 | 6 | 1.0 |
| fenghaoran | memo Gemma | 279 | 271 | 130 | 2 | 10 | 0.039 |
| maxiulan | memo e5-small | 256 | 263 | 134 | 10 | 3 | 0.092 |
| maxiulan | memo Gemma | 265 | 273 | 138 | 10 | 2 | 0.039 |

Billed: $1.44 (answers $0.50, judge $0.94 for the 543 re-asked questions). Every row:
[date-bounded-results.json](date-bounded-results.json), [context-bounded-fenghaoran-results.json](context-bounded-fenghaoran-results.json),
[context-bounded-maxiulan-results.json](context-bounded-maxiulan-results.json), from [bounded_compare.py](bounded_compare.py).

### What it showed

1. **The whole-year store was not what lifted memo's score.** Pooled, Gemma stays at 77.7% micro (macro 74.4% →
   74.5%) and e5-small moves 74.4% → 75.3% (macro 71.6% → 72.0%). Knowledge update, the category later records should
   hurt most, gains 3 points with Gemma and 1 with e5-small.
2. **The per-person swings cancel and point both ways.** Gemma loses 8 verdicts on fenghaoran and gains 8 on maxiulan,
   each with p = 0.039. A real effect of the bound would not flip sign between two people; probably most of these are
   answers and verdicts that would also change on a plain rerun (the answer model and judge are not deterministic at
   temperature 0). That noise was measured next: about 1 verdict in 6 changes on a plain rerun, so these swings are
   within it (see "Run-to-run noise").
3. **With the leaderboard's search rule, memo still scores above the published memory systems:** Gemma 77.7% micro
   and 74.5% macro against Hindsight's 72.0% and 66.6% and Mem0's 61.5% and 55.0% (same answer model). memo's
   largest leads over Hindsight are Temporal (+19.5), Hidden information (+17.2) and Multi-hop (+12.1); Hindsight leads
   on Knowledge update (85.1% against 79.8%) and, by 0.7, on Single-hop.

### Against LifeBench's published numbers

What still differs: memo holds every record from the start and only the search is bounded (LifeBench adds records
day by day, so any processing at ingest time sees only the past; memo does none here), 20 whole records as context,
English data and an English language line for the judge, two people of ten, this fixture's record text instead of
LifeBench's `format_evidence`, and the ask time added to the question.

## Run-to-run noise: the same records, asked and judged again

Run 2026-11-09.

### Why this was run

In the date-bounded run, Gemma lost 8 verdicts on fenghaoran and gained 8 on maxiulan, each with p = 0.039. A real
effect of the date bound would not change sign between two people. The question: how many verdicts change when nothing
changes at all, so that the swings above and the Gemma against e5-small gap can be read against it?

### Setup

- **Sample:** 70 questions per person, drawn with seed 20261109 from all of that person's questions, the same 70 for
  both models. 280 question-and-model pairs in all.
- **Nothing changed but the run:** each question gets the same 20 records in the same order as in the date-bounded
  run (the script checks this and stops on any difference), the same `deepseek-v4-flash` answer call and the same
  deepseek-chat judge, three votes. It is compared with the date-bounded run's verdicts.
- **Resumable:** [run-noise.sh](run-noise.sh) saves answers and verdicts one per line, and a rerun skips them. The run
  was stopped once at the spending cap and resumed, stopped once more for an answer request that hung for 16 minutes
  (the same question had taken 2 seconds before; probably OpenRouter kept the connection alive, so the 600-second
  socket timeout never fired), and resumed after a reboot. No saved row was lost and no question was paid for twice.
- [noise_compare.py](noise_compare.py) writes [noise-results.json](noise-results.json).

```sh
/home/leemour/Projects/AI/cli-testing-wt-lifebench/performance/agents/lifebench/run-noise.sh
python3 -I noise_compare.py --output noise-results.json
```

### Results

| Person | Setup | Sampled | Right, first run | Right, rerun | Verdicts changed | Wrong to right | Right to wrong | Changed share (95%) | Same answer text |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fenghaoran | memo e5-small | 70 | 52 | 46 | 18 | 6 | 12 | 25.7% (16.9–37.0) | 7 |
| fenghaoran | memo Gemma | 70 | 52 | 54 | 12 | 7 | 5 | 17.1% (10.1–27.6) | 12 |
| maxiulan | memo e5-small | 70 | 54 | 51 | 11 | 4 | 7 | 15.7% (9.0–26.0) | 14 |
| maxiulan | memo Gemma | 70 | 55 | 59 | 8 | 6 | 2 | 11.4% (5.9–21.0) | 6 |
| fenghaoran | both models | 140 | 104 | 100 | 30 | 13 | 17 | 21.4% (15.4–28.9) | 19 |
| maxiulan | both models | 140 | 109 | 110 | 19 | 10 | 9 | 13.6% (8.9–20.2) | 20 |
| **All** | both models | 280 | 213 | 210 | 49 | 23 | 26 | 17.5% (13.5–22.4) | 39 |

The range is Wilson's 95% interval. "Same answer text" counts answers identical to the first run's, character for
character. No failed answer or vote. Billed: $1.17 (answers $0.63, judge $0.54). Requests cut off when the run was
stopped are not in this sum; OpenRouter may have billed them.

### What it showed

1. **About 1 verdict in 6 changes on a plain rerun** (17.5%, 13.5–22.4), and only 39 of 280 answers come back with the
   same text. Temperature 0 does not make this flow repeatable.
2. **The changes cancel in the total.** 213 right in the first run, 210 in the rerun: 23 wrong to right and 26 right
   to wrong. A score over hundreds of questions holds to about a point; a single question's verdict does not.
3. **A plain rerun moves one person and one model by up to 6 net verdicts in 70** (fenghaoran e5-small, 52 to 46).
   The date-bounded swings of 8 net verdicts in about 135 changed contexts are smaller than that, so they are noise,
   not an effect of the date bound.
4. **Open:** the date-bounded run changed a verdict for only 8% to 10% of the questions it re-asked (11 to 13 of 130 to
   141), half the rate of this plain rerun. A new context should change a verdict at least as often as no change at
   all. Not explained: possibly OpenRouter sent the requests to different providers on different days.
5. **The Gemma against e5-small comparison** (78% against 74% pooled, p = 0.045) is a paired test that counts every
   verdict as fixed. Random flips probably add disagreements to both sides alike, so the lead is probably real, but
   small next to the noise; a second run of all 700 questions would settle it.

## Claude Code with six memory setups, all 348 questions

Run 2026-11-27 (answers 01:13 to 09:30 UTC, judge to 2026-11-28 12:57). Stage 1 of the owner's ruling
NEED-126 A: one person in full, Claude Code answering.

### Why this was run

The owner wants to know whether memory engines differ when a strong agent answers on a set that looks like a real
life: one person's phone over a year, not a chat. The LoCoMo round (Claude Code + Claude Sonnet 5.5) found no
engine above plain files, but LoCoMo histories are small enough for grep. The agent pilot above put memo and files
at 93% and 96% on 46 questions, too close to tell apart. This run asks all 348 of fenghaoran's questions of six
setups with the same agent and model, to see whether the setups separate at all at this level.

### Setup

- **Agent**: Claude Code 2.1.332, `claude -p`, model `claude-sonnet-5-5`, on the owner's subscription. One fresh
  session per question, 600 s limit, up to 7 sessions at a time across setups.
- **Prompt**: the agent pilot's ([openclaw_lifebench.py](openclaw_lifebench.py), `PROMPT`): the owner's name,
  "Today is <ask time>" (the date LifeBench gives), records dated later did not exist yet, a JSON answer or a
  refusal. Only the sentence on where the records are changes per setup ([claude_lifebench.py](claude_lifebench.py),
  `WHERE`).
- **Setups**, each holding the whole year (4,986 records), as in the pilot:
  - **files**: one Markdown file per record (`date:` line, then the record), `Bash` and `Read`.
  - **WireCat**: memo 0.154.0, EmbeddingGemma, the store built with [memo_clean.py](memo_clean.py)'s real senders
    and titles ([memo_store.py](memo_store.py): its loading steps alone, 18 minutes to embed), `Bash` and `Read`,
    the cli-memo skill through `memo skill show`. The notes and mbox the store was built from are not mounted:
    memo searches and shows without them, so the agent cannot grep around memo.
  - **Hindsight** 1.2.3 (Docker), extraction with OpenAI gpt-4o-mini, one bank, one retain item per record with its
    time, **auto-consolidation off** (see below). Its MCP server, write tools denied.
  - **Honcho** 3.6.1 (Docker), every model call gpt-4o-mini, one workspace, the owner as the only peer, one session
    per record source, one message per record dated to the record. Its MCP package (stdio), write tools denied.
  - **Mem0** and **Supermemory**: not run, see below.
- **Engine attachment** as on the LoCoMo page's `claude_locomo.py` (its `TOOLS`, `WRITES` and `mcp_config` are
  imported; that page is on branch `perf/locomo-memory-agents`): only the engine's MCP server
  (`--strict-mcp-config`), its write tools in `--disallowedTools`, `--setting-sources ""`, no other tools.
- **Sandbox**: every session runs in bubblewrap with `/usr`, `/etc`, the claude binary and a fresh workspace as
  `HOME`, plus per setup the files folder, memo and its store (writes go to a throwaway overlay), or bun and
  Honcho's MCP source. The owner's home, `/var/tmp` (the LifeBench download with the gold answers, the fixtures,
  other benchmarks) and `/tmp` are not mounted. The environment is an allowlist with D-Bus off. A probe with no
  model listed every one of those paths as absent and found no `QA.json` anywhere. The sign-in is the owner's
  access token, passed through a pipe (`CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR`), so it is in no process
  environment. A model probe showed that `CLAUDE_CODE_OAUTH_TOKEN` would be readable from `/proc/<pid>/environ`,
  and that `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` cannot be used here (it wraps Bash in a second bubblewrap, which
  cannot nest). Every transcript and workspace was scanned for the token and for words of the answer key, the
  download and the owner's home: none in 1,392 answers. No tool call went to the network.
- **Stages**: 2 questions per setup (`q002`, `q221`), then 5 more (`q065`, `q164`, `q173`, `q300`, `q333`), then the
  other 341. The same ids for every setup. The staged answers are part of the 348.
- **Judge**: LifeBench_eval's prompt and three votes as in the pilot ([judge.py](judge.py)), the language line set to
  English, with two changes. Voting stops once one label has two of the three votes (`--stop-at-majority`): the
  verdict is the same, the call count about two thirds. And the model ran on **DeepSeek's own API**
  (`deepseek-chat`, the name `llm_judge.py` falls back to), not OpenRouter: the OpenRouter account ran out of
  credit (HTTP 402) after two 7-question smoke judgements with `deepseek/deepseek-chat`, and every vote of the
  first full judging failed. On DeepSeek's API the judge labelled all 22 hand-labelled answers of
  [judge-validation.json](judge-validation.json) as a careful reader would, with no split vote. DeepSeek's
  `deepseek-chat` is not certain to be the same model as OpenRouter's `deepseek/deepseek-chat`, so the judge is not
  identical to the pilot's. No vote failed.
- **A reply without the JSON wrapper** (files 9, WireCat 5, Honcho 6, all complete answers in plain text) is judged
  on its text, as `judge.py` does. These were not rerun: a second try only for them would favour those questions.
- **Cost**: answers at Anthropic's list price as `claude -p` reports it (`total_cost_usd`). They ran on the
  subscription, so this is not money spent.

```sh
python3 -I adapter.py --data <LifeBench>/life_bench_data/version2/data_en --persona fenghaoran --output <fixture>
python3 -I pilot.py --fixture <fixture> --qa <...>/fenghaoran/QA_all/QA.json --size 348 --seed 20261108 \
  --min-per-stratum 0 --unanswerable 60 --output <fenghaoran-348>
python3 -I -B memo_store.py --baseline <kg 2a59831>/memo_baseline.py --fixture <fixture> --output <store> \
  --memo memo --mail mail --model embeddinggemma
python3 -I engine_server.py hindsight start && python3 -I ingest_hindsight.py --no-consolidation
python3 -I engine_server.py honcho start && python3 -I ingest_honcho.py
python3 -I claude_lifebench.py probe --setup files
python3 -I claude_lifebench.py answer --setup files --ids fenghaoran-q002,fenghaoran-q221 --stage s2
python3 -I claude_lifebench.py answer --setup files --all --stage full --workers 3
python3 -I judge.py judge --provider deepseek --stop-at-majority --workers 8 --fixture <fenghaoran-348> \
  --run files=<answers> --output <judge.json>
python3 -I claude_report.py --fixture <fenghaoran-348> --run files=<answers>:<judge.json> ... \
  --output claude-stage1-results.json --answers claude-stage1-answers.jsonl
```

The paths at the top of each script are this run's (`/var/tmp/wcat-lb1`). Change them for a rerun.

| File | What it does |
| --- | --- |
| [claude_lifebench.py](claude_lifebench.py) | sandbox, prompt, one session per question, scans, resume, status CSV |
| [memo_store.py](memo_store.py) | memo_clean's store without the recall passes |
| [engine_server.py](engine_server.py) | this run's Hindsight and Honcho containers, under their own names |
| [ingest_hindsight.py](ingest_hindsight.py), [ingest_honcho.py](ingest_honcho.py), [ingest_mem0.py](ingest_mem0.py) | the corpus into each engine |
| [claude_report.py](claude_report.py) | the tables below and the answer file |
| [claude-stage1-results.json](claude-stage1-results.json) | every number below |
| [claude-stage1-answers.jsonl](claude-stage1-answers.jsonl) | 1,392 answers: setup, id, categories, answer, verdict, votes, seconds, cost, tool calls |

### Results (348 questions)

Accuracy in percent. Micro is over all questions, macro the mean of the nine categories. The paired column is the
setup minus files, with a 95% bootstrap interval over questions (10,000 draws, seed 20261127). The interval counts
every verdict as fixed, so judge noise is not in it (the noise section above found about 1 verdict in 6 changing on
a plain rerun in another flow).

| Setup | Micro | Macro | vs files, micro | vs files, macro | Right only here / only files | Answers, list price | $ a question | Median s (max) | Median tool calls |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| files | 88.8 | 81.1 | | | | $16.51 | 0.047 | 15 (145) | 7 |
| WireCat | 85.3 | 78.1 | **−3.4 (−6.3…−0.6)** | −3.0 (−7.7…+1.9) | 8 / 20 | $18.42 | 0.053 | 29 (377) | 7 |
| Hindsight | 88.5 | 81.1 | −0.3 (−3.2…+2.6) | 0.0 (−6.1…+6.4) | 13 / 14 | $71.81 | 0.206 | 43 (559) | 6 |
| Honcho | 91.4 | 85.4 | +2.6 (0.0…+5.2) | +4.3 (−0.7…+9.6) | 16 / 7 | $34.65 | 0.100 | 15 (150) | 5 |

By category (questions can be in several, so the counts add up to more than 348):

| Category | Questions | files | WireCat | Hindsight | Honcho |
| --- | ---: | ---: | ---: | ---: | ---: |
| Single-hop | 175 | 90.9 | 88.0 | 89.1 | 91.4 |
| Multi-hop | 104 | 79.8 | 73.1 | 81.7 | 87.5 |
| Temporal | 46 | 84.8 | 78.3 | 89.1 | 82.6 |
| Pattern recognition | 49 | 75.5 | 67.3 | 75.5 | 81.6 |
| Knowledge update | 48 | 75.0 | 77.1 | 83.3 | 79.2 |
| Causal | 39 | 79.5 | 79.5 | 76.9 | 89.7 |
| Conflict | 49 | 95.9 | 89.8 | 93.9 | 98.0 |
| Hidden information | 12 | 50.0 | 50.0 | 41.7 | 58.3 |
| Unanswerable | 60 | 98.3 | 100.0 | 98.3 | 100.0 |

Engine spend, OpenAI gpt-4o-mini at list price ($0.15 in, $0.075 cached in, $0.60 out per million tokens), from the
tokens Hindsight reports:

| Engine | Ingest | During the answers | Time to ingest |
| --- | ---: | ---: | ---: |
| Hindsight | $2.40 (15.4M in, 13.8M of it cached, 1.9M out), plus $0.17 for the 150-record slice with consolidation on | $1.87 (`reflect` calls an LLM) | 16 min |
| Honcho | not measured | not measured (`chat` and `workspace_chat`, 147 calls) | 1 h 48 min |
| memo | none (local model) | none | 18 min to embed |

Honcho reports no token counts in its logs or database, and the OpenAI key has no usage scope, so its spend is not
known. It made about 920 deriver calls plus summaries at ingest.

Skipped:

- **Mem0**: the 4,986 records were added (fact extraction on, each with its own time, 7 minutes to send). Mem0
  extracted 1,488 memories, then stalled: 41 of 50 sampled add events still read RUNNING 36 hours after the send,
  and the memory count was the same as 5.5 hours after it. An answer run on a fifth of the year would measure the stall, not Mem0.
- **Supermemory**: its search returned HTTP 402 ("Search query limit reached ... out of credits") on the first
  probe.
- **Hindsight's observations**: with auto-consolidation on (its default), a 150-record slice made 439 facts and
  consolidated about 18 a minute, one at a time (every record is in one tag group). The year would have taken about
  13 hours and about $8. So Hindsight ran with `HINDSIGHT_API_ENABLE_AUTO_CONSOLIDATION=false`: recall searches the
  13,348 extracted facts, with no observations on top. This is not its default setup.

### What it showed

1. **At this level the setups mostly do not separate.** Files 88.8, Hindsight 88.5, Honcho 91.4, WireCat 85.3. Every
   setup declines almost every unanswerable question. The spread is about 6 points on 348 questions.
2. **WireCat is below files**, −3.4 points micro with an interval that stays below 0 (20 questions right only with
   files, 8 only with WireCat). Macro it is −3.0 and the interval crosses 0. The gap is in Multi-hop (−6.7),
   Temporal (−6.5), Pattern (−8.2) and Conflict (−6.1). WireCat is also slower (median 29 s against 15 s) and costs
   about the same. In a sample of the misses the agent found records next to the gold and stopped there, or said the
   record was missing. One search that has a colon in it fails: memo reads "check: on" as the field `check` and
   rejects the query (`query.unknown-field`). How often the agent hit that was not counted.
3. **Honcho is the only setup above files**, +2.6 micro with an interval from 0.0 to +5.2, so at the edge of noise.
   Its lead is in Multi-hop (+7.7), Causal (+10.2) and Pattern (+6.1). Its search returns the stored records as
   messages, close to the files, plus conclusions the deriver drew about the owner, and the agent called
   Honcho's own `chat` (an LLM answer from those conclusions) 147 times.
4. **Hindsight ties files** but costs four times as much per question at list price ($0.21 against $0.05) and takes
   three times as long at the median, with $1.87 of gpt-4o-mini during the answers on top.
5. **Compared with the pilot** (OpenClaw + Sonnet 5.5, 46 questions, memo 93%, files 96%): the same order between
   WireCat and files, now on all 348 questions and with an interval that excludes a tie.

### What was not measured

- **Mem0 and Supermemory**, see above. **Hindsight with observations.**
- **Engine spend for Honcho**, and the billed (not list) cost of the answers: they ran on a subscription.
- **Run-to-run spread**: one run per setup. The noise section above shows a single verdict is not stable.
- **The judge as published**: DeepSeek's API, not OpenRouter, and voting stopped at a majority. The weighted score
  is left out: with two votes a score point needs both.
- **The other nine people**, a store that grows day by day, a model other than Sonnet 5.5, and tuned engine
  settings (every engine ran with its defaults except Hindsight's consolidation).
- **Seconds** were measured with up to 7 sessions running at once on a shared machine, so they are rough.
- **Spend on this section**: the judge on DeepSeek's API, about 1.2M input and 0.12M output tokens per setup (the
  account fell from $9.05 to $8.02 while it ran, but other jobs share that key), and $0.02 on OpenRouter for the two
  smoke judgements. Hindsight $4.44 of gpt-4o-mini. Honcho unknown.
