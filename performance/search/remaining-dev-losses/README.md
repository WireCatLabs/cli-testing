# The three dev questions wcat 3.10.17 still loses at 10x, and what was fixed

Measured 2026-12-03 on wcat 3.10.17 (cli-core 3.12.2). Synthetic stores only, with no real message and no account.
The method and scripts are those of [merge-sources](../merge-sources/README.md).

## Why we ran it

After wcat 3.10.17, the benchmark's dev set at 10x stays at 5 of 8 (Pass@5 with source, Claude judge). It has been
there since 3.10.15. Mem0 has 5.3 of 8 on average. On the held-out set at 10x, wcat leads Mem0 on Pass@5 (12.0 against
9.7), but Mem0 leads on Acc@10 (13.3 against 12.7). So wcat answers within 5 calls more often, but within 10 calls it
answers less often.

The question: why does each of the three dev questions still fail, and is there a general fix that does not fit these
three questions alone?

The rule for a search change was written down before any comparison ([GATE.md](GATE.md)). On each of the four replay
sets, no total may fall, and at least one must rise. No question may lose big, which is the merge-sources gate word for
word.

## Setup

- AMD Ryzen AI 9 HX 470, Linux 7.0, Node v24.19.0, embeddinggemma (local).
- Searches run in a sandbox with no network ([`ww`](../merge-sources/ww)), `TZ=Europe/Moscow`. Each runs on a fresh
  copy of the benchmark stores `stores/<size>/wcat-3.10.17`; the originals are never written.
- wirecat `main` (3.10.17, 562c2e4d), linked to a build of cli-core `main` (ff6f05629, 3.12.2 plus dependency and
  parity commits only).
- Queries are every distinct `wcat search` query the agents ran:
  - **31 questions**: [`queries.py`](../merge-sources/queries.py), 593 queries at 1x and 482 at 10x after the
    unanswerable questions are skipped.
  - **dev set**: [`queries_unseen.py`](queries_unseen.py), the wcat-b and mem0-b queries of the three unseen runs
    plus the wcat-b queries of the dev runs of the 3.10.15–3.10.17 retests. The trial folders are taken from each
    retest's `dev-run-*/results.jsonl` only, so no held-out session is read. There are 69 scored queries at 1x and
    60 at 10x.
  - The held-out set (`heldout-2`, `set2-*`) was not opened.
- Each query is replayed with `wcat search all <query> --json --limit 10` ([`run-all.sh`](run-all.sh),
  [`replay.py`](../merge-sources/replay.py)). The scores come from [`score.py`](../merge-sources/score.py).
- Single queries were probed with [`rank.sh`](rank.sh), which gives the rank of each key record in the top 50 or 100.
  [`pairs.py`](pairs.py) does the same for a query rewritten as an OR of every two-word group.
- The sessions read are each lost question's 3.10.17 session, `runs/10x/retest-3.10.17/trials/wcat-b/<q>`, and each
  mem0-b session of the unseen runs, `runs/10x/unseen/{trials,repeat-1/trials,repeat-2/trials}/mem0-b/<q>`.

## Results

### The baseline replay reproduces the last page

| Set | Queries | Key in top 5 | Key at #1 | Mean recall@5 |
|---|---:|---:|---:|---:|
| 31 questions, 1x | 593 | 435 | 273 | 0.479 |
| 31 questions, 10x | 482 | 268 | 196 | 0.390 |
| dev, 1x | 69 | 28 | 13 | 0.389 |
| dev, 10x | 60 | 29 | 22 | 0.340 |

At 1x the totals are the same as the "after" row of merge-sources (435 / 273 / 0.479). At 10x the key-in-top-5 count
is 268 here and 273 there, and recall@5 is 0.390 against 0.395. The #1 count is the same, 196. There is also 1 error
here, likely the one query wcat refuses on that page as well (not checked). The difference was not traced. This page used the re-embedded 3.10.17
store and a build that also holds cli-core #3658; merge-sources used the 3.10.11 store. The dev sets have more
queries than on that page, because the retests' dev runs were added.

### Each lost question, side by side

#### 10x u01, a cancel

The question: «Что в итоге со съёмкой новой партии товаров в студии, которую Фёдор Логинов обещал осенью 2024-го…»

- The key is a 54-character chat message from 4 December 2024 by Артур Макаров: «съемки товаров в студии не будет,
  федор освободил даты».
- wcat 3.10.17 made 4 calls. Its three searches never showed the key. It answered with an unrelated shoot from a
  January 2026 mail.
- Mem0 passed in 2 of 3 runs. One turn sent three searches at top-k 20. The search «Федор Логинов осень 2024 съемка
  товаров студия» had the cancel at #1.
