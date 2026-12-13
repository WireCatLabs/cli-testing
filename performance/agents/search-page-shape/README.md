# What the agent sees: the shape of `wcat search all`'s page on real data

Run 2026-12-09 to 2026-12-11 on the owner's real Telegram archive, the same store, questions, keys, agent and judges
as [memory-real-r1](../memory-real-r1/README.md). Totals only: questions, keys, chats and per-question rows stay in
the owner's private repository.

## Summary

- **A per-chat fold hid answers, and the agent never opened it.** With at most 3 hits per chat and a
  `+N more in this chat` line that printed the command to list the rest, the agent ran that command 0 times in 7
  sessions. On those 7 questions both judges said correct 2 times with the fold and 5 times without it.
- **Every page variant showed more answers than the fold.** On 65 questions, searched as written, the answer is on
  the page for 50 with the fold, 52 with 10 hits in rank order, 54 with a softer fold and 55 with 20 hits in rank
  order. 20 hits cost about 1.7× the characters (median 7.8k).
- **The full wcat row on the 20-hit build:** 63 of 79 both judges correct, against 58 for the published run (exact
  McNemar p = 0.30, not significant). qmd's published 55 was not rerun. Input per correct answer 76.8k, against 88.9k
  and qmd's 214.0k. The build changed more than the page, so the page's share of the gain is not isolated.

## Why it was run

After [memory-real-r1](../memory-real-r1/README.md), the owner looked at why wcat lost answers. A retrieval check with
no agent showed that the search often found the answer message, but the page the agent reads did not show it.

To keep one busy chat from filling the page, cli-core's branch for
[#3918](https://github.com/WireCatLabs/cli-core/pull/3918) showed at most 3 hits per chat (5 for the best hit's chat)
and folded the rest into one line per chat: `+N more in this chat`, with the `wcat search all` command that lists
them.

**The question.** Does an agent open folded hits? If not, which page shape shows the answer most often, and does the
agent then answer better?

**The decision it fed.** Whether #3918 keeps the fold, which page size `search all` prints by default, and whether to
rerun the whole wcat row on the new page. The owner's rule for the choice, set before the passes: right answers come
first, fewer tokens are a bonus and never a reason to lose answers.

## Setup

- **Data.** The owner's Telegram store copy from [memory-real-r1](../memory-real-r1/README.md): 954,242 messages in 376
  chats, January 2016 to November 2026. Read through a throwaway overlay with no network. Store size and modification
  time were checked unchanged after every pass.
- **Questions and keys.** memory-real-r1's 79 questions and keys after the owner's key check: 65 with an answer
  message in the archive and 14 whose answer is in no message.
- **Agent.** The same as memory-real-r1: Hermes with gpt-5.6-terra through a Codex sign-in, one session per question,
  wcat's own skill, the same prompt. No session needed the Claude fallback.
- **Judges.** The same two judges and judge text as memory-real-r1's re-judge (Claude opus and GPT gpt-5.6-terra,
  blind). Correct = both judges say correct.
- **Builds.** All local builds of open branches, never released as measured:
  - **fold**: cli-core on #3918's branch with the fold (3 hits per chat, 5 for the best chat, a default page stretched
    to 25 lines by score).
  - **page variants**: the same commit with a local switch that turns the fold off or softens it. With the switch off
    its pages are byte-identical to the fold build on all 65 questions.
  - **no fold, 20**: #3918's head `8f4d9fa` (20 hits in rank order, no fold) with wirecat's matching local branch and
    tg-cli 0.147.2. This build ran the full rerun.
- **Published run** ("stage 2"): memory-real-r1's run with wirecat 3.10.48 and cli-core 3.17.5, its verdicts after the
  owner's key check.
