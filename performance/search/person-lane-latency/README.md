# Search all on a Telegram archive: the person lane and the model load

## Why we ran it

The real-data memory round found that one `wcat search` call took 17.9 s at the median on a 954,000-message Telegram
archive, 16 times qmd's keyword search ([cli-core #3900](https://github.com/WireCatLabs/cli-core/issues/3900)). A
profile of that store by stage (read-only, totals only) put most of the time in two places:

- **The person lane, 3–12 s.** `search all` looks each name-like word of the question up in the contacts, one query
  per word, at about 1.5 s each. The query needs a private chat recorded in `chat_members`, and that table was empty:
  the lane could never find anyone there.
- **The embedding model, about 1.9 s a call.** The warm embedding worker skipped GGUF models, so
  `embeddinggemma-gpu` loaded on the GPU for every call.

The questions: why `chat_members` is empty after `tg import`, why one contacts query costs 1.5 s, whether the GGUF
model can stay in the worker, and what a search costs after the fixes. The answers fed cli-core's fix (see
[The answer](#the-answer)). The vector scan (1.6 s warm, 12–20 s cold) is a separate decision and was left alone.

## The answer

- **No Telegram path records who is in a private chat.** `tg import` saves chats and messages only, and a sync
  saves no members either (`stored.ts` writes none; only a group's member list, `store import` and a few other
  sources do). On the synthetic LifeBench store, Slack and imported chats have members; the 6 Telegram chats have
  none. A Telegram private chat is named by the partner's user id (`storedPeerId(id, "user")` for both the chat and
  the sender), and `chatsWith` already read such a chat as theirs. The contacts query did not. So contacts, their
  recency order and the person lane found nobody in any Telegram account, imported or synced. cli-core now counts
  a private chat with no recorded members for the person whose id names it. No migration: old stores work at once.
- **One contacts query read every chat of the account for each contact.** `EXPLAIN QUERY PLAN` showed SQLite leading
  the private-chat check by `chats_by_recency (account_id=?)`, then the member row, and the alias checks by
  `aliases_by_account_id`. That is contacts × chats. A `CROSS JOIN` keeps `chat_members` first (by
  `chat_members_by_identity_id`), and a unary plus keeps the aliases on their aliasable index. No new index.
- **One query for all words was not needed.** After the plan fix one word costs 11–21 ms, so a 7-word question pays
  about 80 ms. A single query would save about 60 ms and need a new store method with ranking per word.
- **The GGUF model can stay in the worker.** No reason for leaving it out was recorded in the commit or PR that added
  it (cli-core #3842). The worker's key named `tokenizer.json`, which a GGUF folder lacks, so it could not have
  worked as it was. An idle worker holds about 330 MiB of GPU memory and 820 MiB of RAM, and exits after 10 minutes
  without a request, as the ONNX worker does.

| `search all`, warm, median | Short (40 calls) | Long (12 calls) |
| --- | ---: | ---: |
| wcat 3.12.0 (cli-core 3.20.1) | 6.00 s | 14.11 s |
| this branch, worker off (`WIRECAT_EMBED_WORKER=0`) | 3.40 s | 3.82 s |
| this branch, worker on | 1.36 s | 1.94 s |

## Setup

Measured 2026-12-09 on one laptop: AMD Ryzen AI 9 HX 370, Radeon 890M (2 GiB carve-out), 59 GB RAM, Linux 7.0,
Node 24.19.0 (`node:sqlite`, SQLite 3.53.3), `sqlite3` CLI 3.46.1 for the plans. Shared with other agents' jobs:
load average 10–13 at the end, not recorded per call.

- **Store.** A copy of the synthetic LifeBench 1x store of the memory benchmark (`v3/1x/wcat-b-new`: 5,681
  messages, one Telegram account and other sources), changed by [shape.sql](shape.sql) to look like a Telegram
  archive: each Telegram private chat renamed to its partner's user id, as Telegram names it (the benchmark's
  generator had used other ids), 22,000 synthetic contacts added to the Telegram account, and 300 private chats
  for the first 300 of them, none with members. 300 chats make the old contacts query cost 1.72 s a word, close to
  the 1.5 s of the archive in #3900. The copy was embedded with `embeddinggemma-gpu` by `wcat sync` (16,223 vectors).