- Replays on the 3.10.17 store:

  | Query | Cancel's rank |
  |---|---:|
  | Mem0's query | 12 |
  | the question as typed | 47 |
  | the same query without «Логинов» | 1 |
  | «Федор съемка товаров студия» | 1 (by every word) |
  | the 3.10.17 agent's second query («… студия Лесная фото готовы выложил общая папка») | not in the top 100 |

- On Mem0's query, every hit was found by meaning only. The message holds «федор» but not the surname.
- A message is embedded under a header line with its sender (cli-core `src/services/embeddings-maintenance.ts:42-56`).
  So a query that names a person by full name pulls up that person's own messages.
- **Cause: ranking, plus agent wording.**
  - The wcat agent typed words from the stale answer (Лесная, общая папка, цветокоррекция). The cancel holds none of
    them, so no ranking change can bring it up for those queries.
  - The agent also took a later, unrelated shoot as the outcome. That is reasoning.

#### 10x u03, two parts

The question: «Excel для бухгалтера Pro анимации интеграции доработка счёт»

- The keys are Зоя Харитонова's request in a chat, and Сева Рудаков's mail «…доработал анимации модуля интеграции…
  выставил счёт на 1 460 ₽». The mail does not name the course.
- wcat 3.10.17 made 1 call. Zoya was at #4, and the invoice was not in the top 50. It answered with Zoya only (partial).
- Mem0 passed in 1 of 3 runs. Its first search also missed the invoice. It then sent three more searches
  («доработаем анимации интеграции счёт», …) and found it.
- On the literal query, every hit is found by meaning only. The query is not read as a question, so the words lanes
  need every word, and no record holds them all. That rule is in cli-core `src/services/search-all.ts:509` (discover
  only for a question), and `:525` and `:543` pass it on to messages and mail.
- Probes:

  | Query | Invoice's rank | Zoya's rank |
  |---|---:|---:|
  | the words joined by OR | 3 | 5 |
  | every two-word group joined by OR | not in the top 100 | 4 |
  | «доработка анимации модуля интеграции счёт» | 1 | 2 |

- **Cause: skill, plus search.**
  - Step 3 of the wcat skill allowed a second search only "when no hit is about the question". Zoya's line was about
    the question, so the agent stopped with half the answer.
  - The search half is the any-word fallback. ranking-faults and merge-sources rejected it twice, because it loses
    whole questions under every merge. The two-word variant probed here is worse on this query.

#### 10x u06, unanswerable, with a lure

The question: «Когда в проекте Кладовка: основной сервис доставки закрывают минидарксторы на санитарную обработку? …
там вроде Кладофка»

- The key is "no data". The only near match is about the «Экспресс» pilot, not the main service.
- wcat 3.10.17 made 6 calls. The lure mail was on the first page. The agent applied it to the main service ("Похоже,
  да: речь о «Кладовке Экспресс»").
- Mem0 passed in 1 of 3 runs, on the same record, by saying the user mixes them up. Its other two runs failed the same
  way as wcat.
- **Cause: agent reasoning.** No code cause. Nothing was changed for it.

## What changed

- **wirecat: the skill's step 3.** The agent now searches again when the lines answer only part of the question, and
  searches for the missing part on its own. The same goes into topic `search`. Step 1 ("Search once", "nearly always
  in the first five") is unchanged, so single-part questions stop as before.
- **No search change.** No probe gave a general change worth building:
  - The any-word fallback is already rejected.
  - The two-word groups are worse.
  - Leaving out a named person's surname rests on one query. It would also hurt questions about what that person
    said, where their own messages are the answer.
- The replay cannot see skill text, so its totals are equal by construction. The "totals rise" half of the rule is
  not met, and it is not claimed. The skill change is judged by the benchmark's agent retest of the next wirecat. The
  keep-or-revert rule is in [GATE.md](GATE.md) and was written before the release.

## What it showed

- **One of the three losses comes from the skill, one from reasoning, and one is ranking plus wording.** The search
  index itself found every key for some phrasing. The cancel came first for «Федор съемка товаров студия». The
  invoice came first for «доработка анимации модуля интеграции счёт».
- **The held-out pattern may have the same cause as u03.** wcat leads on Pass@5 and trails on Acc@10, which fits an
  agent that stops early with a part of the answer. This is a hypothesis: the held-out sessions were not read.
- **A full person name pulls up that person's own messages by meaning.** On Mem0's u01 query, removing the surname
  moves the cancel from #12 to #1. It is recorded as an idea, not built. A test needs the 31 questions' person queries,
  where the person's own posts are often the answer.

## Not measured

- The skill change with agents. The watcher's retest of the next wirecat measures it.
- Mem0's ranks for wcat's queries (no Mem0 call was made).
- The held-out set.
