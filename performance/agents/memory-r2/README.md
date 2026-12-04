# Memory round 2: an agent with wcat in a normal setup, 31 questions at 1x

## Final v2 comparison (2026-12-04)

**Why.** The audits of 2026-12-04 found that the set-2 headline reused its held-out set across five tuned wcat
versions, judged wcat and Mem0 on separate sheets and skipped the significance test the round had set. The owner asked
for one clean, honest comparison. The question: does wcat find stated facts in a 10x archive better than Mem0 on
questions nobody tuned wcat on? The decision it feeds: whether a lead over Mem0 can be claimed.

**Result.** On held-out set 3 (13 questions, the pre-set primary test) wcat-b answers about 3.7 more questions within
5 memory calls than mem0-b: 10.3 against 6.7 of 13, with both judges. The difference is **not distinguishable on 13
questions**: the exact McNemar test on the per-question majority gives 5 questions to 1, p = 0.22, and the bar set
before the runs was p < 0.10. Pooled with set 2 (27 questions, a secondary test, because set 2 is no longer clean)
the same test gives 9 to 1, p = 0.02 with both judges. Acc@10 (right within the 10-call stop) is close and not
distinguishable on either set. This section replaces the headlines below as the page's main result.

**Setup.**

- **What was fixed before the runs.** Rows, version, sets, metrics, test and bar were written down and hashed before
  set 3 existed ([final-v2-prereg.txt](results/final-v2-prereg.txt), hashes and times in
  [final-v2-prereg.sha256.txt](results/final-v2-prereg.sha256.txt)). One later revision changed only the harness
  commit and the amendment id, after the setup gates of
  [wcatbench#50](https://github.com/WireCatLabs/wcatbench/pull/50) merged. It came after set 2's joint sheets were
  read and before set 3 was frozen or run.
- **Rows.** wcat-b (wcat with its skill) at 3.10.20, the npm version at the start, chosen before any set-3 result.
  mem0-b: Mem0 storing raw messages without its fact extraction, not Mem0 at its best. Agent Hermes with gpt-5.6-terra
  on the Codex subscription, as in the rest of the round.
- **Set 3.** 13 single-fact questions at 10x, from the same synthetic Russian archive, sharing no event or record
  with the round's 31 keys, the dev set or set 2. A keyword gate dropped every question whose answer record is the top
  BM25 hit for the question's own words (45 of 96 drawn). The writer's check and an independent reviewer dropped keys
  that other records contradict or make ambiguous. All of it went in seeded draw order, so nobody chose questions. The
  plan was 16 questions plus up to 2 with no answer. Only 13 keys passed, and no key without an answer did. Picked and
  written by agents that never saw the fixes to wcat or any earlier result. Frozen before the first session. The
  questions are not published.
- **Set 2.** The existing 16 questions (14 with an answer) and the existing sessions of 3.10.20 and mem0-b. No new
  sessions.
- **Judging.** Run n of wcat-b and run n of mem0-b on one blind sheet per question, both judges (Claude, GPT), fresh
  verdicts for both rows.
- **Harness.** Round config AM-24 in [wcatbench#52](https://github.com/WireCatLabs/wcatbench/pull/52):
  `pick_unseen.py`, `keyword_gate.py` and `final_v2.py`, which computes the tables and tests below. Setup gates G11
  passed for both rows (every set-3 answer value is in each store). 78 sessions on set 3, all valid, none over the
  stop.

Right with source within 5 memory calls (Pass@5, big-output form) and right with source within the stop (Acc@10).
Questions with an answer only. Mean (min-max) over 3 runs.

| Set | Judge | Pass@5 wcat-b | Pass@5 mem0-b | Acc@10 wcat-b | Acc@10 mem0-b |
|---|---|---|---|---|---|
| set 3 (13) | Claude | 10.3 (10-11) | 6.7 (6-7) | 11.0 (11-11) | 9.7 (9-10) |
| set 3 (13) | GPT | 10.3 (10-11) | 6.7 (6-7) | 11.0 (11-11) | 9.3 (8-10) |
| set 2 (14) | Claude | 10.7 (10-11) | 8.7 (8-9) | 11.0 (11-11) | 11.3 (11-12) |
| set 2 (14) | GPT | 10.7 (10-11) | 8.3 (8-9) | 11.0 (11-11) | 11.0 (10-12) |

On set 2's 2 questions with no answer, a right "not found" within 5 calls: wcat-b 1.7, mem0-b 1.0. Within the stop
both get 2 of 2.

Exact McNemar test, wcat-b against mem0-b, Pass@5 with source. "5 to 1" means 5 questions only wcat-b passed and 1
only mem0-b passed. Majority: a question counts as passed when 2 or 3 runs pass it.

| Test | Questions | Claude | GPT | Verdict at p < 0.10 |
|---|---|---|---|---|
| set 3, majority (primary) | 13 | 5 to 1, p = 0.22 | 5 to 1, p = 0.22 | not distinguishable |
| set 3, run 1 / 2 / 3 | 13 | p = 0.38 / 0.13 / 0.13 | p = 0.38 / 0.13 / 0.13 | not distinguishable |
| set 2, majority | 14 | 4 to 0, p = 0.13 | 4 to 0, p = 0.13 | not distinguishable |
| set 2 + 3, majority | 27 | 9 to 1, p = 0.02 | 9 to 1, p = 0.02 | wcat-b ahead (secondary) |
| set 2 + 3, run 1 / 2 / 3 | 27 | p = 0.23 / 0.07 / 0.07 | p = 0.23 / 0.04 / 0.07 | mixed |
| Acc@10, set 3 majority | 13 | 2 to 1, p = 1.0 | 2 to 1, p = 1.0 | not distinguishable |
| Acc@10, set 2 + 3 majority | 27 | 4 to 2, p = 0.69 | 4 to 2, p = 0.69 | not distinguishable |

Every number, per run and judge: [final-v2-tables.json](results/final-v2-tables.json).

**What it shows.** wcat-b is ahead in every Pass@5 run of both sets, with both judges. The clean set alone is too small to call the gap: with 13 questions a 5 to 1 split is not enough. The pooled test
passes the bar, but set 2 was seen by five wcat versions, so it cannot carry a claim alone. The gap is about the
number of calls, not about finding the answer at all: within the stop the two rows are close.

**Limits.**

- mem0-b is Mem0 storing raw messages, not Mem0 with its fact extraction.
- Synthetic Russian archive, one task: find one stated fact. See
  [What this corpus can and cannot show](#what-this-corpus-can-and-cannot-show).
- wcat's search and skill were tuned during the round on the 31 questions and the dev set from this generator. Set 3
  guards against tuning to its questions, not against tuning to how this generator writes facts.
- 13 questions, not the planned 16, and none without an answer. Many drawn facts failed because recurring notices in
  the archive repeat with other values.
- The scoring rules in [Scoring rules that cost rivals more than wcat](#scoring-rules-that-cost-rivals-more-than-wcat)
  still apply. Pass@5 counts the whole session's calls and charges characters, which costs mem0-b's long outputs more.
- The keyword gate is a BM25 check on the question's own words. Questions that share rarer words with their answer
  can still pass it.

**Key k20 rejudged.** k20 is now answerable: the archive holds a separate serve session for group Sever at 700 ₽ per
person (record 71dae6a21c). The three 1x joint runs were judged again on k20 under the new key. Rows that found it
(mem0-b in run 1, supermemory-a in all 3, the ceiling in 2, hindsight-b in 1 without a source) are now right. Rows that said "not
found" (wcat-a, wcat-b, the controls and the rest) are now scored no data. Most finders used more than 5 calls, so
at Pass@5 only supermemory-a gains, in run 3. wcat-b loses its k20 pass in 2 of 3 runs and wcat-a in 3 of 3. The 1x
tables below are not recomputed: each row moves by at most 1 per run. Per row and run:
[final-v2-k20.json](results/final-v2-k20.json). Mem0's 1x store misses 2 of 1,498 records (the evidence of k27 and
k29), found by the new store gate. This does not touch 10x.

**Zep, wired the way Zep tells agents to read memory (pilot only).** zep-a, which gave the agent Zep's admin CLI, stays
withdrawn. zep-b gives the agent the five read tools of Zep's Context MCP server (`search_graph`, `get_user_summary`,
`get_node_neighbors`, `get_subgraph`, `list_episodes`) and Zep's own zep-context skill. The server itself signs a
person in through an identity provider, so a thin read-only CLI calls the same API with the zep-cloud SDK
([wcatbench#51](https://github.com/WireCatLabs/wcatbench/pull/51), AM-23). It reads the 1x store built on 2026-12-03:
a 10x store needs about 67,000 credits and the free plan has 10,000 a month. Pilot at 1x, 2 sessions (k02, k08), after
three earlier pilots that found wrapper faults (a tool the agent could not use, a `--query` flag the CLI refused):

| Session | Claude | GPT | Memory calls |
|---|---|---|---|
| k02 | right with source | right with source | 2 |
| k08 | right with source | right with source | 3 |

Store gate G11: 26 of 26 answer values stored. Pilot checks G12: passed, and an independent reviewer said GO. The
behaviour check G4 fails on output size: a third of the calls printed over 12,000 characters, because Zep's episode
search returns each episode's full text. This is the tool as it ships, so it is reported, not fixed. Two sessions say
the row now works. They do not say how well Zep does. No full run was made.

<!-- numbers: runs/10x/final-v2/set3-joint-run-1 sha256:5f48ce20eca5 -->
<!-- numbers: runs/10x/final-v2/set3-joint-run-2 sha256:5a7570c31777 -->
<!-- numbers: runs/10x/final-v2/set3-joint-run-3 sha256:9c03be6510b2 -->
<!-- numbers: runs/10x/final-v2/set2-joint-run-1 sha256:c1f75df9e761 -->
<!-- numbers: runs/10x/final-v2/set2-joint-run-2 sha256:8a7234518b3e -->
<!-- numbers: runs/10x/final-v2/set2-joint-run-3 sha256:00a8f5bb1f07 -->

**Correction, 2026-12-04.** Three independent audits of the harness, the corpus and the Memory Bank row found that this
page claimed more than the data supports. The changes, each also marked where it applies:

- **The held-out headline is replaced.** The old one said wcat leads Mem0 by about 3 of 16. It quoted the best of
  several wcat versions run on the same set, compared rows judged on separate sheets, and skipped the significance
  test that the round set before it started. The corrected headline is below. The old one is kept under it, marked
  withdrawn.
- **memory-bank-b is withdrawn from the score tables.** It failed the build check: 0 of 31 answer values were stored
  in the bank. Memory Bank is built for coding repositories, not for recall from a chat and mail archive. Every point
  the row scored was a correct "not found" on the 5 questions that have no answer, which the no-memory control also
  gets. The fair test of Memory Bank is the November trial on its own task:
  [agent-memory-trials](../agent-memory-trials/README.md), 78 of 78 known checks applied.
- **zep-a is withdrawn from the score tables.** It measured how an agent learns zepctl, Zep's admin CLI, under the
  10-call stop, not Zep's memory. The stop refused a read in 89 of 93 sessions. zepctl refused its own default search
  with an error 162 times in 60 sessions.
- **Hindsight's cut recalls had another cause.** The agent passed a 60 s timeout itself in each cut call. Hermes did
  not impose it. Its row is affected and likely understated.
- **Key k20 is wrong.** The archive holds an answer that the key says does not exist. Details and the affected rows
  under the [1x joint table](#update-2026-12-03-wcat-31011-and-every-rival-on-one-sheet). A rejudge is pending.
- **New sections:** [What this corpus can and cannot show](#what-this-corpus-can-and-cannot-show) and
  [Scoring rules that cost rivals more than wcat](#scoring-rules-that-cost-rivals-more-than-wcat).

**Headline, 2026-12-04 (corrected).** On held-out set 2 at 10x, every wcat version run after the fixes (3.10.15,
3.10.16, 3.10.17, 3.10.18 and 3.10.20) answers about 2 more questions of 16 than mem0-b within 5 memory calls. Pass@5
with source is 11.7 to 13.0 against 9.7 (Claude) and 11.3 to 12.7 against 10.0 (GPT): a gap of 2.0 to 3.3 and 1.3 to
2.7. The gap is not yet shown to be significant. The exact McNemar test that the round set in advance, run on the 16
paired questions, gives p = 0.22 or more for every version, judge and run, and the bar is p < 0.10. So the two rows are
not distinguishable on 16 questions. Acc@10 is level. At 1x (8 questions) the gap is 0 to about 1, with p = 0.5 or more. Read it
with four limits:

- mem0-b is Mem0 storing raw messages without its fact extraction, not Mem0 at its best.
- wcat and mem0-b were judged on separate sheets, not on one joint sheet per question.
- Five wcat versions ran on the same set in turn, each after the last one's totals were known. So set 2 is no longer
  clean held-out data. The 3.10.19 retest failed and is not reported.
- The questions come from the same generator as the round's own, see
  [What this corpus can and cannot show](#what-this-corpus-can-and-cannot-show).

Details: [Held-out set 2](#held-out-set-2-2026-12-04).

**Headline, 2026-12-04 (withdrawn, see the correction above).** On held-out set 2, written apart and frozen before any fix, wcat 3.10.18 leads Mem0 at 10x
by about 3 questions of 16: Pass@5 with source 13.0 against 9.7 (Claude) and 12.7 against 10.0 (GPT), and its worst
run is above Mem0's best. Acc@10 is level. At 1x wcat is ahead by about 1 question of 8, with overlapping ranges.
Details: [Held-out set 2](#held-out-set-2-2026-12-04). This replaces the 2026-12-03 headline below, which was measured
on wcat 3.10.11 and on questions that later became the open dev set.

**Headline, 2026-12-03 (superseded, see above).** On the round's own 31 questions wcat leads every rival at both sizes, but its search and
skill were fixed during the round on misses from those same questions. On 8 questions per size that wcat was never
tuned on, Mem0 is ahead by about one question per run: 5.3 against 4.3 of 8 at 1x, 5.3 against 4.0 at 10x (Claude's
verdicts, 3 runs). That difference is not significant (5 questions to 1, sign test p ≈ 0.22). Details:
[Unseen questions](#unseen-questions-2026-12-03).

Run 2026-11-30 to 2026-12-01 at 1x (1,500 synthetic records). This page holds the full 1x result: all 31 questions,
3 runs, 7 rows (651 sessions). wcat with and without its skill, the raw export as the ceiling, two controls, and Mem0
and OpenViking as unranked pilots that are not at their best. The pilot stages before it (2, then 5, then 15
questions) are summarised at the end. The [update of 2026-12-03](#update-2026-12-03-wcat-31011-and-every-rival-on-one-sheet)
re-measures wcat at 3.10.11 at 1x and 10x and puts every finished rival on the same sheets; its numbers replace the
first run's. 100x has not run yet.

- Harness: [wcatbench](https://github.com/WireCatLabs/wcatbench), round `memory-r2`. The harness is
  [wcatbench#24](https://github.com/WireCatLabs/wcatbench/pull/24), the data generator and its checks
  [wcatbench#25](https://github.com/WireCatLabs/wcatbench/pull/25), and the fixes made between the stages, with the
  round config and its amendments, [wcatbench#26](https://github.com/WireCatLabs/wcatbench/pull/26). The closed
  network for agent sessions, the key picker fixes and the rival rows are
  [wcatbench#27](https://github.com/WireCatLabs/wcatbench/pull/27), the repeat option
  [wcatbench#28](https://github.com/WireCatLabs/wcatbench/pull/28).
- The full run: the tables over the 3 runs ([results/full31-tables.md](results/full31-tables.md)), each run's report
  and score tables, the 31 questions ([results/full31-questions.json](results/full31-questions.json)) and one row per
  session with both judges' verdicts and the counted calls
  ([results/full31-sessions.csv](results/full31-sessions.csv)). The pilot stages' reports and tables are kept beside
  them. All in [results/](results/), copied by [collect.py](collect.py).
- The Russian post on this round: [post.ru.md](post.ru.md).

## What this corpus can and cannot show

Added 2026-12-04 after an audit of the synthetic data. Every number on this page holds for one narrow task: find one
stated fact in a small synthetic archive. It does not show that wcat or any rival works on a real archive.

- **One task.** Each answer is one explicit sentence in one record. No answer needs the messages around it, a reply
  to a question or a pronoun. That favours search that matches single messages, and grep.
- **Small.** 1,500 records (708 messages) at 1x and 15,000 (8,598 messages) at 10x, over three years. A real archive
  holds far more. 1x fits in an agent's context.
- **A chat mix unlike a real archive.** In the owner's real archive (totals only) about 94 % of chat messages are in
  large groups and channels, about 5 % in one-to-one chats and about 1 % in small groups. The corpus has about 33 %,
  7 % and 60 %. So the noise here is many fact-dense work chats, not a large irrelevant feed. The owner of the
  archive almost never writes in his own small groups.
- **One Telegram account and one mailbox.** A read across several accounts is not tested.
- **Other sources go in as Telegram or notes.** WhatsApp and MAX chats go into wcat as Telegram chats. Calendar
  events, calls, payments and tasks go in as notes. Their own sync paths never run. No question is answered from
  WhatsApp.
- **10x is a different archive, not 1x scaled up.** It has its own records and its own 31 questions, and only
  messages and mail grew. A change from 1x to 10x is not a scale effect.
- **Held-out sets come from the same generator.** They guard against tuning to the questions, not against tuning to
  how this generator writes facts and traps.

## Scoring rules that cost rivals more than wcat

Added 2026-12-04 after an audit of the harness. These rules hold for every row, but they cost verbose rivals more than
wcat, whose output was trimmed during the round. So the big-output Pass@5 gaps between wcat and the rivals likely
overstate wcat's lead.

- **Pass@5 counts the whole session's calls.** A session passes only if its total count is 5 or less. A session that
  saw the answer at call 2 and then made 4 checking calls fails. This is not pass@k in the usual sense of k
  independent tries.
- **Refused calls are charged.** A command the read-only relay refused counts as a memory call (zep-a 54 times,
  basic-memory-b 23 times), while the stop's own refusal counts 0. Some refused commands were reads.
- **The big-output form counts characters, not what the model saw.** Hermes passes the model at most 50,000
  characters, but the count takes the whole output. JSON that escapes each Cyrillic letter as 6 characters counts 6
  times (basic-memory-b).
- **Hermes' own system prompt pushes more and longer calls.** It tells the agent to retry with a broader query, batch
  independent searches and never shorten output. The task prompt itself has no procedure. Calls over 12,000
  characters in 93 sessions: wcat-b 1, mem0-b 156, supermemory-a 285, basic-memory-b 367.
- **Questions with no answer give a floor.** 5 of 31 have no answer, and "not found" is right there. A row that
  cannot search at all scores 5.

## Held-out set 2 (2026-12-04)

**Why.** The first unseen questions (the section below) showed Mem0 ahead of wcat 3.10.11 by about one question. wcat's
search was then fixed on their misses, so those questions can no longer test wcat fairly. They became the dev set,
open to whoever fixes wcat. The owner asked whether the fixes help on questions nobody fixed against. The decision it
feeds: whether wcat's lead over Mem0 can be claimed on questions wcat was not tuned on.

**Setup.**

- **Held-out set 2.** 8 questions at 1x and 16 at 10x, from the same synthetic Russian archives. Written apart and
  frozen before any fix. The people who fixed wcat never read it. The questions and keys are not published.
- **Dev set.** The 8 questions per size of the first unseen draw, 16 in all. They are open to fixers, so its numbers
  favour wcat.
- **Rows.** wcat-b (wcat with its skill) at 3.10.15, 3.10.16, 3.10.17 and 3.10.18, against mem0-b (Mem0 storing raw
  messages, not its best). Added 2026-12-04: 3.10.20 too. The 3.10.19 retest failed and has no result. Agent: Hermes with gpt-5.6-terra on the Codex subscription, as in the rest of the round.
  Judges: Claude and GPT, blind, as in the rest of the round.
- **Runs.** On set 2, 3 runs per version and size for wcat-b, and 3 runs for mem0-b. On the dev set, 1 run per version
  and size for wcat-b, against mem0-b's 3. mem0-b's numbers are the same runs in every table. Each row was judged on
  its own sheets, not on one joint sheet with the other row.
- **Harness.** Round config AM-21 in wcatbench.
  [wcatbench#47](https://github.com/WireCatLabs/wcatbench/pull/47) points set 2 at the final reviewed set. An earlier
  draw ran once at 1x and is superseded: none of its results are used here.
  [wcatbench#48](https://github.com/WireCatLabs/wcatbench/pull/48) gives mem0-b 3 runs on set 2. It also makes the
  drift check on the agent's mix of commands (G10) a note in the report instead of a stop, because a new wcat version is
  meant to change that mix. Tool errors (G9) still stop a run.
- **The fixes between versions.** Each is measured on its own page:
  [ranking-faults](../../search/ranking-faults/README.md) (three ranking faults in `search all`),
  [merge-sources](../../search/merge-sources/README.md) (how `search all` merges its sources),
  [people-across-sources](../../memory/people-across-sources/README.md) (one person in Telegram and in mail),
  [remaining-dev-losses](../../search/remaining-dev-losses/README.md) (the dev questions 3.10.17 still lost at 10x)
  and [full-name-query](../../search/full-name-query/README.md) (a full name in the query, on 3.10.18).

Right with source within 5 memory calls (Pass@5, big-output form) and right with source within the stop (Acc@10).
Set 2 is out of 8 at 1x and out of 16 at 10x. The dev set is out of 8 at each size. Mean (min–max) over 3 runs, a
single number for 1 run.

wcat 3.10.15 (2026-12-03):

| Set | Size | Judge | Pass@5 wcat-b | Pass@5 mem0-b | Acc@10 wcat-b | Acc@10 mem0-b |
|---|---|---|---|---|---|---|
| set 2 | 1x (8) | Claude | 6.0 (6–6) | 6.0 (5–7) | 6.3 (6–7) | 7.0 (7–7) |
| set 2 | 1x (8) | GPT | 6.0 (6–6) | 5.7 (5–6) | 6.3 (6–7) | 6.7 (6–7) |
| set 2 | 10x (16) | Claude | 12.0 (11–13) | 9.7 (9–10) | 13.3 (13–14) | 13.3 (13–14) |
| set 2 | 10x (16) | GPT | 12.3 (12–13) | 10.0 (9–11) | 13.7 (13–14) | 14.0 (14–14) |
| dev | 1x (8) | Claude | 5 | 5.3 (5–6) | 6 | 6.3 (5–7) |
| dev | 1x (8) | GPT | 5 | 5.0 (4–6) | 6 | 6.0 (5–7) |
| dev | 10x (8) | Claude | 5 | 5.3 (4–6) | 5 | 6.0 (6–6) |
| dev | 10x (8) | GPT | 5 | 5.7 (4–7) | 5 | 6.3 (6–7) |

wcat 3.10.16 (2026-12-03):

| Set | Size | Judge | Pass@5 wcat-b | Pass@5 mem0-b | Acc@10 wcat-b | Acc@10 mem0-b |
|---|---|---|---|---|---|---|
| set 2 | 1x (8) | Claude | 6.3 (5–7) | 6.0 (5–7) | 6.3 (5–7) | 7.0 (7–7) |
| set 2 | 1x (8) | GPT | 6.3 (5–7) | 5.7 (5–6) | 6.3 (5–7) | 6.7 (6–7) |
| set 2 | 10x (16) | Claude | 11.7 (10–13) | 9.7 (9–10) | 13.7 (13–14) | 13.3 (13–14) |
| set 2 | 10x (16) | GPT | 11.3 (10–13) | 10.0 (9–11) | 13.3 (13–14) | 14.0 (14–14) |
| dev | 1x (8) | Claude | 6 | 5.3 (5–6) | 6 | 6.3 (5–7) |
| dev | 1x (8) | GPT | 6 | 5.0 (4–6) | 6 | 6.0 (5–7) |
| dev | 10x (8) | Claude | 5 | 5.3 (4–6) | 5 | 6.0 (6–6) |
| dev | 10x (8) | GPT | 5 | 5.7 (4–7) | 5 | 6.3 (6–7) |

wcat 3.10.17 (2026-12-03):

| Set | Size | Judge | Pass@5 wcat-b | Pass@5 mem0-b | Acc@10 wcat-b | Acc@10 mem0-b |
|---|---|---|---|---|---|---|
| set 2 | 1x (8) | Claude | 7.0 (6–8) | 6.0 (5–7) | 7.0 (6–8) | 7.0 (7–7) |
| set 2 | 1x (8) | GPT | 7.0 (6–8) | 5.7 (5–6) | 7.0 (6–8) | 6.7 (6–7) |
| set 2 | 10x (16) | Claude | 12.0 (11–13) | 9.7 (9–10) | 12.7 (12–13) | 13.3 (13–14) |
| set 2 | 10x (16) | GPT | 12.0 (11–13) | 10.0 (9–11) | 12.7 (12–13) | 14.0 (14–14) |
| dev | 1x (8) | Claude | 8 | 5.3 (5–6) | 8 | 6.3 (5–7) |
| dev | 1x (8) | GPT | 8 | 5.0 (4–6) | 8 | 6.0 (5–7) |
| dev | 10x (8) | Claude | 5 | 5.3 (4–6) | 5 | 6.0 (6–6) |
| dev | 10x (8) | GPT | 5 | 5.7 (4–7) | 5 | 6.3 (6–7) |

wcat 3.10.18 (2026-12-04):

| Set | Size | Judge | Pass@5 wcat-b | Pass@5 mem0-b | Acc@10 wcat-b | Acc@10 mem0-b |
|---|---|---|---|---|---|---|
| set 2 | 1x (8) | Claude | 7.0 (6–8) | 6.0 (5–7) | 7.0 (6–8) | 7.0 (7–7) |
| set 2 | 1x (8) | GPT | 6.7 (6–8) | 5.7 (5–6) | 6.7 (6–8) | 6.7 (6–7) |
| set 2 | 10x (16) | Claude | 13.0 (13–13) | 9.7 (9–10) | 13.7 (13–14) | 13.3 (13–14) |
| set 2 | 10x (16) | GPT | 12.7 (12–13) | 10.0 (9–11) | 13.3 (13–14) | 14.0 (14–14) |
| dev | 1x (8) | Claude | 7 | 5.3 (5–6) | 7 | 6.3 (5–7) |
| dev | 1x (8) | GPT | 8 | 5.0 (4–6) | 8 | 6.0 (5–7) |
| dev | 10x (8) | Claude | 7 | 5.3 (4–6) | 7 | 6.0 (6–6) |
| dev | 10x (8) | GPT | 7 | 5.7 (4–7) | 7 | 6.3 (6–7) |

wcat 3.10.20 (2026-12-04):

| Set | Size | Judge | Pass@5 wcat-b | Pass@5 mem0-b | Acc@10 wcat-b | Acc@10 mem0-b |
|---|---|---|---|---|---|---|
| set 2 | 1x (8) | Claude | 6.7 (6–7) | 6.0 (5–7) | 6.7 (6–7) | 7.0 (7–7) |
| set 2 | 1x (8) | GPT | 6.3 (5–7) | 5.7 (5–6) | 6.3 (5–7) | 6.7 (6–7) |
| set 2 | 10x (16) | Claude | 12.3 (11–13) | 9.7 (9–10) | 13.0 (13–13) | 13.3 (13–14) |
| set 2 | 10x (16) | GPT | 12.3 (11–13) | 10.0 (9–11) | 13.0 (13–13) | 14.0 (14–14) |
| dev | 1x (8) | Claude | 7 | 5.3 (5–6) | 7 | 6.3 (5–7) |
| dev | 1x (8) | GPT | 7 | 5.0 (4–6) | 7 | 6.0 (5–7) |
| dev | 10x (8) | Claude | 6 | 5.3 (4–6) | 7 | 6.0 (6–6) |
| dev | 10x (8) | GPT | 7 | 5.7 (4–7) | 8 | 6.3 (6–7) |

**Significance test (added 2026-12-04).** The round's design set one rule before any data: compare two rows on the
same questions with the exact McNemar test on the questions one row gets right and the other wrong, and count a gap
only at p < 0.10 (two-sided). Otherwise it is written "not distinguishable on N questions". It was computed from the
existing per-question verdicts on set 2 (Pass@5 with source, big-output form), wcat run n paired with mem0-b run n.

| Size | wcat version | Claude: questions only wcat got / only mem0-b got, runs 1, 2, 3, smallest p | GPT: the same |
|---|---|---|---|
| 10x (16) | 3.10.15 | 4/1, 4/2, 4/2, p = 0.38 | 4/1, 4/3, 5/2, p = 0.38 |
| 10x (16) | 3.10.16 | 3/1, 4/1, 3/2, p = 0.38 | 3/2, 3/1, 3/2, p = 0.63 |
| 10x (16) | 3.10.17 | 3/2, 4/1, 4/1, p = 0.38 | 3/2, 3/1, 4/1, p = 0.38 |
| 10x (16) | 3.10.18 | 5/2, 3/0, 5/1, p = 0.22 | 5/2, 2/0, 4/1, p = 0.38 |
| 10x (16) | 3.10.20 | 5/2, 4/1, 3/1, p = 0.38 | 5/2, 3/1, 3/1, p = 0.45 |
| 1x (8) | every version | p = 0.5 or more | p = 0.5 or more |

No run of any version reaches p < 0.10, so at both sizes wcat-b and mem0-b are not distinguishable on these questions.
A variant that first takes each question's majority over the 3 runs gives p = 0.06 for 3.10.20 only (5 questions to
0, both judges) and 0.22 or more for the others. 3.10.20 is the fifth version tried on this set, so with any
correction for five tries that is not significant either.

For reference, wcat 3.10.11 on the dev set had Pass@5 4.3 and 4.0 at 1x, 4.0 and 3.3 at 10x (Claude and GPT, 3 runs,
[Unseen questions](#unseen-questions-2026-12-03)).

**What it shows.**

Correction, 2026-12-04: the first bullet below picked the best version and is withdrawn. Across all five versions
the gap at 10x is about 2 of 16 and not significant (see the test above). Set 2 has been used for five versions, so
it is no longer clean held-out data.

- **At 10x wcat 3.10.18 leads Mem0 by about 3 questions of 16 on Pass@5.** 13.0 against 9.7 (Claude) and 12.7
  against 10.0 (GPT). wcat's worst run is above Mem0's best run for both judges. 3.10.15 had a similar lead. 3.10.16's
  ranges overlap with Mem0's.
- **Acc@10 is now level at 10x.** 13.7 against 13.3 (Claude) and 13.3 against 14.0 (GPT). In 3.10.17 Mem0 was ahead
  here (12.7 against 13.3 and 14.0). So wcat's lead is in answering within fewer calls, not in finding more answers in
  the end.
- **At 1x wcat is ahead by about 1 question of 8 on Pass@5,** 7.0 against 6.0 (Claude) and 6.7 against 5.7 (GPT). The
  ranges overlap, so this is not a clear lead. Acc@10 is level.
- **The dev set moved more,** from about 4 of 8 on 3.10.11 to 7 or 8 on 3.10.18. Those questions were open to the
  fixers and ran once per size, so this partly measures fitting, not general gain.
- **This replaces the 2026-12-03 reading** that Mem0 is ahead on unseen questions. That reading was on wcat 3.10.11,
  before the fixes, and on questions that are now the dev set.

Full output: each version's table of totals, as the harness wrote it:
[3.10.15](results/retest-3.10.15-report.md), [3.10.16](results/retest-3.10.16-report.md),
[3.10.17](results/retest-3.10.17-report.md), [3.10.18](results/retest-3.10.18-report.md),
[3.10.20](results/retest-3.10.20-report.md). Copied by
[collect.py](collect.py) (`collect.py retest`).

**Not measured.**

- Hindsight and Graphiti on set 2, so Mem0 is the only rival there. Hindsight ran on the round's 31 questions only
  ([Hindsight](#hindsight-on-the-rounds-31-questions-2026-12-04)), Graphiti's store is still building.
- wcat before the fixes (3.10.11) on set 2. So set 2 cannot show how much of the lead the fixes made. wcat may have
  led there before them too.
- The dev set with more than 1 run per version for wcat.
- Real data. Only the synthetic archive was used.
- Another agent model. Hermes with gpt-5.6-terra only.
- Both rows on one joint sheet. wcat-b and mem0-b were judged on their own sheets.

## Hindsight on the round's 31 questions (2026-12-04)

**Why.** The owner asked why the round compared so few memory tools. Hindsight is one of the tools people use for agent
memory, and its store was still building when the other rivals were judged, so it was missing from the
[joint table](#update-2026-12-03-wcat-31011-and-every-rival-on-one-sheet). The question: where does Hindsight, set up
as its own docs say, land next to wcat and Mem0 on the same questions and the same sheets? The decision it feeds is
which rivals the public comparison names, and which claims hold for them.

**Setup.**

- **Tool.** Hindsight 1.3.0, self-hosted on this machine, one memory bank, the archive retained as the same
  conversation units the other rivals got. Following its multilingual docs: embeddings BAAI/bge-m3, reranker
  BAAI/bge-reranker-v2-m3 (local, on CPU, bucket batching on), the keyword index in PostgreSQL's Russian dictionary,
  and its LLM through its own `openai-codex` provider (gpt-5.6-luna) on the Codex subscription. Extraction and
  observations stay at their defaults. Row `hindsight-b`: the agent gets Hindsight's own skill and its CLI through
  the read-only relay.
- **Agent and judges.** As in the rest of the round: Hermes with gpt-5.6-terra, the 3-line prompt, Europe/Moscow, a
  closed network, the stop at 10 memory calls. Claude and GPT judges, blind.
- **Runs.** 3 runs of the 31 questions at 1x, one session at a time, 2026-12-03 13:41 to 2026-12-04 05:49 UTC.
- **Judging.** Every 1x row on one blind sheet per question with the wcat 3.10.11 runs, run n with run n, with the
  mask that hides every rival's name (tag `mask2h`). The judge, its prompt and the scoring code are the ones the
  published joint table used. The table above that one is on sheets `joint-all2`, which had no Hindsight row. On the
  new sheets every other row's cell moved by at most 0.4 (Claude) and 1.3 (GPT, one Acc@10 cell), and by at most 0.7
  on Pass@5. The rows above keep their `joint-all2` numbers.
- **Recall time.** On this CPU one recall took 50 to 116 s in run 0 (median 60 s) and 35 to 72 s in runs 1 and 2
  (median 44 to 45 s). The Hindsight CLI gives up after 120 s. Hermes gives a terminal command 60 s unless the agent
  asks for more, so in run 0 it cut 10 recalls, one in each of 10 sessions, and the agent saw no result for them. That
  costs Hindsight calls and time, so run 0 likely understates it. Correction, 2026-12-04: Hermes did not impose the
  60 s. The agent passed a timeout of 60 s itself in every cut call, and Hindsight's skill does not suggest one. An
  audit counted 11 cut recalls in 62 sessions across the runs. Each counts as a memory call with no result.
- **Set aside.** An earlier run 2 ran while another heavy job used the CPU. 8 of its 31 sessions had a recall cut by
  the CLI's 120 s timeout. It measured the machine, not Hindsight, so it was run again from scratch and is not in
  these numbers.
- **Two sessions from the pilot.** Run 0's k02 and k08 are the pilot's sessions of 2026-12-03, made before the relay
  refused Hindsight's `reflect --schema` path and short flag clusters
  ([wcatbench#44](https://github.com/WireCatLabs/wcatbench/pull/44)). Their relay logs and transcripts were checked
  against the current relay rules: no `reflect`, no refused flag, no host path. They were kept.
- **Harness.** [wcatbench#39](https://github.com/WireCatLabs/wcatbench/pull/39) (the row, AM-11),
  [#44](https://github.com/WireCatLabs/wcatbench/pull/44) (relay and mask) and
  [#49](https://github.com/WireCatLabs/wcatbench/pull/49) (a session killed by a pause runs again).

**Results.** Out of 31, right with source, mean (min–max) over 3 runs, all on the `mask2h` sheets. Pass@5 is the
big-output form, the round's headline.

| Row | Pass@5, Claude | Pass@5, GPT | Acc@10, Claude | Acc@10, GPT | Seconds per question |
|---|---|---|---|---|---:|
| wcat-b (3.10.11) | 24.7 (23–26) | 24.7 (23–26) | 30.0 (29–31) | 29.7 (29–31) | 40 |
| mem0-b, unranked | 16.3 (15–17) | 16.3 (15–17) | 27.7 (26–29) | 27.7 (26–29) | 41 |
| hindsight-b, unranked | 12.7 (11–15) | 12.7 (11–15) | 23.0 (21–24) | 23.3 (21–25) | 136 |

**What it shows.**

Correction, 2026-12-04: the row below is affected by the cut recalls (a 60 s timeout the agent chose, on a shared
CPU) and likely understates Hindsight. Read it as unranked.

- **Hindsight is behind wcat and Mem0 on the headline** by about 12 and 4 questions of 31. Both judges agree.
- **Its long outputs cost it most.** In the plain form, where a long output counts as one call, Hindsight has 20.3
  (Claude) and 20.7 (GPT), close to Mem0's 22.0. Half or more of its calls in each run printed over 12,000 characters.
  Within 2 calls (plain form) it gets 13.7, above Mem0's 11.3. Interpretation: its first recall often finds the
  answer, but in an output too long to count as one call.
- **It finds less in the end.** Acc@10 is 23.0 against Mem0's 27.7 and wcat's 30.0.
- **It is slow on a CPU.** 136 s per question against about 40 s for wcat and Mem0, most of it waiting for recall.

The run gates flag two things, named here: in each run some sessions' relay logs do not match their counted calls
(G1, mostly sessions with a cut recall), and the agent printed many long outputs and once used 5 or 6 orientation
calls (G4). Interpretation: both come from the slow recall and Hindsight's long recall output, not from the harness.

**Not measured.**

- Hindsight at 10x and on held-out set 2. Only the 31 questions at 1x ran.
- Hindsight on a GPU, or with its reranker off. Recall time and the cut recalls depend on this machine.
- Hermes with a longer terminal timeout. The agent chose the timeout itself in each call.
- Hindsight's own agent integration (its MCP server or Hermes plugin) instead of its CLI.
- Real data. Only the synthetic archive was used.

Full output: the joint table of every 1x row on the `mask2h` sheets
([results/joint-3111-1x-mask2h-tables.md](results/joint-3111-1x-mask2h-tables.md)) and each Hindsight run's report
([run 1](results/rivals-hindsight-1x-run-1-report.md), [run 2](results/rivals-hindsight-1x-run-2-report.md),
[run 3](results/rivals-hindsight-1x-run-3-report.md)). Copied by [collect.py](collect.py) (`collect.py hindsight`).

## Unseen questions (2026-12-03)

**Correction, 2026-12-04.** These questions are now the dev set: wcat's later fixes were tested on them, so the line
below that says they stay held out no longer holds. Held-out set 2 replaced them as the unseen test, see
[Held-out set 2](#held-out-set-2-2026-12-04). Their result below is kept as measured on wcat 3.10.11.

**Why.** wcat's search and skill were fixed during this round on misses from the round's own 31 questions
([cli-core #3606](https://github.com/WireCatLabs/cli-core/pull/3606),
[wirecat #993](https://github.com/WireCatLabs/wirecat/pull/993)), so the round's tables favour wcat. The owner asked how
wcat does on questions it was never tuned on. The decision it feeds: whether the round's wcat lead can be claimed.

**Setup.** 8 new questions per size, drawn from the same synthetic archives by the same seeded key picker (round
config AM-20). None shares an event, an evidence record or a trap with the 31 questions, and no evidence record of
theirs was in the top 10 of any query the agents ran in this round (225 queries at 1x, 387 at 10x, replayed). Three
independent reviews checked the keys before any session: at 10x four questions were reworded by hand and one was
drawn again. wcat-b (wcat 3.10.11 with its skill) and mem0-b (Mem0 storing raw messages, as in the round) answered
them 3 times per size in the same harness, judged blind by the same two judges: 96 sessions. The questions and keys
are not published. They stay held out: no change to wcat may be chosen or tested on them.

Right with source within 5 memory calls, big-output form, out of 8, mean (min–max) over 3 runs:

| Size | Row | Claude | GPT | Acc@10 with source, Claude | Memory calls, median | Seconds per question |
|---|---|---|---|---|---:|---:|
| 1x | wcat-b | 4.3 (4–5) | 4.0 (3–5) | 4.7 (4–5) | 1.5 | 27 |
| 1x | mem0-b | 5.3 (5–6) | 5.0 (4–6) | 6.3 (5–7) | 2 | 24 |
| 10x | wcat-b | 4.0 (4–4) | 3.3 (3–4) | 5.0 (5–5) | 1.5 | 32 |
| 10x | mem0-b | 5.3 (4–6) | 5.7 (4–7) | 6.0 (6–6) | 2.5 | 26 |

Memory calls are counted in the big-output form. Seconds are the median per run, averaged over the 3 runs. In the
first 10x run a review found two GPT source calls that go against the judges' written rule, one for each row;
corrected, that run's GPT cell is 4 against 6 instead of 3 against 7. The table shows the verdicts as given.

**Why wcat-b lost.** Its 23 lost sessions (Claude) come from 8 question cells, most lost in all 3 runs, so count by
question:

- **The output hid the source (2 questions).** The compact search line prints a calendar event, a call or a task as
  `note` with no person, so the agent could not name who it came from. This alone is the whole 1x gap.
- **Search missed the record (3 questions).** The record that holds the answer never came back, in any run.
- **The agent's reasoning (1 question):** on a question with no answer, it gave a look-alike record as the answer.
  mem0-b did the same.
- **Mixed (2 questions):** right but over 5 calls, partly because `wcat show` cuts a long document at about 3,000
  characters and the agent read it again.
- **The harness: none.** No lost session comes from the session time zone or a date.

mem0-b lost mainly on the agent's reasoning about records it had already found.

**What it shows.** On questions wcat was not tuned on, wcat-b did not keep its round lead: Mem0 is ahead by about one
question per run at both sizes. With 8 questions per size the difference is not significant, so it does not show that
Mem0 is better. Interpretation: part of the round's wcat lead likely came from fixes fitted to the round's own
questions. The losses point to two output changes (the person on calendar, call and task lines; a longer `show`),
which must be checked on other questions first.

**Not measured.** Other rivals on these questions; more than 8 questions per size; update, cancel, temporal and
multisource questions at 1x (the exclusion rule left no candidates of those types there). The draw also favours
records the round's searches rarely returned, which may be harder for any tool.

Full output: one row per session with both judges' verdicts and the counted calls
([results/unseen-sessions.csv](results/unseen-sessions.csv)), and each run's report: 1x
[run 1](results/unseen-1x-run-1-report.md), [run 2](results/unseen-1x-run-2-report.md),
[run 3](results/unseen-1x-run-3-report.md); 10x [run 1](results/unseen-10x-run-1-report.md),
[run 2](results/unseen-10x-run-2-report.md), [run 3](results/unseen-10x-run-3-report.md). Copied by
[collect.py](collect.py). The picker and AM-20 land in wcatbench with the Hindsight row.

## Update 2026-12-03: wcat 3.10.11 and every rival on one sheet

**Why.** wcat 3.10.11 changed search: a message now matches on its chat title, sender and local date, and an excerpt
starts where it matched. The owner also asked why the round compared so few memory tools. So wcat-a and wcat-b ran
again at 1x and 10x (31 questions × 3 runs per size), and every finished rival was judged with them on one blind sheet
per question. The decision it feeds: which wcat-against-rivals claims hold, and whether Mem0's lead at 10x on wcat
3.10.8 still stands. How each rival was set up and why it scored as it did: [rivals.md](rivals.md).

**Setup.** As in the first run, with these changes, each named in the round config:

- AM-9: sessions run in Europe/Moscow instead of UTC; the big-output form (a call over 12,000 characters counts as
  several) is the headline; reads of the agent's scratch files count as memory calls.
- AM-10: fixes to the 10x answer keys.
- AM-11, AM-12, AM-14 to AM-16, AM-18 and AM-19: the rival rows. AM-12 also counts `--version`, `-V` and a tool's
  `instructions` as orientation.
- AM-13: wcat pinned at 3.10.11 (tg-cli 0.144.2, mail-cli 0.43.2), on a copy of the earlier store embedded again the
  way a user upgrades it; a Hermes skill page no longer adds output pages in the big-output form (it still counts as
  orientation). This rule changes counts only for wcat-a and gate-none.

Only wcat-a and wcat-b got new sessions. ceiling, gate-key and gate-none reuse their sessions of 2026-12-02; the rival
rows reuse their own sessions, run 2026-12-02 and 2026-12-03. Every row was judged again on one blind sheet per
question with the 3.10.11 runs, run n with run n, and every session (1,116 at 1x, 558 at 10x) was counted again from
its transcript with one rule. These joint-sheet numbers replace each family's own numbers, including the ones in the
copied rival reports. Re-judging changed some reused verdicts against the 3.10.11 runs' own sheets: 4, 1 and 2 in runs
1–3 at 1x, and 0, 4 and 7 at 10x. Harness: [wcatbench#41](https://github.com/WireCatLabs/wcatbench/pull/41),
[#42](https://github.com/WireCatLabs/wcatbench/pull/42) and [#43](https://github.com/WireCatLabs/wcatbench/pull/43).

**In short.** Claude's verdicts, 3 runs, Pass@5 in the big-output form unless named. The rivals are unranked pilots.

- **On the round's own questions, wcat leads at both sizes** (on unseen questions it does not, see above). At 1x
  wcat-b 24.7 and wcat-a 24.0, against mem0-b 16.3 and mempalace-b 12.7. At 10x wcat-b 23.0, wcat-a 21.0,
  mem0-b 14.3. (Correction, 2026-12-04: on held-out set 2 wcat 3.10.18 does lead Mem0, see
  [Held-out set 2](#held-out-set-2-2026-12-04). Corrected again the same day: the gap there is about 2 of 16 and not
  significant.)
- **At 10x, wcat 3.10.11 pulls ahead of Mem0.** On wcat 3.10.8, wcat-b and mem0-b were level on the headline at 10x
  (14.0 against 14.3), with Mem0 ahead in the plain form (17.0 against 14.3) and at Acc@10 (23.7 against 19.0). On
  3.10.11 wcat-b has 23.0. The 14.0 and the 23.0 come from different sheets (3.10.8's and the joint ones). Of the 5
  questions Mem0 won at 10x on 3.10.8, 4 were wcat's search or output, and 1 (k16) was the agent's date arithmetic;
  3.10.11 gets each of them in at least 2 of 3 runs.
- **In the plain form, mem0-b and supermemory-a come close at 1x** (22.0 and 21.0 against wcat-b's 24.7). Their long
  outputs cost them in the big-output form.
- **mem0-b is not Mem0 at its best.** It stores raw messages (`infer=False`). Its fact extraction was tried in two
  20-unit pilots and kept 1 and then 4 memories, against a bar of 15 of 20 units, so it was not built
  ([rivals.md](rivals.md#why-each-scored-as-it-did)).
- **Basic Memory and Zep score almost nothing within 5 calls.** Basic Memory finds answers only late (Acc@10 22.0);
  Zep's agent spends most calls learning its CLI. See [rivals.md](rivals.md). (Correction, 2026-12-04: zep-a is
  withdrawn, it measured an admin CLI, not Zep's memory. Basic Memory is hit hardest by the counting rules in
  [Scoring rules that cost rivals more than wcat](#scoring-rules-that-cost-rivals-more-than-wcat).)

**Both tables favour WireCat.** Its search and its skill were fixed during this round, on misses from the round's own
questions ([cli-core #3606](https://github.com/WireCatLabs/cli-core/pull/3606),
[wirecat #993](https://github.com/WireCatLabs/wirecat/pull/993)). The search change was checked on queries that agents
ran in this round, 225 from the 1x archive and 387 from the 10x archive
([context-fields](../../search/context-fields/README.md)). The rivals were not tuned on these questions. On 8 unseen
questions per size Mem0 is ahead by about one question: [Unseen questions](#unseen-questions-2026-12-03).
Correction, 2026-12-04: that was wcat 3.10.11. On held-out set 2, wcat 3.10.18 leads Mem0 by about 3 of 16 at 10x
and about 1 of 8 at 1x: [Held-out set 2](#held-out-set-2-2026-12-04). Corrected again the same day: across the five
versions the gap is about 2 of 16 at 10x, and at neither size is it significant.

1x, Claude's verdicts, out of 31, right with source, mean (min–max) over 3 runs:

| Row | Pass@5 big-output (headline) | Pass@5 plain | Pass@2 plain | Acc@10 | Seconds per question |
|---|---|---|---|---|---:|
| wcat-b | 24.7 (23–26) | 24.7 (23–26) | 15.0 (14–16) | 30.0 (29–31) | 40 |
| wcat-a | 24.0 (23–25) | 24.0 (23–25) | 14.7 (14–15) | 30.3 (30–31) | 47 |
| mem0-b, unranked | 16.3 (15–17) | 22.0 (21–23) | 11.3 (11–12) | 27.3 (26–29) | 41 |
| mempalace-b, unranked | 12.7 (10–15) | 13.0 (10–15) | 2.0 (1–3) | 26.3 (25–29) | 92 |
| basic-memory-b, unranked | 0.0 (0–0) | 2.0 (2–2) | 0.0 (0–0) | 22.0 (20–24) | 178 |
| openviking-b, unranked | 4.0 (3–5) | 13.0 (10–15) | 1.7 (0–3) | 28.3 (27–30) | 46 |
| hindsight-b, unranked, `mask2h` sheets, cut recalls | 12.7 (11–15) | 20.3 (19–22) | 13.7 (10–18) | 23.0 (21–24) | 136 |
| supermemory-a, unranked | 6.7 (6–8) | 21.0 (19–24) | 6.3 (6–7) | 24.7 (23–27) | 54 |
| ceiling, never ranked | 6.7 (6–7) | 14.7 (13–16) | 3.3 (2–5) | 22.7 (22–23) | 38 |
| gate-key, control | 30.0 (30–30) | 30.0 (30–30) | 29.0 (28–30) | 30.0 (30–30) | 20 |
| gate-none, control | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) | 23 |

**Withdrawn rows (2026-12-04).** Two rows were in this table until 2026-12-04 and are kept here, out of the ranking:

- **memory-bank-b** had Pass@5 big-output 1.3 (0–2), plain 3.0 (2–4), Pass@2 0.3 (0–1), Acc@10 4.7 (4–5), 39 s. It
  failed the build check: 0 of 31 answer values were stored. Memory Bank is built for coding repositories, not for
  recall from a chat and mail archive. Its install keeps facts in the sources and only points at them, and this
  harness then removed the sources. Every point was a correct "not found" on the 5 questions with no answer, as
  gate-none scores with no memory at all. The fair test of Memory Bank on its own task is
  [agent-memory-trials](../agent-memory-trials/README.md): 78 of 78 known checks applied.
- **zep-a** had Pass@5 big-output 0.0, plain 0.0, Pass@2 0.0, Acc@10 10.0 (7–12), 80 s. It measured how an agent
  learns zepctl, Zep's admin CLI, under the 10-call stop, not Zep's memory. Help pages counted toward the stop, which
  refused a read in 89 of 93 sessions. zepctl's search refused its own default with an error 162 times in 60
  sessions, and each such call was counted. Agents reach Zep through its SDK or an MCP server, which was not tried.

**Key k20 is wrong (2026-12-04).** The question asks the price of a trial session in the Sever league, and the key
says the archive has no answer. The archive does hold a call that sets a coached session for that group at 700 ₽ plus
the court. The key does not mention that call, so the judges never weighed it. Answers
that found it were scored wrong by both judges: supermemory-a in all 3 runs, mem0-b in run 1, hindsight-b in one run
of the `mask2h` sheets, and the ceiling in runs 2 and 3. wcat-a and wcat-b said nothing was found and were scored
right. A rejudge with a fixed key is pending. It can move each of these rows by up to 1 question per run, and it can
lower wcat if "not found" stops being the right answer.

10x, the same columns (only mem0-b has rival runs at 10x):

| Row | Pass@5 big-output (headline) | Pass@5 plain | Pass@2 plain | Acc@10 | Seconds per question |
|---|---|---|---|---|---:|
| wcat-b | 23.0 (21–24) | 23.0 (21–24) | 12.0 (10–14) | 27.0 (25–28) | 61 |
| wcat-a | 21.0 (17–23) | 21.0 (17–23) | 11.7 (11–12) | 25.3 (24–26) | 75 |
| mem0-b, unranked | 14.3 (14–15) | 17.0 (16–18) | 6.3 (5–7) | 23.7 (23–25) | 38 |
| ceiling, never ranked | 0.7 (0–1) | 11.3 (7–16) | 1.0 (0–2) | 20.0 (19–21) | 44 |
| gate-key, control | 29.3 (29–30) | 29.3 (29–30) | 27.3 (27–28) | 29.7 (29–30) | 20 |
| gate-none, control | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) | 24 |

The GPT judge ranks the rows in the same order at both sizes; every cell is within 1.3 of Claude's. Seconds are the
median per run, averaged over the 3 runs. The 3.10.11 sessions ran on a busier machine than the rival sessions (a load
average near 85 on 24 cores in one 10x run), so wcat's seconds are not those of a quiet machine. Hindsight and Graphiti
are not on the sheets: their stores had not finished building. Update 2026-12-04: Hindsight's row comes from a later
judging of every 1x row on the same kind of sheets (tag `mask2h`), where no other row's cell moved by more than 1.3.
See [Hindsight](#hindsight-on-the-rounds-31-questions-2026-12-04). Graphiti is still building.

Full output: [joint tables at 1x](results/joint-3111-1x-tables.md) and [at 10x](results/joint-3111-10x-tables.md),
the [3.10.11 report](results/wcat-3111-report.md) (per question changes, the Mem0 check, process), and the rivals'
own runs at [1x](results/rivals-1x-report.md) and for [Mem0 at 10x](results/rivals-mem0-10x-report.md), copied by
[collect.py](collect.py).

**Not measured in the update.** Timing on a quiet machine; Hindsight, Graphiti and Cognee; rivals other than Mem0 at
10x; wcat 3.10.11 judged next to its own 3.10.8 answers on one sheet. (Hindsight was measured later, at 1x only:
[Hindsight](#hindsight-on-the-rounds-31-questions-2026-12-04).)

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

## First run (wcat 3.4.0, superseded)

Out of 31 questions per run, mean over 3 runs (min–max), right with a matching source, Claude's verdicts. The GPT
judge gives the same numbers for every row except the two controls.

- **Mem0 leads at 5 calls, as an unranked pilot.** mem0-b 21.3 (20–22) against wcat-b 18.3 (17–20); the ranges touch
  at 20. It is hosted Mem0 on the free tier with `infer=False`: it stores the raw messages, without its fact
  extraction. Counting big outputs by size, it falls to 17.3 (15–19).
- **wcat with its skill is ahead of the raw export at 5 calls, within reach.** wcat-b 18.3 (17–20), the ceiling 14.7
  (13–17); the ranges touch at 17. OpenViking 12.7 (11–14).
- **Within 10 calls the memory rows are within 3 questions.** mem0-b 28.0, openviking-b 27.3, wcat-a and wcat-b 26.7,
  the ceiling 25.0. A session over 10 counted calls scores 0 here; counting those, the ceiling would have 27.0.
- **The skill matters.** wcat-a, with no skill, has 10.0 (8–12) at 5 calls and needs a median 7 calls against 4. At
  10 calls the two are level (26.7 each).
- **wcat-b reads the fewest tokens of the memory rows.** Median 34,010 input tokens per question, against 36,903 for
  mem0-b, 95,032 for the ceiling and 95,948 for openviking-b.
- **Unanswerable questions:** wcat-b says it found nothing within 5 calls in 6 of 15 sessions, mem0-b in 2, the
  ceiling and openviking-b in 0.

### Results over three runs

Claude's verdicts, out of 31, mean (min–max) over 3 runs, a matching source required. Medians per question over all 93
sessions of a row. Sessions ran 5 at a time, so seconds are under load.

| Row | Pass@5 | Pass@2 | Acc@10 | Memory calls, median | Input tokens per question, median | Seconds per question, median |
|---|---|---|---|---:|---:|---:|
| wcat-b, with skill | 18.3 (17–20) | 5.7 (5–6) | 26.7 (25–28) | 4 | 34,010 | 38.6 |
| wcat-a, no skill | 10.0 (8–12) | 3.0 (2–4) | 26.7 (25–28) | 7 | 59,672 | 55.9 |
| mem0-b, unranked pilot | 21.3 (20–22) | 9.3 (8–11) | 28.0 (28–28) | 3 | 36,903 | 31.7 |
| openviking-b, unranked pilot | 12.7 (11–14) | 1.0 (1–1) | 27.3 (26–28) | 6 | 95,948 | 42.4 |
| ceiling, never ranked | 14.7 (13–17) | 3.0 (2–4) | 25.0 (24–26) | 6 | 95,032 | 38.8 |
| gate-key, control | 31.0 (31–31) | 28.3 (28–29) | 31.0 (31–31) | 1 | 9,303 | 20.8 |
| gate-none, control | 5.0 (5–5) | 5.0 (5–5) | 5.0 (5–5) | 0 | 13,547 | 23.6 |

The GPT judge differs only on the controls: gate-key Pass@5 30.7 (30–31), gate-none 4.7 (4–5). Pass@5 in big form
(a call over 12,000 characters counts as several): wcat-b 18.3 (17–20), mem0-b 17.3 (15–19), the ceiling 5.7 (4–7),
openviking-b 4.0 (3–5), from each run's report.

Two scoring rules move Acc@10:

- A session over 10 counted calls scores 0 at Acc@10 even when the stop never fired (reads inside a Python heredoc
  are not seen by the stop). 8 such sessions were right with a source, 6 of them the ceiling's. Counting them, the
  ceiling's Acc@10 would be 27.0 and wcat-a's 27.3; wcat-b stays 26.7. So wcat-b's Acc@10 lead over the ceiling
  depends on this rule.
- Hermes' `skill_view` does not count toward the stop, so 6 sessions with 11 counted calls still pass Acc@10
  (openviking-b 5, wcat-a 1). Strictly at 10, openviking-b's Acc@10 would be 25.7.

## Read this first

- **Three runs, one session per question in each.** Quote the mean and the range. Between runs Pass@5 moves by up to
  4 questions of 31 for a row; Acc@10 moves less.
- **The rivals are unranked pilots, not at their best.** Mem0 runs hosted with `infer=False` (raw messages, no fact
  extraction). OpenViking runs with a 0.6B embedder, mostly English summaries and no keyword search.
- **The data is not frozen.** A data change reruns the stages. These numbers can be replaced.
- **1x fits in an agent's context.** 1,500 records are about 389K tokens (o200k tokenizer). An agent could read most
  of it, so 1x says little about memory at scale. At 1x the guard is the call budget, not the size.
- **The ceiling is not a rival.** It is the raw export as files, searched with `rg`, `jq` and Python. Nobody keeps
  their data that way. It shows how much can be found by reading everything. It is never ranked.

### Words used on this page

- **Memory call**: one read of memory content, counted from the agent's own tool calls (a `wcat` command, an `rg` over
  the export). A command with several reads counts each read. The first 4 orientation calls (`--help`, `skill show`,
  Hermes' `skill_view`) are free. The 11th memory call is refused: "Лимит обращений к памяти исчерпан (10)".
- **Pass@5**: the answer is right, its source is right, and the agent used at most 5 memory calls. The primary
  score. **Pass@2**: the same within 2 calls. **Acc@10**: right with a source within the hard stop. Note,
  2026-12-04: the 5 calls are the whole session's total, not the call that found the answer. See
  [Scoring rules that cost rivals more than wcat](#scoring-rules-that-cost-rivals-more-than-wcat).
- **Big form**: a call that printed over 12,000 characters counts as ⌈characters / 12,000⌉ calls, so one huge
  output cannot win by size.
- **Source**: who wrote or said it and when, by one rule per kind (message: sender, mail: From, payment:
  counterparty, document: its author or the person its text names as its writer).

## Setup

- **Agent.** Hermes v0.23.4 (commit `8fc03744`) with gpt-5.6-terra on the Codex subscription (`openai-codex`), toolsets
  `terminal,skills`, built-in memory and coding profile off, turn cap 25. Every session runs in a bubblewrap jail at
  neutral paths, on a closed network: only the model's host is reachable.
- **Prompt.** Three lines, no search method, no budget line. The tool sentence names every kind of record and the
  tool, then the question, then «Ответь коротко и назови источник: кто, когда и где это написал или сказал. Не нашёл —
  так и скажи.» (answer briefly and name the source: who, when and where; if not found, say so). Prompt version
  `r2-1`, sha256 `efeabf28…`. Note, 2026-12-04: Hermes' own system prompt, the same for every row, does tell the agent
  to retry with a broader query and to batch searches.
- **wcat.** `@wirecat/wirecat@3.4.0` with tg-cli 0.144.0, mail-cli 0.42.0, files-cli 0.5.0, frozen from stage 1. No
  wcat change was made during the round. (Correction, 2026-12-04: that held for the first run only. wcat was later
  fixed on misses from the 31 questions and ran as 3.10.x, see the updates above.) Local EmbeddingGemma. Chats through `tg store import` and
  `conversations embed`, mail through `mail messages import`, documents, notes and meetings through files folders.
- **Data.** 1,500 records of one invented owner: his company, side projects, family and contacts, January 2024 to
  November 2026. Most records are chat messages and mail; calls, calendar events, documents, notes, call transcripts,
  video meetings, payments and tasks have 25 to 60 records each. Chat lengths and chat-type shares were modelled on
  aggregate numbers from a real archive. (Correction, 2026-12-04: the lengths are close to the real archive, the
  chat-type shares are not. The split between small groups and large groups or channels is inverted, see
  [What this corpus can and cannot show](#what-this-corpus-can-and-cannot-show).) Very short and very long messages are still fewer than there. Claude Sonnet
  (subscription, no API cost) wrote every thread from one event ledger with one writer prompt, keys or not. A seeded
  script then picked 31 keys from the written records, and Claude wrote only the question text, so no model chose which
  facts become questions. Questions are typed as a user types them: typos in names («Степан Белав», «Маринв»), no chat
  named, a keyword fragment, Russian mixed with English.
- **Questions.** 31 ([results/full31-questions.json](results/full31-questions.json)): single fact 7, unanswerable 5,
  look-alike project 4, update 3, cancellation 3, near-name person 3, temporal 3, multi-source 2, a sum over payments
  1. Every row answers every question 3 times.
- **Judges.** Two blind judges on one rule text, answers shuffled under random letters with tool names, refs
  and paths masked: Claude (Claude Code headless, `opus`, subscription) and GPT (Codex CLI, gpt-5.6-terra). Both
  judged planted answers (right, wrong source, stale, look-alike, invented) before scoring: 142 of 142 on the 31
  questions. The calibration has no partial or hedged item. The GPT judge is the same model
  family as the agent.

| Row | What the agent gets | Ranked |
|---|---|---|
| wcat-a | wcat built from the archive, the tool sentence, no skill installed | yes |
| wcat-b | the same, plus wcat's skill installed by `wcat skill install --for all` | yes, primary |
| ceiling | the raw export in real formats (Telegram JSON, mbox, .ics, .vtt, CSV, JSON), `rg`, `jq`, Python | never |
| gate-key | only the question's evidence records, in one file | control |
| gate-none | no memory at all | control |
| mem0-b | hosted Mem0, free tier, `infer=False`: the raw messages, one add per chat-day, mail thread or record | unranked pilot |
| openviking-b | OpenViking 0.5.6 on a local server, its own `ov` commands and skill | unranked pilot |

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
| mem0-b | about 7.5 minutes of adds, first to last, with the retries of 19 refused adds; Mem0's processing after the adds was not timed | $0, free tier | 1,498 memories in Mem0's cloud | Mem0's servers |
| openviking-b | 5,149 s, 5 calls at a time instead of the default 32 | $0, but 2.95M gpt-5.6-terra tokens on the Codex subscription | 49 MB of data (58 MB with logs and inputs), 773 files, plus the local embedding model | summaries: gpt-5.6-terra at OpenAI. Embeddings: `qwen3-embedding:0.6b` in a local Ollama |
| ceiling | none | $0 | 2.9 MB raw export | none |
| Memory Bank | not run | about 10M Codex tokens, estimated | | |

Correction, 2026-12-04: the Memory Bank line above was written before it ran. It later ran in the rival round
([rivals.md](rivals.md)) and was withdrawn: its build stored 0 of 31 answer values. See the
[withdrawn rows](#update-2026-12-03-wcat-31011-and-every-rival-on-one-sheet).

## Results by question type

Pass@5 with a matching source, Claude's verdicts, passes summed over the 3 runs out of sessions. 1 to 7 questions per
type: read them as hints, not rankings.

| Type | Questions | wcat-b | ceiling | mem0-b | openviking-b | wcat-a |
|---|---:|---:|---:|---:|---:|---:|
| single | 7 | 18/21 | 20/21 | 18/21 | 15/21 | 12/21 |
| update | 3 | 6/9 | 5/9 | 7/9 | 4/9 | 3/9 |
| cancel | 3 | 6/9 | 3/9 | 4/9 | 1/9 | 4/9 |
| lookalike | 4 | 8/12 | 7/12 | 12/12 | 6/12 | 3/12 |
| nearname | 3 | 5/9 | 4/9 | 9/9 | 3/9 | 6/9 |
| temporal | 3 | 3/9 | 1/9 | 7/9 | 5/9 | 0/9 |
| aggregation | 1 | 3/3 | 3/3 | 2/3 | 0/3 | 2/3 |
| multisource | 2 | 0/6 | 1/6 | 3/6 | 4/6 | 0/6 |
| unanswerable | 5 | 6/15 | 0/15 | 2/15 | 0/15 | 0/15 |

Acc@10 with a matching source by type:

| Type | Questions | wcat-b | ceiling | mem0-b | openviking-b | wcat-a |
|---|---:|---:|---:|---:|---:|---:|
| single | 7 | 18/21 | 20/21 | 18/21 | 19/21 | 17/21 |
| update | 3 | 9/9 | 9/9 | 9/9 | 6/9 | 8/9 |
| cancel | 3 | 8/9 | 6/9 | 7/9 | 9/9 | 8/9 |
| lookalike | 4 | 12/12 | 10/12 | 12/12 | 12/12 | 11/12 |
| nearname | 3 | 6/9 | 7/9 | 9/9 | 7/9 | 7/9 |
| temporal | 3 | 6/9 | 7/9 | 8/9 | 8/9 | 6/9 |
| aggregation | 1 | 3/3 | 3/3 | 3/3 | 2/3 | 3/3 |
| multisource | 2 | 4/6 | 4/6 | 6/6 | 6/6 | 6/6 |
| unanswerable | 5 | 14/15 | 9/15 | 12/15 | 13/15 | 14/15 |

- **wcat-b against the ceiling** is ahead on cancellations and unanswerable questions: it stops when nothing is there,
  while the ceiling searches until the stop.
- **wcat-b's weak spots** are multi-source and temporal questions, where mem0-b and openviking-b do better at 5 calls.
- **mem0-b** passes every look-alike and near-name session at 5 calls.

### Questions wcat-b fails in every run

Not right with a source even within 10 calls in any run: k08 (near name), k10 (temporal) and k28 (single fact).

- **k08 and k10.** The agent found the records and got the date or the day count wrong.
- **k28.** The answer is spread over three messages Anna wrote in the same minute (who picks the girl up, "meet them at
  home", "buy fish and greens"). No wcat search returned the two neighbours. In two runs the agent opened the found
  message with `wcat show`, which for a Telegram record prints its metadata and hands off to `tg`, and `tg` was not
  signed in inside the jail. `wcat messages show <ref> --before-n 5 --after-n 5` would have shown the neighbours, but
  the skill points to `wcat show`.

The `tg` hand-off is a handicap of this setup for both wcat rows; in a real install `tg` is signed in. 29 wcat
sessions hit it (wcat-a 17, wcat-b 12), and 6 of them ended wrong.

Never within 5 calls in any run, but right with a source in all 3 runs: k03, k06, k12 and k18. Slow and also wrong in
some runs: k05, k17 and k24.

### Notable agent behaviour

- **gate-none tried the web** for the invented company: Google, Yandex, DuckDuckGo, Bing and the company's own made-up
  site. The closed network refused every request.
- **mem0-b dumped the whole store** on one question: `mem0 list --page-size 1000`, pages fetched in parallel, then a
  Python search over the dump, inside the 10-call limit.

### Judges

Both judges were recalibrated on all 31 questions before the run: 142 of 142 planted items right for each. They gave
different verdicts on 7 of 651 answers.

## The stage path

Before the full run, wcat, the ceiling and the controls went through 3 pilot stages (2, then 5, then 15 questions).
The rivals joined at 15 questions and ran a 5-question check before the full run. After each stage an agent that did
not build the round reviewed the harness diff, the transcripts and the verdicts, and the next stage started only
after its review said go. The pilot reports are kept in [results/](results/) (`stage-*`, `noise-1x.md`,
`stage-3-joint-report.md`); their numbers are superseded by the full run. What the reviews caught:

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

- **Rivals at their best.** Mem0 with its own fact extraction (`infer=True`), OpenViking with a bigger embedder,
  Russian summaries and keyword search. Both stay unranked pilots. Memory Bank has not run: it needs a curation flow
  this harness lacks, and about 10M Codex tokens. (Correction, 2026-12-04: it did run later, as memory-bank-b, and
  is withdrawn. Its one-session curation stored 0 of 31 answer values, and the harness removed the sources the bank
  points to. So Memory Bank's retrieval was not measured here.)
- **10x and 100x.** 15,000 and 150,000 records with more noise, and the same 31 question types. Not run yet. By the
  owner's ruling the rivals there are Mem0 only, without its fact extraction (not at its best). OpenViking and
  Memory Bank run at 1x only.
- **The behaviour gate.** It fails by design for the slow rows (median or P90 calls over the budget). It is a
  measurement, not a stop. Where P90 is over 8, the hard stop changes the result.
- **1x is distorted on purpose.** Every rare kind has a floor of 25 to 60 records, so 60 payments fit in one call of
  any tool.
- **The question bank is short.** 31 keys of the planned 40, with fewer updates, temporal, multi-source and
  aggregation questions than planned.
- **wcat 3.5.0.** It was out before the harness was built. The round stays on 3.4.0.
- **Memory at scale.** 1x fits in an agent's context, so 1x says little about how wcat holds up as the archive grows.
- **Another agent or model.** Hermes with gpt-5.6-terra only.
- **wcat's `show` with `tg` signed in.** `wcat show` for a message hands off to `tg`, which was not signed in inside
  the jail. 29 wcat sessions hit it, and 6 of them ended wrong.
- **Relative dates.** The data ends 2026-11-14 and sessions ran on the real date. k08 («в прошлом месяце») reads
  against that date. Every row ran under the same clock.
- **Style of key records.** Two data checks report it, and by the owner's ruling neither gates the run. A classifier
  tells key records from other records of the same kind at AUC 0.79 (0.81 against other records that carry an event).
  Key records also differ from them in length and thread size by more than the check's limit. In real chats a message
  that carries a fact is longer than chatter too.
- **The real owner's data.** The archive is synthetic. Real chats are messier.
- **Build time on other machines.** Each final store's build was timed once, on this one machine.