- **Builds.** "Before": the installed `wcat` 3.12.0, which bundles cli-core 3.20.1. "After": `@wirecat/wirecat`
  `main` built on a pack of the cli-core branch
  ([cli-core #3905](https://github.com/WireCatLabs/cli-core/pull/3905)). The store copy was migrated once by the after build.
- **Calls.** [run.py](run.py) runs `wcat search all '<question>' --compact` for 20 short and 6 long questions,
  invented for this run (some name the store's Telegram contacts), two rounds each, after one warm-up call, with a
  throwaway `HOME`, `DBUS_SESSION_BUS_ADDRESS=disabled:` and a private `XDG_RUNTIME_DIR`. Raw rows:
  [results/](results/). The "before" pages for the answer check came from a third, one-round run.
- **The contacts query alone.** [person-lane-bench.ts](person-lane-bench.ts), run as a vitest file from a cli-core
  checkout's `src/services/`, builds 22,000 contacts with 3,000 private chats and times `peopleNamed`.
  [contacts-plan.sql](contacts-plan.sql) holds the old and the new query for `sqlite3`.
- **GPU memory.** [gguf-memory.mjs](gguf-memory.mjs) loads the GGUF file through node-llama-cpp and reads
  `mem_info_vram_used` and the process RSS. The worker's own RSS came from `ps` after the after-run.
- **The vector scan inside one chat.** [vec-chat-filter.mjs](vec-chat-filter.mjs): a 300,000-row vec0 table of
  random 768-dimension vectors over 3,000 chats, the schema of cli-core's index.

Paths in the scripts are the ones of this run.

## Results

### The contacts query

| Store | Old query | New query |
| --- | ---: | ---: |
| 22,000 contacts, 3,000 private chats (sqlite3) | 16.8 s, 0 found | 12 ms, 11 found |
| the shaped LifeBench copy: 22,059 contacts, 306 chats | 1.72 s, 0 found | 21 ms, 4 found |

`peopleNamed` on the first store after the fix (node): 15–22 ms for a short question, 79 ms for a 13-word one.

### The model

`embeddinggemma-gpu` on Vulkan: load 2.9 s, then 12–18 ms a query. The loaded process adds 325 MiB of GPU memory
(884 → 1,209 MiB of 2,048) and about 480 MiB of RSS to a bare Node process; the warm worker process as cli-core starts
it held 820 MiB of RSS. Both go back when it exits.

### Answers

- Worker on against worker off: all 26 pages hit for hit the same ([pages-worker.txt](results/pages-worker.txt)).
- After against before: 21 of 26 pages the same. The 5 that changed all name one of the store's Telegram contacts
  (Katie Knight, Kelvin Dawson, Hanna Patel), and gain 2–3 hits from that person's private chat
  ([pages-before-vs-after.txt](results/pages-before-vs-after.txt)). That is the lane working, not noise: before the
  fix it could not run on a Telegram account.

## What it showed

- The 3–12 s of the person lane in #3900 is the query plan, not the lane's design. It is now a few tens of ms.
- With the lane working, a named person costs one more vector scan inside their chat. On 300,000 vectors that scan
  took 124–156 ms against 341–462 ms for all chats (about 35–45%). On the archive's 908,000 message vectors that
  suggests about 0.6 s per named person warm, at most two people a question (an estimate, not measured there).
- On this small store the worker saves about 2 s a call, the model's load. The archive in #3900 measured 1.9 s for
  the same stage, so the expected saving there is similar.

## What was not measured

- The owner's archive itself. The rules keep its numbers in the private repository; the expected time there is an
  estimate from the stages in #3900: 9.7 s short → about 3–4 s, 15.7 s long → about 4–5 s, before the vector scan
  work.
- A cold file cache, and five searches in parallel on one GPU.
- Whether the answers that changed are better: the pages were compared by hit, not judged.
- A store above 22,000 contacts, or with members recorded for most private chats (Slack, `store import`): there the
  old plan cost the same contacts × chats, and the same fix applies, but no such store was timed.
