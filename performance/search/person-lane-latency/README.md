# Search all on a Telegram archive: the person lane and the model load

## Why we ran it

The real-data memory round found that one `wcat search` call took 17.9 s at the median inside agent sessions on a
954,000-message Telegram archive, 16 times qmd's keyword search
([cli-core #3900](https://github.com/WireCatLabs/cli-core/issues/3900)). A later profile of single calls on that
archive, by stage, read-only and kept private (totals only here), measured 9.7 s for a short question and 15.7 s for
a long one, and put most of it in two places:

- **The person lane, 3–12 s a call.** `search all` looks each name-like word of the question up in the contacts, one
  query per word, at about 1.5 s each. The query needs a private chat recorded in `chat_members`, and that table was
  empty there: the lane could never find anyone.
- **The embedding model, about 1.9 s a call.** The warm embedding worker skipped GGUF models, so
  `embeddinggemma-gpu` loaded on the GPU for every call.

The questions: why `chat_members` is empty after `tg import`, why one contacts query costs 1.5 s, whether the GGUF
model can stay in the worker, and what a search costs after the fixes. The answers fed cli-core's fix (see
[The answer](#the-answer)). The vector scan (1.6 s warm, 12–20 s cold in that profile) is a separate decision and was
left alone.

## The answer

- **No Telegram path records who is in a private chat.** `tg import` saves chats and messages only, and a sync
  saves no members either (cli-core's `stored.ts` writes none; only a group's member list, `store import` and a few
  other sources do). On the synthetic LifeBench store, Slack and imported chats have members; the 6 Telegram chats
  have none. A Telegram private chat is named by the partner's user id (`storedPeerId(id, "user")` for both the chat
  and the sender), and `chatsWith` already read such a chat as theirs. The contacts query did not. So contacts, their
  recency order and the person lane found nobody in any Telegram account, imported or synced. cli-core now counts a
  private chat with no recorded members for the person whose id names it. No migration: old stores work at once.
- **One contacts query read every chat of the account for each contact.** `EXPLAIN QUERY PLAN` showed SQLite leading
  the private-chat check by `chats_by_recency (account_id=?)`, then the member row, and the alias checks by
  `aliases_by_account_id`. That is contacts × chats. A `CROSS JOIN` keeps `chat_members` first (by
  `chat_members_by_identity_id`), and a unary plus keeps the aliases on their aliasable index. No new index. Both
  plans are in [contacts-plan-shaped.txt](results/contacts-plan-shaped.txt).
- **One query for all words was not needed.** After the plan fix one word costs 11–22 ms, so an 11-word question
  pays about 80 ms. A single query would save about 60 ms and need a new store method with ranking per word.
- **The GGUF model can stay in the worker.** No reason for leaving it out was recorded in the commit or PR that added
  it (cli-core #3842). The worker's key named `tokenizer.json`, which a GGUF folder lacks, so it could not have
  worked as it was. The loaded model takes about 325 MiB of GPU memory (probe script); the worker process as
  cli-core starts it held 820 MiB of RSS. By the code, it exits after 10 minutes without a request, as the ONNX
  worker does.

| `search all`, warm, median | Short (40 calls) | Long (12 calls) |
| --- | ---: | ---: |
| wcat 3.12.0 (cli-core 3.20.1) | 6.00 s | 14.11 s |
| the fix, worker off (`WIRECAT_EMBED_WORKER=0`) | 3.40 s | 3.82 s |
| the fix, worker on | 1.36 s | 1.94 s |

## Setup

Measured 2026-12-09 on one laptop: AMD Ryzen AI 9 HX 370, Radeon 890M (2 GiB carve-out), 59 GB RAM, Linux 7.0,
Node 24.19.0 (`node:sqlite`, SQLite 3.53.3), `sqlite3` CLI 3.46.1 for the plans. Shared with other agents' jobs:
load average 10–13 at the end, not recorded per call.

- **Store.** A copy of the memory benchmark's synthetic LifeBench 1x store (`stores/v3/1x/wcat-b-new` in the
  benchmark's cache: a throwaway `HOME` with the store at `.local/share/WireCat/wirecat.db`, 5,681 messages, one
  Telegram account and other sources). [shape.sql](shape.sql) makes it look like a Telegram archive: each Telegram
  private chat renamed to its partner's user id, as Telegram names it (the benchmark's generator had used other ids),
  22,000 synthetic contacts in the Telegram account, and private chats for the first 300 of them, none with members.
  300 chats make the old contacts query cost 1.7–1.8 s a word, close to the archive's 1.5 s. Then `wcat sync`
  embedded the copy with `embeddinggemma-gpu` (16,256 chunks; it exited 1 only because the store names a notes
  folder that is not on this machine).
- **Builds.** Before: the installed `wcat` 3.12.0, which bundles cli-core 3.20.1. After: `@wirecat/wirecat` `main`
  at `4c95a2a6` built on a pack of the cli-core branch of
  [cli-core #3905](https://github.com/WireCatLabs/cli-core/pull/3905), taken before its review fixes (those only stop
  a GGUF worker from installing the ONNX engines and pass `GGML_*`/`VK_*` to it; both engines were installed here).
  The two builds also differ by cli-core 3.20.2 and 3.20.3, so the contacts-query tables below are the clean
  comparison of this fix; the search table is the whole difference a user sees.
- **Calls.** [run.py](run.py) runs `<wcat> search all '<question>' --compact` for 20 short and 6 long questions,
  invented for this run (some name the store's Telegram contacts), after one warm-up call, with the store's `HOME`,
  `DBUS_SESSION_BUS_ADDRESS=disabled:` and a private `XDG_RUNTIME_DIR`. In order:
  1. `python3 -I run.py before-3.12.0 'wcat' 2` (renamed to [before-3.12.0.csv](results/before-3.12.0.csv));
  2. `python3 -I run.py before-pages 'wcat' 1`, to keep each page for the answer check
     ([before-pages.csv](results/before-pages.csv));
  3. `wcat store migrate` with the after build;
  4. `WIRECAT_EMBED_WORKER=0 python3 -I run.py after-noworker 'node <wirecat>/dist/bin/wcat-wirecat.js' 2`;
  5. `python3 -I run.py after-worker 'node <wirecat>/dist/bin/wcat-wirecat.js' 2`.

  The pages are in [results/pages/](results/pages/); [compare.py](compare.py) compares them by hit.
- **The contacts query alone.** [contacts-plan.sql](contacts-plan.sql), the old query and the query as cli-core
  #3905 builds it, for `sqlite3`, on the shaped copy (rebuilt from the original store and `shape.sql`) and on a store
  of 22,000 contacts with 3,000 private chats that [person-lane-bench.ts](person-lane-bench.ts) builds. That file
  runs as a vitest file from a cli-core checkout's `src/services/` and times `peopleNamed` on the same store.
- **GPU memory.** [gguf-memory.mjs](gguf-memory.mjs) loads the GGUF file through node-llama-cpp and reads
  `mem_info_vram_used` and the process RSS. The worker's own RSS came from `ps` after the last run.
- **The vector scan inside one chat.** [vec-chat-filter.mjs](vec-chat-filter.mjs): a 300,000-row vec0 table of
  random 768-dimension vectors over 3,000 chats, the schema of cli-core's index, k = 100 for both scans as cli-core
  asks.

Paths in the scripts are the ones of this run.

## Results

### The contacts query

| Store | Old query | New query |
| --- | ---: | ---: |
| 22,000 contacts, 3,000 private chats | 16.7 s, none found | 15 ms, 11 found (the `LIMIT`) |
| the shaped LifeBench copy: 22,059 contacts, 303 chats | 1.84 s, none found | 11 ms, 4 found |

Raw: [contacts-plan-22k-3k.txt](results/contacts-plan-22k-3k.txt),
[contacts-plan-shaped.txt](results/contacts-plan-shaped.txt). `peopleNamed` on the first store after the fix: 16–22
ms for a short question, 80 ms for an 11-word one ([person-lane-bench.txt](results/person-lane-bench.txt)).

### The model

`embeddinggemma-gpu` on Vulkan: load 2.9–3.0 s, then 9–25 ms a query. Loading adds 325 MiB of GPU memory
(901 → 1,226 MiB of 2,048) and about 470 MiB of RSS to a bare Node process; `dispose()` gives the GPU memory back
([gguf-memory.txt](results/gguf-memory.txt)). The warm worker process held 820 MiB of RSS after the last run. In the
worker-on run the first measured call still took 3.3 s: the warm-up call starts the worker but does not wait for it.

### Answers

- Worker on against worker off: all 26 pages hit for hit the same ([pages-worker.txt](results/pages-worker.txt)).
- After against before: 21 of 26 pages the same. The 5 that changed all name one of the store's Telegram contacts
  (Katie Knight, Kelvin Dawson, Hanna Patel), and gain 2–3 hits from that person's private chat
  ([pages-before-vs-after.txt](results/pages-before-vs-after.txt)). That is the lane working, not noise: before the
  fix it could not run on a Telegram account.

## What it showed

- On this store the person lane's cost was the query plan, not the lane's design: 1.8 s a word before, about 11 ms
  after. That the 3–12 s on the archive has the same cause is an inference: the plan and the empty `chat_members` are
  the same there, but the archive itself was not timed again.
- With the lane working, a named person costs one more vector scan inside their chat. On 300,000 vectors that scan
  took 109–121 ms against 307–414 ms for all chats (about 30–35%, [vec-chat-filter.txt](results/vec-chat-filter.txt)).
  On the archive's 908,000 message vectors that suggests about 0.5 s per named person warm, at most two people a
  question (`PEOPLE = 2` in cli-core's `search-all-person.ts`). An estimate, not measured there.
- On this small store the worker saves about 2 s a call, the model's load. The archive's profile measured 1.9 s for
  the same stage, so the saving there should be similar.

## What was not measured

- The archive itself after the fix. From the stages of its profile, a short question should go from 9.7 s to about
  3–4 s and a long one from 15.7 s to about 4–5 s, before any vector scan work. An estimate.
- A cold file cache, and five searches in parallel on one GPU.
- Whether the answers that changed are better: the pages were compared by hit, not judged.
- A store above 22,000 contacts, or with members recorded for most private chats (Slack, `store import`): there the
  old plan cost the same contacts × chats, and the same fix applies, but no such store was timed.
