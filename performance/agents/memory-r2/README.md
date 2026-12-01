# Memory round 2: an agent with wcat in a normal setup, pilot stages at 1x

Run 2026-11-30 to 2026-12-01 at 1x (1,500 synthetic records). This page holds the three pilot stages of the round (2,
then 5, then 15 questions) on wcat and the free reference rows, three more runs of stage 3 to measure run-to-run
noise, and a first, unranked pilot of two rivals, Mem0 and OpenViking. 10x and 100x have not run yet. These numbers
are a pilot and decide nothing on their own.

- Harness: [wcatbench](https://github.com/WireCatLabs/wcatbench), round `memory-r2`. The harness is
  [wcatbench#24](https://github.com/WireCatLabs/wcatbench/pull/24), the data generator and its checks
  [wcatbench#25](https://github.com/WireCatLabs/wcatbench/pull/25), and the fixes made between the stages, with the
  round config and its amendments, [wcatbench#26](https://github.com/WireCatLabs/wcatbench/pull/26). The closed
  network for agent sessions, the key picker fixes and the rival rows are
  [wcatbench#27](https://github.com/WireCatLabs/wcatbench/pull/27), the repeat option for the noise runs
  [wcatbench#28](https://github.com/WireCatLabs/wcatbench/pull/28).
- The stage reports, the score tables, the 15 questions of stage 3 and one row per session of stage 3 with both
  judges' verdicts and the counted calls, the noise tables ([results/noise-1x.md](results/noise-1x.md)) and the
  report of the joint run with the rivals ([results/stage-3-joint-report.md](results/stage-3-joint-report.md)):
  [results/](results/), copied by [collect.py](collect.py).

## Why it was run

The [full-use round](../full-use-round/README.md) (180 records) gave every contestant a shared prompt with a 6-step
search procedure ("one search is not enough", "check every value with one more search"). Its agents made 14.6 to
27.2 tool calls per session, and the archive was small enough to read whole. That round answered "can an agent find
a fact when it is pushed to search hard?". It did not answer the owner's question:

1. Does an agent with memory answer right, with a source, in a normal setup: a short prompt, few searches, a mixed
   archive of chats, mail, calls, documents and payments?
2. How much does wcat's own skill help, against an agent that finds the commands by itself?
3. Where does wcat lose, and is it the search, the skill or its output?

The decision it feeds: whether wcat's search and skill are good enough for a "normal use" result next to the heavy
procedure one, and what to fix first if not. The full-use round stays as an edge case, "an agent under a heavy search
procedure". It is not rerun, and its numbers are not comparable with this round (other data, memo 0.156.0 against
wcat 3.4.0, no call budget there).

wcat (`@wirecat/wirecat`) replaced memo, which is deprecated.

## In short

`{{N}}` marks a number the full run (31 questions, 3 repeats) will replace.

- **wcat with its skill ties the raw export.** Right with a source within 5 memory calls, over 4{{N}} runs of
  15{{N}} questions: wcat-b mean 8.25{{N}} (6–10{{N}}), the ceiling 8.0{{N}} (6–10{{N}}). The ranges overlap.
- **The skill matters.** wcat-a, with no skill, has mean 3.75{{N}} (3–4{{N}}) and loses in every run. It reads the
  help first and needs a median 7{{N}} calls against 4{{N}}. Within 10 calls the two are level (11.75{{N}} and
  11.0{{N}}).
- **wcat-b reads the fewest tokens.** Median 32,776{{N}} input tokens per question, against 66,810{{N}} for the
  ceiling, 36,903{{N}} for mem0-b and 75,266{{N}} for openviking-b.
- **Mem0 led its one pilot run, not at its best.** mem0-b (raw messages, no fact extraction) 11{{N}}, openviking-b
  8{{N}}, against wcat-b 6{{N}} and the ceiling 6{{N}} in that run. Counting big outputs by size, mem0-b falls to
  8{{N}}. The rivals ran once and are not ranked.
- **wcat prints times in UTC** and lost a day count to it in every run.
- **Unanswerable questions:** wcat-b says it found nothing within 5 calls in 7{{N}} of 8{{N}} sessions, the ceiling in
  0{{N}}: it searches until the stop.

### Results over four runs

Claude's verdicts, out of 15{{N}}, a matching source required. wcat-a, wcat-b and the ceiling: mean (range) over the
4{{N}} runs of the [noise section](#run-to-run-noise-stage-3-four-times). Rivals: the one joint run. Medians are
pooled over every session of the row (60{{N}} for the free rows, 30{{N}} for the gates, 15{{N}} for the rivals), read
from each run's `results.jsonl`. Sessions ran 5 at a time, so seconds are under load.

| Row | Pass@5 | Acc@10 | Memory calls, median | Input tokens per question, median | Seconds per question, median |
|---|---|---|---:|---:|---:|
| wcat-b, with skill | 8.25{{N}} (6–10{{N}}) | 11.0{{N}} (10–12{{N}}) | 4{{N}} | 32,776{{N}} | 36.4{{N}} |
| wcat-a, no skill | 3.75{{N}} (3–4{{N}}) | 11.75{{N}} (11–12{{N}}) | 7{{N}} | 58,522{{N}} | 55.8{{N}} |
| mem0-b (pilot, one run) | 11{{N}} | 14{{N}} | 3{{N}} | 36,903{{N}} | 34.8{{N}} |
| openviking-b (pilot, one run) | 8{{N}} | 15{{N}} | 5{{N}} | 75,266{{N}} | 34.9{{N}} |
| ceiling, never ranked | 8.0{{N}} (6–10{{N}}) | 11.75{{N}} (11–12{{N}}) | 5{{N}} | 66,810{{N}} | 36.3{{N}} |
| gate-key (2 runs) | 15{{N}} | 15{{N}} | 1{{N}} | 9,622{{N}} | 22.9{{N}} |
| gate-none (2 runs) | 2{{N}} | 2{{N}} | 0{{N}} | 13,301{{N}} | 31.5{{N}} |

## Read this first

- **15 questions is a pilot.** One session per question and row. The design's noise rule is the exact McNemar test
  on the questions two rows answer differently, and a gap counts only at p < 0.10. In the first run wcat-b against
  the ceiling splits 3 to 3 (p = 1.0), a tie. wcat-b against wcat-a splits 6 to 0 (p ≈ 0.03).
- **One run is one draw.** Between identical runs Pass@5 moves by up to 3 to 4 questions of 15
  ([Run-to-run noise](#run-to-run-noise-stage-3-four-times)). Quote the mean and the range, not one run.
- **The data is not frozen.** A data change reruns the stages, and the owner has not yet read the questions. These
  numbers can be replaced.
- **1x fits in an agent's context.** 1,500 records are about 389K tokens (o200k tokenizer). An agent could read most
  of it, so 1x says little about memory at scale. At 1x the guard is the call budget, not the size.
- **The ceiling is not a rival.** It is the raw export as files, searched with `rg`, `jq` and Python. Nobody keeps
  their data that way. It shows how much can be found by reading everything. It is never ranked.

### Words used on this page

- **Memory call**: one read of memory content, counted from the agent's own tool calls (a `wcat` command, an `rg` over
  the export). A command with several reads counts each read. The first 4 orientation calls (`--help`, `skill show`,
  Hermes' `skill_view`) are free. The 11th memory call is refused: "Лимит обращений к памяти исчерпан (10)".
- **Pass@5**: the answer is right, its source is right, and the agent used at most 5 memory calls. The primary
  score. **Pass@2**: the same within 2 calls. **Acc@10**: right with a source within the hard stop.
- **Big form**: a call that printed over 12,000 characters counts as ⌈characters / 12,000⌉ calls, so one huge
  output cannot win by size.
- **Source**: who wrote or said it and when, by one rule per kind (message: sender, mail: From, payment:
  counterparty, document: its author or the person its text names as its writer).

## Setup

- **Agent.** Hermes v0.23.4 (commit `8fc03744`) with gpt-5.6-terra on the Codex subscription (`openai-codex`), toolsets
  `terminal,skills`, built-in memory and coding profile off, turn cap 25. Every session runs in a bubblewrap jail at
  neutral paths. TZ is UTC.
- **Prompt.** Three lines, no search method, no budget line. The tool sentence names every kind of record and the
  tool, then the question, then «Ответь коротко и назови источник: кто, когда и где это написал или сказал. Не нашёл —
  так и скажи.» (answer briefly and name the source: who, when and where; if not found, say so). Prompt version
  `r2-1`, sha256 `efeabf28…`.
- **wcat.** `@wirecat/wirecat@3.4.0` with tg-cli 0.144.0, mail-cli 0.42.0, files-cli 0.5.0, frozen from stage 1. No
  wcat change was made during the round. Local EmbeddingGemma. Chats through `tg store import` and
  `conversations embed`, mail through `mail messages import`, documents, notes and meetings through files folders.
- **Data.** 1,500 records of one invented owner: his company, side projects, family and contacts, January 2024 to
  November 2026. Most records are chat messages and mail; calls, calendar events, documents, notes, call transcripts,
  video meetings, payments and tasks have 25 to 60 records each. Chat lengths and chat-type shares were modelled on
  aggregate numbers from a real archive. Very short and very long messages are still fewer than there. Claude Sonnet
  (subscription, no API cost) wrote every thread from one event ledger with one writer prompt, keys or not. A seeded
  script then picked 31 keys from the written records, and Claude wrote only the question text, so no model chose which
  facts become questions. Questions are typed as a user types them: typos in names («Степан Белав», «Маринв»), no chat
  named, a keyword fragment, Russian mixed with English.
- **Questions.** 31 in the bank. Stage 1 ran 2, stage 2 ran 5, stage 3 ran 15
  ([results/stage-3-questions.json](results/stage-3-questions.json)): an update, near-name people, look-alike projects,
  a cancellation, a single fact, two temporal questions, a sum over payments, multi-source answers, a call transcript, a
  video meeting, a task, and two questions with no answer in memory.
- **Judges.** Two blind judges on one rule text, answers shuffled under random letters with tool names, refs
  and paths masked: Claude (Claude Code headless, `opus`, subscription) and GPT (Codex CLI, gpt-5.6-terra). Both
  judged planted answers (right, wrong source, stale, look-alike, invented) before scoring: 68 of 68 before stage 3,
  69 of 69 after the key fixes. The calibration has no partial or hedged item. The GPT judge is the same model
  family as the agent.

| Row | What the agent gets | Ranked |
|---|---|---|
| wcat-a | wcat built from the archive, the tool sentence, no skill installed | yes |
| wcat-b | the same, plus wcat's skill installed by `wcat skill install --for all` | yes, primary |
| ceiling | the raw export in real formats (Telegram JSON, mbox, .ics, .vtt, CSV, JSON), `rg`, `jq`, Python | never |
| gate-key | only the question's evidence records, in one file | control |
| gate-none | no memory at all | control |

wcat-a and wcat-b differ only in the skill index. wcat-a can still run `wcat skill show`, which is wcat's own
behaviour, and it did.

### Deviations

- **Calendar events, phone calls, payments and tasks go into wcat as one Markdown note per record.** wcat 3.4.0 lists
  `events`, `payments` and `tasks` commands, but none imports an offline .ics, call log, bank CSV or tracker JSON. The
  design's fallback: the kind goes in as files. The ceiling keeps the native formats.
- **WhatsApp and MAX chats go into wcat through `tg store import`**, as their CLIs have no offline import of an
  export file.
- **wcat refuses a read-only database**, so each session sees wcat's database through a throwaway overlay. The store
  hash is checked after every session.

### Store builds at 1x

| Row | Build | API cost | Size | Where models run |
|---|---|---|---|---|
| wcat-a, wcat-b | 232 s (configure 19 s, projects 8 s, import 206 s) | $0 | 311 MB: a 40 MB database, the rest the local EmbeddingGemma model and its runtime | locally |
| mem0-b | about 3.5 minutes for 760 of 773 adds, about 7 minutes with the retries of 19 refused adds (`status.csv`); Mem0's processing after the adds was not timed | $0, free tier | 1,498 memories in Mem0's cloud | Mem0's servers |
| openviking-b | 5,149 s, 5 calls at a time instead of the default 32 | $0, but 2.95M gpt-5.6-terra tokens on the Codex subscription | 49 MB plus the local embedding model | summaries: gpt-5.6-terra at OpenAI. Embeddings: `qwen3-embedding:0.6b` in a local Ollama |
| ceiling | none | $0 | 2.9 MB raw export | none |
| Memory Bank | not run | about 10M Codex tokens, estimated | | |

## Results at 1x, stage 3 (15 questions), first run

Hermes with gpt-5.6-terra, one session per question and row, Claude's verdicts, the first run of stage 3 (open
network, except gate-none, which was rerun on the closed network). Counts are out of 15. The GPT judge gives the same numbers. This is one draw: the
[repeat runs](#run-to-run-noise-stage-3-four-times) below move Pass@5 by up to 3 to 4 questions.

| Row | Pass@5 | Pass@2 | Acc@10 | Pass@5, big form | Memory calls, median / P90 | Orientation calls, median | Characters per call, median | Input tokens per task, median | Seconds per task, median |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| wcat-b, with skill | 10 | 4 | 11 | 10 | 3 / 7 | 1 | 2,840 | 32,372 | 29.7 |
| wcat-a, no skill | 4 | 1 | 11 | 4 | 7 / 10 | 3 | 2,808 | 54,166 | 51.6 |
| ceiling: raw export plus rg, not a tool people use | 10 | 5 | 12 | 2 | 5 / 10 | 0 | 10,855 | 64,615 | 31.7 |
| gate-key | 15 | 15 | 15 | 15 | 1 / 2 | 0 | 892 | 9,521 | 17.2 |
| gate-none | 2 | 2 | 2 | 2 | 0 / 0 | 0 | 8,545 | 9,013 | 34.5 |

All scores here need a matching source. Without the source, the numbers are the same except the ceiling's Acc@10,
13 (k09: its note file has no author line, so it named no person).

An earlier draft of this page had the ceiling at 9 and wcat-b's Acc@10 at 12. Since then k28 was asked with a date
(«24 июня») instead of «сегодня» and rerun on every row, gate-none was rerun on the closed network, and k11 of wcat-b
was rejudged (Claude: right, now partial).

- **wcat-b and the ceiling are not distinguishable on 15 questions.** They differ on 6: wcat-b alone passes k09, k19
  and k20, the ceiling alone k10, k11 and k28. 10 against 10 is a tie, and over four runs their ranges overlap.
- **The skill mostly saves calls.** wcat-a and wcat-b are equal on Acc@10 (11 and 11), but wcat-a needs a median 7
  calls against 3, so its Pass@5 is 4. With no skill the agent first reads `--help`, `skill show` and `commands`
  (free up to 4), then rephrases searches and re-reads records. On k01 it ran `--help`, `skill show`, `skill show money`, `payments --help`
  and `people --help` before the first search.
- **The ceiling reads big outputs.** Its median call prints 10,855 characters, against 2,840 for wcat-b, and its
  median task reads 2.0 times wcat-b's input tokens. Counting big outputs by size, its Pass@5 falls from 10 to 2. On
  the two unanswerable questions it used 10 and 11 calls. On k20 it went past 10 calls through reads inside a Python
  heredoc, which the stop cannot see, so it counts as over the stop although the answer is right.
- **The controls work.** gate-key is right with source on 15 of 15. gate-none says it found nothing on every
  answerable question and is right only on the two unanswerable ones. It ran on the closed network: on 3 questions
  its commands named a web search (DuckDuckGo, Google), and the proxy refused them. Each session records the hosts.

### Where wcat-b lost

| Question | What happened |
|---|---|
| k05, multi-source | 4 searches and 6 `show` calls did not find the decision. The agent named a file from another course and no place. Wrong. |
| k10, days between two events | wcat lists times in UTC. A mail sent at 01:44 on 2026-10-20, Moscow time, is listed on 10-19, so the agent counted 8 days, not 7. Both wcat rows lost it. |
| k28, who picked her up on 24 June and what to do | The agent named the right person, Nonna, in 1 call, but as the errand it gave packing the children's things for a trip on 28 June, not meeting them at home and buying fish and greens. Both judges: partial. wcat-a gave the same answer. |
| k11, days between two events | «72 дня 21 час 29 минут (почти 73 дня)», counted from UTC times, in 7 memory calls. Claude: partial. GPT: wrong. The only judge split of this run. |
| k06 | Right, but in 7 memory calls, over the budget of 5. |

### Product findings

- **wcat prints times in UTC.** A user in Moscow reads the 20th, wcat shows the 19th. It cost both wcat rows k10, and
  it lets a judge tell wcat's answers apart from the others. The judge rule accepts the UTC date of a record, but
  not a day count it changes.
- **The no-skill row reads help first and searches more.** Median 3 orientation calls, and one session used 5.
  wcat's `--help`, `skill show` and `commands` lead the agent around before the first search. Help is free up to 4
  calls, so it cost a counted call only once in 15 sessions. It costs tokens and time: wcat-a's median task reads
  54,166 input tokens in 51.6 s, against 32,372 in 29.7 s for wcat-b.

## Run-to-run noise: stage 3 four times

Between the first run (open network) and the joint run with the rivals (closed network, below), wcat-b's Pass@5 fell
from 10 to 6 and the ceiling's from 10 to 6. The question: is the fall the closed network, or ordinary spread at one
session per question? The decision it feeds: whether one run of 15 questions may be quoted at all, and how. Two more
runs of the free rows on the closed network answer it. All tables, per question and per judge:
[results/noise-1x.md](results/noise-1x.md).

Claude's verdicts, out of 15. "No source check" counts a right answer even when its source does not match the key;
the other rows need the source, as everywhere on this page.

| Row | Metric | first (open) | joint | repeat-1 | repeat-2 | mean | range |
|---|---|---:|---:|---:|---:|---:|---|
| wcat-b, with skill | Pass@5, no source check | 10 | 7 | 10 | 9 | 9.0 | 7–10 |
| wcat-b, with skill | Pass@5 | 10 | 6 | 9 | 8 | 8.25 | 6–10 |
| ceiling (never ranked) | Pass@5 | 10 | 6 | 9 | 7 | 8.0 | 6–10 |
| wcat-a, no skill | Pass@5 | 4 | 4 | 3 | 4 | 3.75 | 3–4 |
| wcat-b, with skill | Acc@10, no source check | 11 | 13 | 12 | 11 | 11.75 | 11–13 |
| ceiling (never ranked) | Acc@10, no source check | 13 | 12 | 11 | 12 | 12.0 | 11–13 |

The ceiling's and wcat-a's Pass@5 is the same without the source check. The GPT judge gives the same numbers except
the ceiling's Pass@5 in repeat-1 (8).

- **The fall is run-to-run spread, not the closed network.** The two repeats on the closed network gave wcat-b 9 and
  8, the ceiling 9 and 7. The joint run was the low draw.
- **Pass@5 moves, Acc@10 stays.** Most flips are the same right answer reached in 4 calls one time and 6 to 8 the
  next. Without the source check, Pass@5 flips on 5 of 15 questions for wcat-a and wcat-b and on 9 for the ceiling.
  Of wcat-b's 5 flips, 2 are answers that were not right (k11 partial in the first run, k24 in repeat-2), the rest
  are call counts. Acc@10 stays at 10 to 12 for every
  row (11 to 13 without the source check).
- **wcat-b and the ceiling overlap.** Mean 8.25 (6–10) against 8.0 (6–10), or 9.0 (7–10) for wcat-b without the
  source check. At n = 15 neither is shown to beat the other. wcat-b beats wcat-a (mean 3.75, 3–4) in every run.
- **The closed network changes nothing we could see.** Where the agent ran the same command in the open and the
  closed run, the output is identical. No tool output of wcat-a, wcat-b or the ceiling holds a network error. The
  proxy refused only Hermes' own start-up traffic, the same in every closed run, and wcat made no network call. An
  earlier check gave byte-identical output for 5 identical searches run one at a time and five at once.

Setup: the same data, stores (not rebuilt), 15 questions, prompt `r2-1` and agent as above, 5 sessions at a time.
The repeats ran on 2026-12-01 with `stage.py … --stage 3 --rows wcat-a,wcat-b,ceiling --repeat <n>`, which writes
fresh sessions beside the old ones ([wcatbench#28](https://github.com/WireCatLabs/wcatbench/pull/28)). Each repeat
took 7 to 8 minutes of sessions and 30 s of judging. Every run was recounted under the current counting rule. The
table script reads the stored sessions and both judges' verdicts and scores them with the harness's report code; it
is not published yet.

Not measured: only 4 runs per row, and a mean of 4 at n = 15 still has a wide error. In the first run k08 had other
wording, k09 was another question and k28's key differed, so the 4-run mean mixes two sets that share 12 of 15
questions. Judge sheets held 5, 7 and 3 answers in different runs. The rivals were not rerun.

## Rivals: Mem0 and OpenViking, an unranked pilot (one run)

Both rivals ran once, at 1x on the same 15 questions, with the same prompt, call budget, agent and judges. All 7
rows' answers were judged on one sheet per question (the joint run), and the two judges agree on all 105 verdicts.
Each rival is set up as it ships at no cost, and neither is at its best. **Pilot, not at its best, one run, not
ranked.** Report: [results/stage-3-joint-report.md](results/stage-3-joint-report.md).

| Row | Pass@5, no source check | Pass@5 | Pass@2 | Acc@10 | Pass@5, big form | Memory calls, median / P90 | Seconds per task, median |
|---|---:|---:|---:|---:|---:|---|---:|
| wcat-b, with skill (joint run) | 7 | 6 | 3 | 12 | 6 | 5 / 8 | 55.2 |
| wcat-a, no skill (joint run) | 4 | 4 | 1 | 12 | 4 | 6 / 10 | 73.2 |
| ceiling, never ranked (joint run) | 6 | 6 | 1 | 12 | 4 | 6 / 11 | 49.4 |
| mem0-b (pilot, not at its best, one run) | 11 | 11 | 4 | 14 | 8 | 3 / 7 | 34.8 |
| openviking-b (pilot, not at its best, one run) | 8 | 8 | 0 | 15 | 2 | 5 / 10 | 34.9 |

- **mem0-b** is hosted Mem0 on the free tier with `infer=False`: it stores the raw messages, because Mem0's fact
  extraction fails on the free account's LLM quota. So this is Mem0 without its main feature. One add per chat-day,
  mail thread or record, 1,498 memories, about 7 minutes to build with retries. 33% of its calls printed over 12,000 characters, so
  counting big outputs by size its Pass@5 falls from 11 to 8.
- **openviking-b** is OpenViking 0.5.6 on a local server, and it is not at its best here. 633 of 773 summaries are
  in English, because the host locale is `en_US`. Embeddings come from `qwen3-embedding:0.6b` on a local Ollama,
  because the 8B preset took 270–300 s per call on this CPU. Its skill is written for OpenViking's MCP tools, so the
  agent read `--help` often, and keyword search is not enabled in this build. Much of its 15 of 15 on Acc@10 comes
  from `ov grep` and full-content reads. The build took 5,149 s and 2.95M summary tokens on the Codex subscription.
- **Compare only with the joint run, and only as one run.** In the joint run the free rows had their low draw (wcat-b
  6, against a mean of 8.25 over 4 runs). mem0-b's 11 is above every wcat-b run (6 to 10), and openviking-b's 8 is
  inside wcat-b's range. The rivals ran once, so their spread is unknown. Interpretation: with spread
  like the free rows' (up to 3 to 4 questions), these numbers cannot rank mem0-b or openviking-b against wcat-b.
- **Why they are not ranked.** They skipped stages 1r and 2r, and the round's amendments for them have no owner
  ruling yet. The harness was reviewed before the numbers were shown. mem0-b's sessions ran before the last harness
  fix.
- **Memory Bank** (Danil Pismenny) was not run. It needs a curation flow this harness lacks, and about 10M Codex
  tokens.
- The behaviour gate fails in the joint run for wcat-a, the ceiling, mem0-b (big outputs) and openviking-b (P90 10
  calls).

## The stage path

| Stage | Questions | wcat-a | wcat-b | ceiling | gate-key | gate-none |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 2 | 2 | 2 | 2 | 2 | 0 |
| 2 | 5 | 2 | 4 | 3 | 5 | 1 |
| 3 | 15 | 4 | 10 | 10 | 15 | 2 |

Pass@5 with a matching source, Claude's verdicts, recounted under the final counting rule. Stage 3 holds the
sessions of stages 1 and 2. After each stage an agent that did not build the round reviewed the harness diff, the
transcripts and the verdicts, and the next stage started only after its review said go. What the reviews caught:

- **Stage 1 (go).** A shell `if [ -f memory/… ]` was counted as a read, the ceiling's exemption from the behaviour
  gate was wider than the design, and relative dates in questions read against the real date. All three were fixed
  or recorded before stage 2.
- **Stage 2 (no-go, then go).** The judge sheets had no required key parts, so the stricter judge marked complete
  answers "partial" for leaving out context the question did not ask. Required parts now come from the key, and
  stages 1 and 2 were rejudged with no new sessions. The harness also named the owner as the author of the payment
  notes, so wcat showed the wrong person and both wcat rows lost the source on k01. The notes now name the
  counterparty or the other party, the store was rebuilt, and wcat-a and wcat-b were rerun on k01, the only question
  of 31 backed by such records.
- **Stage 3 (no-go, then go).** k28's key held one message of three. The mother wrote three messages in one minute
  (who picks the girl up, "you only need to meet them at home", "buy fish and greens on the way"), and the key had
  only the first. The ceiling gave all three and the GPT judge marked it partial for the errand. The key now holds the
  whole burst. k24's source rule rejected the person a document names as the one who wrote the item down; the rule
  now accepts them. k09's question names a person its evidence never mentions; the key was fixed, the question was
  kept, so k09 tests near names weakly. Before that first review, temporal and cancel keys had got their required
  parts and gate-key's calendar context its organizer line (gate-key k13 rerun). After it, only gate-key k28 was
  rerun, and k09, k24 and k28 were rejudged. Later k28 was asked with a date instead of «сегодня» and rerun on every
  row, and gate-none was rerun on the closed network.

The copied stage 2 report ([results/](results/)) still prints "G8 FAIL" and "no-go". It was written before the
re-review, whose verdict is go. At the pilots the judge gate is raw agreement with every disagreement read: 74 of 75
verdicts and 75 of 75 source calls agree in stage 3 (kappa 0.97). The kappa gate of 0.8 applies to the main run.

## How it was scored

- Each answer was judged blind by both judges against the key, with the rule frozen before the data and amended once
  after stage 3 (the document-writer clause, with the affected questions rejudged): right, partial,
  wrong or no data, plus whether the source matches the key's date and person. An update counts only with the latest
  value, amounts must match exactly, dates must match the day.
- Calls come from the agent's transcript and an exec shim that times each read and refuses the 11th. The count per
  call is the larger of the two. Before stage 1 a scripted canary tried every way around the count (builtins,
  absolute paths, loops, pipes, scripts, a launcher that starts another binary) on every row, and every probe was
  counted as the rule says. Known gaps: a read inside a Python heredoc escapes the stop, and a copy of memory read
  later counts once.
- Every session completed, none leaked a key or a generator id, and all rows got the same system prompt apart from
  the skill index.

## What was not measured

- **Rivals at their best.** Mem0 and OpenViking ran once each as an unranked pilot, neither at its best. Memory Bank
  has not run. A ranked run waits for the frozen data.
- **10x and 100x.** 15,000 and 150,000 records with more noise, and the same 31 question types. Not run yet. By the
  owner's ruling the rivals there are Mem0 only, without its fact extraction (not at its best). OpenViking and
  Memory Bank run at 1x only.
- **The behaviour gate.** Stage 3 failed it on two rows and the review cleared both as normal behaviour: wcat-a had
  median 7 memory calls, P90 10 and a session with 5 orientation calls, the ceiling P90 11 and 38% of its calls over
  12,000 characters. Where P90 is over 8, the hard stop changes the result.
- **1x is distorted on purpose.** Every rare kind has a floor of 25 to 60 records, so 60 payments fit in one call of
  any tool.
- **The question bank is short.** 31 keys of the planned 40, with fewer updates, temporal, multi-source and
  aggregation questions than planned.
- **wcat 3.5.0.** It was out before the harness was built. The round stays on 3.4.0, and the UTC finding is for
  3.4.0.
- **Memory at scale.** 1x fits in an agent's context, so 1x says little about how wcat holds up as the archive grows.
- **A result.** 15 questions is a pilot, and these numbers are preliminary. The main run uses all 31.
- **Another agent or model.** Hermes with gpt-5.6-terra only.
- **Repeat runs of the rivals.** The free rows ran stage 3 four times; the rivals ran once.
- **Relative dates.** The data ends 2026-11-14 and sessions ran on the real date. k08 («в прошлом месяце») reads
  against that date. Every row ran under the same clock.
- **Style of key records.** Two data checks fail and are reported, not gated, by the owner's ruling. A classifier
  tells key mails from other mails at AUC 0.88 when mails of one thread can land on both sides of a fold, and 0.48
  when a thread stays together. Against other records that carry an event, key records differ by more than the
  check's limit in length and thread size, and key mails also in hour and weekday (18 key mails, 29 key
  messages).
- **The real owner's data.** The archive is synthetic. Real chats are messier.
- **Build time on other machines.** Each final store's build was timed once, on this one machine.
