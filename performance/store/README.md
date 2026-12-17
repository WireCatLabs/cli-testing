# Store

Measurements of the SQLite store that tg-cli, max-cli, memo and drive share through cli-core.

- [folded-filters](folded-filters/README.md) — list filters on names in any script: `lower()` against a stored
  `fold()`ed copy (2026-10-14).
- [stored-chat-ids](stored-chat-ids/README.md) — reading every chat id of one account in one call, as
  `storedChats` gets them (2026-10-19).
- [rekey-batch](rekey-batch/README.md) — the first `serve` after upgrading re-keys every phone-form chat: how long,
  and how long it keeps other commands from the write lock (2026-10-19).
- [lock-hold](lock-hold/README.md) — which writer holds the shared write lock: one mail save per transaction costs
  about 300 ms once it queues text, and slices of 50 fix the wait (2026-10-31).
  [tracker-sync](lock-hold/tracker-sync/README.md): a synthetic 30,000-row tracker sync against the wcat timer's
  steps. Write bodies took at most 35 ms and drained nothing, the long parts were `COMMIT` (up to 1.9 s on a loaded
  machine), and the second process was never refused, so the fix went to the timer's side (2026-12-05).
  [drop-gone](lock-hold/drop-gone/README.md): the embed step's sweep of gone messages held the lock 13.8 s on the
  owner's store in one write; in pages read without the lock and writes of 500 it holds 26 to 51 ms per write on
  300,000 synthetic chunks, where the old sweep held 0.5 to 0.6 s (2026-12-07).
  [commit-under-lock](lock-hold/commit-under-lock/README.md): with `synchronous = FULL` a commit syncs the WAL under
  the lock; on a slow disk that held it 2.7 s and kept a second process waiting 4.4 s, with `NORMAL` 123 ms. On a fast
  disk the difference was gone (2026-12-07).
  [people-kinds](lock-hold/people-kinds/README.md): the people kinds pass held the lock 18.9 s on the owner's store in
  one write. Worked out without the lock and kept in writes of at most 500 people and about 5,000 rows, its longest
  write on 60,000 synthetic people fell from 0.6 to 2.2 s to 83 to 522 ms, and on a store another process writes to
  every 50 ms the pass still finishes in one go (2026-12-09).
- [lock-gap](lock-gap/README.md) — how big a gap between a writer's transactions lets another process's write in:
  none fails even a 1 ms retry, 2 ms lets in both kinds of wait (2026-10-31).
- [table-sizes](table-sizes/README.md) — row counts, table sizes and integrity checks for the desktop app's Storage
  page: which can be live (2026-10-25).
- [gcal-baseline](../calendar/gcal-baseline/README.md#3-sync-without-the-network-resultssync-json) — the `node:sqlite` driver prepares every
  statement again on each call. A per-connection cache made a calendar sync 3–5 times faster (2026-10-30).
- [records-import-sheets](records-import-sheets/README.md) — the first real import of two payment spreadsheets into
  memo's records store: split payments needed a per-link amount, and 7 of 7 totals matched the sheets (2026-11-05).
- [integrity](integrity/README.md) — a harness that damages a synthetic store on purpose: T1 rebuilds the
  2026-11-06 damage (a second open in a live process) on cli-core 0.593.0, and 0.608.0 survives it; only the older
  `sqlite3` shell's close deleted the WAL; `store recover run` makes a sound file from each broken store but cannot
  bring back rows the damage destroyed. Its [What can happen again](integrity/README.md#what-can-happen-again)
  lists the risks that remain after the fix (2026-11-08). S4 adds T2 to T16, P2 and role writers for tg, mail and
  memo: nothing a CLI does broke cli-core 0.611.0; deleting `-shm`, swapping `-wal` and a sync client did; `store
  recover run` lost 50 to 300 committed rows in each of 6 recoveries and reported them in none (BUG-627) (2026-11-08).
  [refill.mjs](integrity/README.md#refillmjs-ordinary-syncs-after-the-recovery): once the recovery marks what was held
  from a day before the last passing deep check as not fetched, one ordinary sync brought back all 291 messages a hole
  took; on 0.613.0, 200 were still missing after 25 syncs.
  [S5](integrity/README.md#s5-what-the-store-write-events-cost): a `store.write` run event per committed transaction
  and table costs 0 to 3 % on writes shaped like the CLIs', about 50 µs per event written, bounded at about 5 ms a run
  by summing past 100 events (2026-11-09).
- [records-jsonl-stream](records-jsonl-stream/README.md) — the streaming JSONL records import (cli-core 0.612.0),
  1,000 to 300,000 synthetic business records: peak memory levels off at 340–365 MB from 100,000 records while the
  file triples, so large imports need no chunking advice for memory (2026-11-08).
- [relationship-override-lookup](relationship-override-lookup/README.md) — `relationships list include:ended` took
  325 s on the owner's store: the override check read every link of a person on 25,857 deals for each row. Repeating
  the relationship key's index condition makes it 0.2 s (2026-11-09).
- [project-activity](project-activity/README.md) — every project's linked chats, messages in a window and busiest
  chats in one read, at the owner's scale: 2 ms for 30 days, 31 ms for all time (2026-11-10).
- [vector-purge](vector-purge/README.md) — dropping a rebuild's old vectors: the purge's two lookups by their index,
  a forum rebuild from 889 s to 52 s (2026-11-18).
- [sync-growth](sync-growth/README.md) — a history sync that slowed from 75 to 7 messages/s as the chat grew: one
  thread-link scan per message, now one per page (2026-11-25).
- [commit-cost](commit-cost/README.md) — one store commit with WAL and synchronous FULL costs 3 to 5 ms, or 140 to
  225 ms while other programs write to the disk; NORMAL costs 0.1 to 0.25 ms either way (2026-11-26).
- [serve-memory](serve-memory/README.md) — what `tg serve` keeps in memory: the owner's 900 MB is V8 heap, not
  SQLite and not a leak, and on synthetic stores of 10,000 to 300,000 messages serve stays at 260 to 340 MB. A people
  pass over 131,000 stale people lifted it from 139 to 506 MB. Read 5,000 at a time it lifts it to 284 MB (2026-12-17).
- [message-vector-scan](message-vector-scan/README.md) — finding the messages that need a vector: a scan of every
  message took 37 s per run on 300,000 synthetic messages, reading only new and edited ones 3 s; a 100,000-message
  chat takes 126 s to rebuild (2026-12-09).
