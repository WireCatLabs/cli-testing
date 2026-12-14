# Why cold `search all` got slow again after 3.13, and the own-messages lane

Measured on the owner's real store, read-only; totals only here. Queries, hits and names are not published
(cli-testing rule 3).

## Why it was run

After the store was compacted on 2026-12-13, a cold `wcat search all '<words> date>=…' --compact` took 6–7 s
([search-all-cold-reads](../search-all-cold-reads/README.md#compacting-the-store-find-2)). On 2026-12-14 the owner
measured 20–25 s cold and 2.1–2.8 GB read with wcat 3.15.1 and 3.15.2, against 13–21 s and 1.2–1.8 GB with 3.13.2,
on the same store. The question: is it the query, the data (pages scattered again) or the code? And if code, what to
change in cli-core.

## Answer

1. **Mostly code.** wcat 3.13.2 ships cli-core 3.21.3; 3.15.x ship cli-core 3.22.x, which added a lane of the owner's
   own messages to `search all` (cli-core [#3918](https://github.com/WireCatLabs/cli-core/pull/3918)). That lane
   runs `from:me <words>`, and its meaning part first lists every own message. Three of its statements read about
   1 GB cold:
   - the list of own-message keys: led by the account index, SQLite read **every message row** to test `outgoing`:
     **865 MB, 8.6–10.4 s cold** (0.36 s warm);
   - counting those messages' chunks: every chunk of the account, **161 MB, 1.3–1.7 s**;
   - reading their full vectors: 343 MB, 4.8 s, of which 146 MB was again every chunk of the account.
2. **The query adds some.** Without the date, 3.13.2 also reads more (1.3–1.7 GB against 0.92–0.94 GB with it).
3. **The data a little.** The int8 vector table was filled again after the compact (3.15.2 indexes every kind,
   cli-core [#3966](https://github.com/WireCatLabs/cli-core/pull/3966)): 880 MB now in 5,685 pieces. Page order is
   still far better than before the compact (below). 3.13.2 read the same ~930 MB as on 12-12 but took 9.6–10.8 s
   instead of 6–7 s; we did not isolate why (load, the new pieces).
4. **Fixed in cli-core [#3969](https://github.com/WireCatLabs/cli-core/pull/3969)**,
   same rows, same hashes:
   - own-message keys led by chats and the `(chat_id, outgoing, sender)` index, named: **865 MB / 8.6–10.4 s →
     40 MB / 0.32 s cold, 0.36 → 0.01 s warm**;
   - chunk count and vector read by the chunks' unique key (`+account_id`): 161 → 17 MB (1.5 → 0.15 s), 343 → 197 MB
     (4.8 → 3.5 s).

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 24 threads, 59 GB RAM, NVMe (ext4), Linux 7.0. Shared: `tg serve` wrote to the store
  meanwhile and other agents ran; one-minute load 1.3–2.6.
- Store: the owner's `wirecat.db`, 9.41 GB (2,297,753 pages of 4 KB, 1 free), WAL mode. Nothing written.
- Builds: wcat 3.13.2 (cli-core 3.21.3), 3.15.1 (3.22.2), 3.15.2 (3.22.3), installed from npm.
- Cold: `posix_fadvise(DONTNEED)` on `wirecat.db*` before each run; bytes are the process tree's `read_bytes`.
- Queries: one two-word question, with and without `date>=2025-12-10` (the 12-12 page's query 1).

```sh
python3 -I cold.py '<words> date>=2025-12-10' 2 3.13.2=<old wcat> 3.15.2=wcat          # end to end
SPY_OUT=s.jsonl NODE_OPTIONS="--import ../search-all-cold-reads/spy.mjs" wcat search all '<words>' --compact
SPY_CAPTURE='^SELECT m.id FROM messages m JOIN chats|count\(\*\) AS n FROM chunks' SPY_OUT=c.jsonl NODE_OPTIONS=… wcat …
python3 -I replay.py keys <c.jsonl.capture> <seq> cold 2                              # old SQL against new
python3 -I replay.py chunks <c.jsonl.capture> <seq> cold 2
sqlite3 -readonly -csv <store> "select pageno, name, pagetype from dbstat where name='<table>'"   # page order
```

## Results

### End to end, cold

| Build | Query | Wall s | Read MB |
|---|---|---|---|
| 3.13.2 | with date | 10.8, 9.6 | 921, 935 |
| 3.15.2 | with date | 17.7, 31.2 | 1,895, 1,921 |
| 3.13.2 | without date | 13.4, 12.7 | 1,712, 1,302 |
| 3.15.2 | without date | 13.8, 23.3 | 1,782, 2,725 |

The owner's own runs without the date: 3.13.2 20.8 s / 1,175 MB and 13.4 s / 1,817 MB; 3.15.1 21.6–25.3 s /
2,222–2,842 MB; 3.15.2 20.8–22.8 s / 2,080–2,719 MB. Warm 3.7 s.

### Per statement, one cold run with date (spy, which adds its own time)

| Statement | 3.13.2 | 3.15.2 |
|---|---|---|
| int8 vector scans | 25 calls, 543 MB | 36 calls, 563 MB |
| Own-message keys (`from:me` plus the date) | — | **847 MB, 11.2 s**, 9,773 rows |
| Chunk count of those keys | — | 7 calls, 155 MB, 1.9 s |
| Their full vectors | — | 7 calls, 82–91 MB |
| Meaning inside the notes filter (full vectors) | 157 MB | gone (int8 since #3966) |
| All statements | 918 MB | 1,930 MB |

### The own lane's statements replayed, old SQL against new

Same parameters as captured, rows and their hash equal in every pair.

| Statement | Shipped | Chats first | Chats first, index named |
|---|---|---|---|
| Keys, `from:me` (17,027 rows), cold | 8.6–10.4 s, 865 MB | 0.33 s, 40 MB | 0.32 s, 40 MB |
| Keys, `from:me` plus date (9,773 rows), cold | 8.6–20.7 s, 855–865 MB | **18.0–31.2 s, 765 MB** | 0.32–0.33 s, 38–40 MB |
| Keys, `from:me`, warm | 0.36 s | | 0.01 s |

With a date SQLite led by the time index and read the rows again, so the index is named.

| Statement (17,027 keys) | Shipped, cold | `+account_id`, cold |
|---|---|---|
| Count of their chunks | 1.3–1.7 s, 161 MB | 0.15 s, 17 MB |
| Their full vectors (13,941 rows) | 4.8 s, 343 MB | 3.4–3.7 s, 197 MB |

### Page order on 2026-12-14 against 2026-12-12 (before the compact)

| Table | MB | In order now (12-12) | Pieces now (12-12) |
|---|---|---|---|
| int8 vector chunks (Gemma) | 880 (584) | 92% (77%) | 5,685 (2,533) |
| `messages` | 911 (826) | 80% (6%) | 4,032 (46,014) |
| `chunks` | 237 (213) | 83% (5%) | 8,864 (36,726) |
| `embeddings` | 3,052 (2,511) | 97% (67%) | 8,224 (83,773) |

## What it showed

- The 3.15 regression is the own-messages lane's first step, not the store: one statement read almost the whole
  `messages` table to list own messages, on every `search all` without `from:`/`to:`.
- An index that leads with the chat and holds `outgoing` already existed (store version 82). Leading by chats and
  naming it reads only those entries.
- Counting and reading a few thousand chunks by key went through the account index, so they read every chunk of the
  account. The unique `(chunkable_type, chunkable_id, position)` key answers them.

## What was not measured, and what is left

- End to end with the fix: it reaches wcat with the next cli-core release (a branch build may not open the owner's
  store). By the statements, a cold `search all` should read about 1 GB less.
- What is left in the own lane: about 200 MB and 3.5 s cold of full vectors to rank 14k own messages exactly, for a
  few slots on the page. Ranking them through the int8 index instead is a design decision, not made here.
- The 3.13.2 slowdown from 6–7 s to 10 s with the same bytes.