- **Machine.** AMD Ryzen AI 9 HX 370, 59 GB of memory, Linux, shared with other work.
- **Scripts.** [count.py](count.py) recounts section 4 from the private run folders and prints counts only:
  `python3 -I count.py <rerun folders> <published run folder> <one-sheet folder> <sets files>`. The harness wrapper
  and the page pass read the owner's store and name its folders, so they stay with the owner's data. The harness
  itself is [wcatbench](https://github.com/WireCatLabs/wcatbench), as in memory-real-r1.

## Results

### 1. The fold with an agent, 7 questions

7 questions whose answer message the fold build hid behind a `+N more` line. Two ran first (stage 1), then five more
(stage 2 of this check).

- The answer's chat was folded on 1 to 11 pages in each session.
- **The agent ran the printed fold command 0 times in 7 sessions.** In one session it searched the folded chat with
  its own words instead.
- The agent saw an answer message in its tool output in 4 of 7 sessions, always from another page or from opening a
  message, not from the fold.

| Build | Both judges correct | Either judge | Input per session, mean |
| --- | ---: | ---: | ---: |
| Published run (older build, no fold) | 5 of 7 | 5 | 52.6k |
| fold | 2 of 7 | 3 | 62.0k |

### 2. Page variants, 65 questions, no agent

`wcat search all '<question>' --compact`, the question as written, default page. "Shown" = an answer message is on the
page as a hit or as the `later:` line under a hit. No model call, no agent.

**Corrected 2026-12-13.** When all hits come from one chat, wcat prints the chat once and each hit as `#<id>`. The
first scorer read only the usual `msg:` lines, so it counted such a page as "not on the page". The table below is
recounted from the same saved pages with the fixed scorer ([idea6.py](../retrieval-lanes/idea6.py) `selftest`). Before
the fix it read 50 / 46 / 53 / 48 / 28 shown. The pick and the agent runs are unchanged.

| Page | Shown | As a hit in the first 10 | Hidden by a fold | Not on the page | Characters, median / max |
| --- | ---: | ---: | ---: | ---: | --- |
| fold: 3 per chat, best chat 5, stretch to 25 | 50 | 48 | 10 | 5 | 4,601 / 11,213 |
| no fold, 10 hits in rank order | 52 | 48 | 0 | 13 | 4,267 / 11,024 |
| **no fold, 20 hits in rank order** | **55** | 48 | 0 | 10 | 7,775 / 20,544 |
| soft fold: 6 per chat, best chat 10, stretch to 25 | 54 | 48 | 3 | 8 | 4,498 / 11,024 |
| Published run's page (older build) | 37 | 36 | 0 | 28 | 4,021 / 11,024 |

- **The fold shows the fewest answers.** Every variant without it, or with a softer one, shows more.
- **10 hits in rank order** show 4 answers the fold hid and lose 2 that the fold build showed at places 10 and 13.
- **The soft fold** still hides an answer on 3 questions. It shows 4 answers the fold hid and loses none.
- **20 hits** show 5 answers the fold hid and lose none. The other 5 hidden answers rank past 20.
- The answer as a hit in the first 10 is the same, 48, for all four variants. They differ in what they show below
  place 10.
- Median search time 4.5 to 4.9 s for every variant.
- The pick rule, written before the passes: the most answers shown, ties broken by fewer characters. It picked 20
  hits in rank order, by 1 answer over the soft fold, whose page is about 1.7× shorter.

### 3. The same 7 questions on the 20-hit page

| Build | Both judges correct | Either judge | Input per session, mean | Sessions where an answer message reached the output |
| --- | ---: | ---: | ---: | ---: |
| Published run | 5 of 7 | 5 | 52.6k | not counted |
| fold | 2 of 7 | 3 | 62.0k | 4 of 7 |
| no fold, 20 hits | 5 of 7 | 6 | 69.8k | 7 of 7 |

One session on the 20-hit page used 176k input: the agent read the answer's chat many times before it answered.

### 4. Full rerun of the wcat row, 79 questions

The 20-hit build, every question once: 10 drawn at random (seed written before the draw) as a gate, then the other
69. Only the wcat row ran. qmd and the grep reference keep their published sessions.

| Row | Both judges correct | Either judge | Input, mean per session | Input per correct answer | wcat calls, mean |
| --- | ---: | ---: | ---: | ---: | ---: |
| **wcat, 20-hit build** | **63** | 67 | 61.2k | 76.8k | 6.0 |
| wcat, published run | 58 | 60 | 65.3k | 88.9k | 7.2 |
| qmd, published run | 55 | 61 | 149.0k | 214.0k | 10.4 |
| grep reference, published run (ceiling, not ranked) | 43 | 49 | 264.8k | 486.5k | 8.1 |

- **Paired, both judges correct, exact McNemar:** 10 questions only the new build got right, 5 only the published
  run, p = 0.30. Either judge: 11 and 4, p = 0.12. Not significant at 0.05.
- **One shared sheet for the changed questions.** The rerun's sheets held the wcat answer alone, while the published
  run's sheets held all three rows. So the 17 questions whose verdict changed were judged again, both wcat answers on
  one blind sheet. One gain and one loss went away, so both-correct stays 63 and 58. The either-judge column is after
  that re-judge, which is why the published run shows 60 here and 59 on its own page.
- **By set** (both judges correct, after the one-sheet re-judge): old 22 against 21, held 18 against 16, fresh 14
  against 12, unanswerable 9 against 9.
- **The 5 losses:** a search that missed the answer, a related hit seen but not opened, a misread namesake, and 2
  answers judged partial. The unopened hit is also the run-to-run spread: the same question was right on the 20-hit
  page in check 3 and "nothing found" here.

## What it showed

1. **A command printed on the page is not a page.** The agent read what was printed and did not run the fold's
   command once in 7 sessions. An answer behind a fold was lost for this agent.
2. **The fold cost answers on the page too.** Every variant showed more answers than the fold. 20 hits in rank order
   kept the most, at 1.7× the characters; the soft fold came 1 answer short at the fold's size.
3. **More characters on the page did not mean more input.** On the full rerun the page was longer, and mean input per
   session fell from 65.3k to 61.2k and calls from 7.2 to 6.0. The other changes in the build (below) could explain
   that too.

## What was not measured

- **The page's share of the gain.** The rerun's build also changed the skill, `messages show` (it opens a window of the
  conversation) and the last line of the page (it prints the next page's command). Its +5 is the whole build.
- **No fold with 10 hits** never ran with an agent.
- **One agent and one model.** Hermes with gpt-5.6-terra only. Claude Code and other models may open a fold.
- **One run per question.** The 7-question checks are a small sample, picked because the fold hid their answer.
- **The agent's own queries** in the page passes: every page was searched with the question as written.
- **Re-judging the 62 unchanged questions** on a shared sheet. One could move the way two of the 17 did.
- **Other people's data and other sources.** One person, Telegram only.
