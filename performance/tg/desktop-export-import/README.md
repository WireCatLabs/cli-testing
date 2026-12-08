# Importing a Telegram Desktop export of any size

## Why it was run

A user ran `tg <profile> import result.json` on their first full Telegram Desktop archive: 639 MB, about 954,000
messages. tg refused it. tg 0.144.9 read the whole file with one `JSON.parse` and refused any export over 256 MB.
The fix in [tg-cli #980](https://github.com/WireCatLabs/tg-cli/pull/980) reads the file as a stream instead.

The question: can one command import an export of any size with bounded memory, and leave the same rows in the
store as the old path? The answer fed the decision to ship the streaming import.

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 59 GB RAM, NVMe disk, Linux 7.0, Node 24.19.0. Other jobs shared the
  machine during the runs.
- Old path: tg-cli 0.144.9 (`main` at `f1ef68a4`). New path: the branch `fix/stream-desktop-export` at `89fef392`
  (tg-cli #980), with `@streamparser/json` 0.0.26. Both ran on `@wirecat/cli-core` 3.17.5-dev, the development build of 3.17.5
  that tg-cli's `pnpm-workspace.yaml` override pins for its own builds and tests. The override is not published:
  tg 0.144.10 on npm depends on cli-core 3.17.5.
- The new path reads the file twice. A check pass reads it once and counts chats and messages. The import pass then
  parses one message at a time (`keepStack: false`) and saves batches of 1000 through the same import code as
  before. `import` is a long command in cli-core (`runsLong`). In tg 0.144.10 its default limit was 5 minutes, so a
  full archive needed `--timeout 30m`. Since tg 0.144.11 (cli-core 3.17.7, `runsLong(command, { limitMs })`)
  `import` declares its own 60 minutes, and a first import of a full archive needs no flag.
- Data: synthetic only, written from scratch, deterministic. [`gen-export.mjs`](gen-export.mjs) writes a Telegram
  Desktop JSON export with 13 chats and 923,050 messages: a 290,000-message public supergroup, saved messages, a
  personal chat whose last message comes from a channel, a basic group, a bot chat, two private supergroups (their
  first 100 message ids are negative, as for messages from before a group became a supergroup), a chat of an
  unknown type, a chat with no messages, a channel and two left chats. Texts mix Latin, Cyrillic, emoji and CJK;
  about 15% of messages carry a photo, file, sticker, poll or contact. `whole` writes one 687 MiB file (720.6 MB);
  `split` writes the same chats as 4 full exports of 215, 118, 128 and 225 MiB.
- Harness: [`tg-import-bench.test.ts`](tg-import-bench.test.ts) is a vitest file that runs inside a tg-cli checkout.
  It calls tg's own `run()` with the scripted adapter: no sign-in, no network, a temporary store and an in-memory
  keyring. It runs `tg personal import <file> --yes --json --timeout 60m` once per file, all in one test worker, and
  prints the time, the exit code and `process.resourceUsage().maxRSS`. That is the worker's peak so far, not each
  import's own peak: it includes vitest, tg and SQLite, and it never goes down between files.
- Store check: [`hash.mjs`](hash.mjs) hashes what an import left in the store (chats, messages, attachments,
  identities, chat revisions) without row ids or times that change on every run, and counts the rows of every
  table.
- The parser figures (no store) came from a short script that is not kept here: it ran the same parser over one
  part and printed time and peak RSS.

```sh
node performance/tg/desktop-export-import/gen-export.mjs split <scratch>/split
node performance/tg/desktop-export-import/gen-export.mjs whole <scratch>/whole
cp performance/tg/desktop-export-import/tg-import-bench.test.ts <tg-cli checkout>/src/bench-import.tmp.test.ts
cd <tg-cli checkout>
BENCH_WORK=<scratch>/old BENCH_FILES=<scratch>/split/part1.json,<scratch>/split/part2.json,<scratch>/split/part3.json,<scratch>/split/part4.json \
  pnpm exec vitest run src/bench-import.tmp.test.ts
BENCH_WORK=<scratch>/new BENCH_FILES=<scratch>/whole/whole.json,<scratch>/whole/whole.json \
  pnpm exec vitest run src/bench-import.tmp.test.ts
node <path>/hash.mjs <scratch>/old/messages.db
node <path>/hash.mjs <scratch>/new/messages.db
```

The old path ran on the 4 parts, because it refuses the whole file. The new path ran on the whole file, then
imported the same file again. Raw lines: [`results/runs.jsonl`](results/runs.jsonl); store hashes:
[`results/old-split.hash.json`](results/old-split.hash.json) and
[`results/new-whole.hash.json`](results/new-whole.hash.json).

## Results

| Run | File | Time | Worker peak RSS so far |
|---|---:|---:|---:|
| Old, part 1 | 215 MiB | 105 s | 1,289 MB |
| Old, part 2 | 118 MiB | 74 s | 1,620 MB |
| Old, part 3 | 128 MiB | 58 s | 1,620 MB |
| Old, part 4 | 225 MiB | 132 s | 1,760 MB |
| **Old, 4 commands** | 687 MiB | **369 s** | **1,760 MB** |
| **New, one command** | 687 MiB | **364 s** (check pass about 30 s of it) | **574 MB** |
| New, the same file again | 687 MiB | 238 s | 575 MB |

The new import: 12 chats, 875,905 messages saved; skipped 46,802 service messages, 293 messages from before a group
became a supergroup, and the 50 messages of the chat of unknown type. It printed 34 progress lines, about one every
10 s. The second import saved 0 new messages and reported 875,905 unchanged.

The same store, old path on 4 parts against new path on one file:

| Table | Rows | Hash |
|---|---:|---|
| chats | 12 | identical |
| messages | 875,905 | identical |
| attachments | 129,001 | identical |
| identities | 177 | identical |
| chat_revisions | 0 | identical |

Row counts differed only in background search tables, filled after the import by later work: `mention_pending`,
`mentions`, `message_stems`, `message_stems_pending` and `search_terms`.

The parser alone, with no store: 5.8 s and 89 MB peak RSS over the 225 MiB part, 3.3 s and 87 MB over the 118 MiB
part. With container paths (`$.*` and `$.*.list.*`) instead of message paths, the same parser kept every message: it
reached 536 MB RSS, and ran out of memory under a 200 MB heap limit.

The streaming build before `import` was marked as a long command stopped every part at 30 s with exit code 9
(4 of 4 runs in `results/runs.jsonl`).

## What it showed

- **One command imports the whole export with bounded memory.** The old path needed 4 commands and its worker
  reached 1,760 MB. The new path imported the 687 MiB file in one command at 574 MB, including vitest and SQLite.
  The parser alone stays at 87 to 89 MB whether the file is 118 or 225 MiB.
- **It is not faster.** 364 s for one command against 369 s for four. The check pass costs about 30 s of that.
- **The rows are the same.** Chats, messages, attachments and identities hash the same. I think the differences in
  the background search tables come from how far background indexing got: there were 4 command runs against 1.
  This was not checked.
- **`keepStack: false` drops a value only when nothing around it is emitted.** With paths that select whole
  containers, every child stays in memory until the container is emitted. The
  [`@streamparser/json` README](https://github.com/juanjodiaz/streamparser-json/blob/main/packages/plainjs/README.md)
  describes this: it keeps properties in the parent when some ancestor will be emitted. So the parser selects each
  message, not each chat.
- **The old path never hit its own deadline.** cli-core gives an ordinary command 30 s. The old imports ran 58 to
  132 s and finished. I think one `JSON.parse` and synchronous SQLite writes never gave the event loop a turn, so the
  deadline timer could not fire. Streaming reads do give it a turn, so the first streaming build was cut at 30 s.
  Marking `import` as long fixed that. The cause is inferred from the runs, not traced in the code.

## Not measured

- The user's real 639 MB archive. The owner's data was never used.
- Windows and macOS.
- A cold disk cache: each file had just been written.
- The new path on the 4 parts. Only old-on-parts against new-on-whole.
- The memory of an import alone, outside vitest. The RSS column includes the test runner.
