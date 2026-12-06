# Search replay gate: the agents' own searches, replayed before each release

Built 2026-12-06. Synthetic data only: the v3 benchmark's invented person, her invented mail, chats, meetings,
documents, payments and calls. No real message, account or phone number: the call logs use the UK's fictional
`07700 900xxx` and `020 7946 0xxx` ranges, which is how this folder meets the repository's rule 5.

## Why it was run

On 2026-12-05 cli-core 3.14.6 added people found by meaning to `wcat search all` (cli-core #3758). That lane always
returns its best person, even at a cosine of about 0.2, and the page put every lane's best hit near the top. A person
card the query never named took a place on 340 of 620 replayed first pages, and pushed the tenth record (a mail, a
document, a meeting) to page 2. No test caught it: unit tests check one lane at a time, and the benchmark found it
only after a paid held-out round lost two questions. cli-core PR #3772 fixes the page.

The question: can a check that costs no model call, run before each cli-core and wcat release, catch that kind of
regression before it ships? The decision it feeds: whether cli-core and wcat call it from `bin/release`.

The idea is the search audit's IDEA-34. The owner ruled on 2026-12-06 that our tests and their steps may be public.

## What it does

1. **A slice of the v3 corpus** ([`slice/native/`](slice/native)): 2,000 of its 9,778 records, written by wcatbench in
   each tool's own export format (a Telegram export, a Gmail Takeout `.mbox`, Zoom `.vtt`, an Obsidian vault, Drive
   documents, a bank's CSV, an Android call log), with the import commands a user runs
   ([`imports.json`](slice/native/imports.json)). It holds the answer records of the dev, held-out 1 and held-out 2
   sessions and of the import audit, up to 12 records around each in its chat-day, mail thread or document chain
   (the look-alikes it must outrank), and records of every kind at random in the corpus's proportions.
2. **The calls** ([`slice/sessions.jsonl`](slice/sessions.jsonl)): every `wcat search all` call agents made in the
   v3 benchmark's dev round, as they typed them, and the import audit's 102 queries (a record's own words and a
   paraphrase). 144 sessions, 293 distinct calls, in four groups. Held-out sessions are not published: an agent's
   search often repeats its question's words, and held-out questions stay private.

   | group | sessions | what it is |
   |---|---|---|
   | dev-right | 34 | dev sessions the agent got right |
   | dev-wrong | 8 | dev sessions the agent got wrong (only those whose question has an answer) |
   | audit-exact | 51 | a random record searched by its own words |
   | audit-para | 51 | the same record searched by a paraphrase |

3. **The store** is built once by pinned tools ([`builder.json`](builder.json): wcat 3.10.33 and the benchmark's
   pins of tg, mail, files, zm, slk and wa), from those exports, then embedded until `wcat sync` has nothing left.
4. **Each build replays every call** on its own copy of the store, in one Node process (no agent, no model besides
   the local embedding model for the query). Pages are cached per build, so the last release replays once. A local
   wcat build is named by its commit, its `dist` and the cli-core it loads (version and `dist`), so relinking cli-core
   replays again.
5. **The check** ([`THRESHOLDS.md`](THRESHOLDS.md), committed before the first run) compares the candidate with the
   baseline and exits 1 when one rule fails.

| # | Check | Fails when |
|---|---|---|
| 1 | Pages with a person card the query did not name | over 5% of the candidate's pages |
| 2 | Sessions with an answer record on a replayed page, per group | more than 1 fewer than the baseline |
| 3 | The same, all groups | fewer than the baseline |
| 4 | Calls that end in an error | more than the baseline |
| 5 | `--compact` pages over 12,288 bytes | more than the baseline |
| 6 | Sessions with an answer on page 1 of one of their first 1, 2, 3 calls | more than 1 fewer, for any of the three |
| 7 | Sessions with an older and a newer answer record whose newest was on page 1 of one of their first 3 calls | any lost |

Checks 6 and 7 were added on the night of the first runs ([amendment](THRESHOLDS.md#amendment-1-2026-12-06-0455-cet-first-calls-and-the-newest-record)):
counting an answer seen in any call hid a correction that cli-core 3.15.1 pushed off page 1
([cli-core #3779](https://github.com/WireCatLabs/cli-core/issues/3779)). Agents stop after a few calls and take the
latest record as true, so the first calls and the newest record are what decide an answer.

An answer counts as seen when the page names it (file name, thread or message id, its minute when no other record
has it) or shows 6 of its words in a row that no other corpus record holds: the v3 benchmark's strict rule, with the
marks saved in [`slice/answers.json`](slice/answers.json).

## Setup

- AMD Ryzen AI 9 HX 470, Linux 7.0, Node v24.19.0, Python 3.14, embeddinggemma (wcat's default, local, q4).
- Store: built with `TZ=UTC`, replays with `TZ=Europe/London`, a moved `HOME` and `DBUS_SESSION_BUS_ADDRESS=disabled:`
  (no keyring, no sign-in). `PATH` holds the pinned tools first, then Node's folder and `/usr/bin:/bin`.
- The clock is not frozen. The sessions ran on 30 Nov 2026; the replays on 6 Dec 2026. Pages are cached per store,
  day and build, so both builds of one comparison replay on the same day.
- One worker, `nice -n 15`, behind the machine's shared heavy-command lock, while a benchmark and other sessions ran
  (load average 30 to 90). Call times below are from that machine state.
- The commands, as run from `performance/search/replay-gate/` (`bin/search-replay-gate` runs the same script):

  ```sh
  heavy nice -n 15 python3 gate.py run --baseline 3.10.31 --candidate 3.10.33 \
    --models <a WireCat models folder> --engines <a WireCat engines folder with unpdf>
  heavy nice -n 15 python3 gate.py run --baseline 3.10.33 --candidate /abs/path/to/wirecat --models … --engines …
  heavy nice -n 15 python3 gate.py run --baseline 3.10.31 --candidate /abs/path/to/wirecat --models … --engines …
  ```

  `--models` hard-links the benchmark's copy of the embedding model instead of downloading it; a gate run only reads
  it. `--engines` gives files-cli its PDF reader with no download.

- **The fixed build differs from the plan.** THRESHOLDS.md planned wcat 3.10.33 with cli-core #3772 put in its place.
  The PR's worktree was removed after the merge, and wcat 3.10.33 refuses the released cli-core 3.15.1 that carries
  #3772 (`provider shell search differs from its reviewed shared contract overrides`: every call errored, which the
  gate now reports as an error, exit 3). So the fixed build is wirecat `main` at `033f5007` (#1075, "a fair search
  all page with cli-core 3.15.1"), built locally; its lockfile loads cli-core 3.15.1-dev, which holds #3772.
- Store: 154 import commands in 217 s, then conversations and `wcat sync` until nothing was left, about 30 minutes in
  all on the loaded machine; the database is 105 MB. A replay of the 293 calls took 8 to 20 minutes per build (median
  1.7 to 3.5 s per call).

## Results

Each report is in [`results/`](results). Sessions are counted out of 144; a page is one replayed call (293).

| check | 3.10.31 → 3.10.33 ([1](results/1-bad-build.md)) | 3.10.33 → main ([2](results/2-fixed-build.md)) | 3.10.31 → main ([3](results/3-fixed-vs-last-good.md)) |
|---|---|---|---|
| 1 pages with a person card the query did not name | 3 → **144 (49%)** | 144 → 10 (3.4%) | 3 → 10 (3.4%) |
| 2 answer seen, dev-right (34) | 31 → 30 | 30 → 34 | 31 → 34 |
| 2 answer seen, dev-wrong (8) | 8 → 8 | 8 → 8 | 8 → 8 |
| 2 answer seen, audit-exact (51) | 48 → 48 | 48 → **46** | 48 → **46** |
| 2 answer seen, audit-para (51) | 38 → **36** | 36 → 38 | 38 → 38 |
| 3 answer seen, all groups | 125 → **122** | 122 → 126 | 125 → 126 |
| 4 calls that end in an error | 0 → 0 | 0 → 0 | 0 → 0 |
| 5 pages over 12,288 bytes | 0 → 0 | 0 → 0 | 0 → 0 |
| 6 answer seen in the first 1 / 2 / 3 calls | 117/122/123 → **114/119/119** | 114/119/119 → 124/124/125 | 117/122/123 → 124/124/125 |
| 7 newest of 2+ answer records seen in the first 3 calls, lost (27 sessions) | 0 | **3** | **3** |
| **gate** | **fail** | **fail** | **fail** |

Bold marks a failed check.

## What it showed

- **The gate catches the regression it was built for, on 2,000 records.** wcat 3.10.33 (cli-core 3.14.8) puts a
  person card the query never named on 144 of 293 first pages, against 3 for 3.10.31. Answer records reached fewer
  pages too, in the first call and over the session. The slice did not have to grow.
- **The fix removes it and gains answers.** wcat `main` with #3772 brings those pages down to 10. It shows an answer
  record in the first call of 124 sessions instead of 114, and the dev sessions that were right see their answer in
  34 of 34 instead of 30.
- **The fix still fails the gate, for two real losses.**
  - Check 7: one dev question (three sessions, one per contestant row) loses its newest answer record from the first
    three calls. That record is a chat message that corrects an older record. This matches
    [cli-core #3779](https://github.com/WireCatLabs/cli-core/issues/3779), open: on broad queries the fair page can
    push a source's newest record off page 1 while an older one stays.
  - Check 2: two audit-exact sessions, each searched by its own record's words, lose that record from page 1 (a mail
    and a meeting transcript). The same run gains two audit-para sessions.
- The run measured cli-core 3.15.1-dev from wirecat `main`'s lockfile; the released 3.15.1 holds the same #3772, so
  both losses most likely shipped (not replayed on 3.15.1 itself). So acceptance run 2 did not pass as
  THRESHOLDS.md planned: the fix is better on checks 1, 3 and 6 and worse on 2 and 7. The thresholds
  stay as written. When #3779 is fixed, run 2 is the run to repeat.
- **Totals hide it.** Over the first 3 calls the fix shows the newest answer record in 119 sessions against 116, yet
  it loses the three sessions above. Check 7 counts losses, not totals.

## How cli-core and wcat call it

`bin/search-replay-gate` in this repository. Before publishing, from a cli-testing checkout:

- cli-core: build, link it into a wcat `main` checkout, build that, then
  `bin/search-replay-gate run --candidate <that wcat checkout>`. `--cli-core` puts a cli-core under a released wcat
  instead, but a wcat refuses a cli-core whose shared contract changed since its release (every call errors, the gate
  exits 3).
- wcat: build, then `bin/search-replay-gate run --candidate <this checkout>`.

The baseline defaults to the latest wcat on npm; only exact versions are taken. A build is named by a hash of its
built `dist/`, so a rebuild under the same commit replays again. Exit 0 = pass, 1 = fail (the report names the
check), 2 = bad arguments, 3 = error (a failed import, a page format the gate cannot read, a store sync that never
ends).
The first run on a machine downloads the pinned tools (about 70 MB per wcat) and the embedding model (about 260 MB,
or `--models` hard-links a WireCat models folder), and builds the store (about 30 minutes on a loaded machine).
After that a release replays only the candidate (8 to 20 minutes with one worker), plus the baseline once a day.
It runs on the release machine, not in GitHub Actions: the queue is shared by every WireCat repository,
and the model download would run on every release.

## What it does not measure

- **Answers and the agent's framing.** It counts whether the answer record is on a page, not whether an agent would
  answer. A replay does not see how the skill and the page frame the search for the agent: the next query, when to
  stop, what to trust. On the same night a rewrite of wcat's skill changed no replayed page, so it passed any replay,
  and still lost answers in live agent sessions. Skill and output-wording changes need an agent run, not this gate.
  An agent also searches again with other words; the gate replays only the words agents used once.
- **Crowding by one kind** is reported, not gated: wcat prints no score, so a page held by one kind because only
  that kind is near cannot be told from an unfair page.
- **Import changes.** The store is built by the pinned tools, so a candidate's import or embedding change is not
  in it. The search audit's fixture test (one record per kind, one sync, a vector per kind) belongs in cli-core and
  wcat's own suites.
- **The rival tools, call time, and the bundled `wcat-wirecat` binary.** The replay loads wcat's `dist/program.js`
  with cli-core from `node_modules`, which is what the bundle is built from.
- **Held-out sessions.** Held-out 1 and 2 chose part of the slice's records, but their calls and answers are not
  published and not replayed here, so the public gate does not see the sessions where the fix showed most (on the
  full store, failed held-out sessions with the answer on a page rose from 10 to 18 of 27; that run is private and
  not in this folder). Held-out set 3, unans-1 and the sealed keys are not read. A record of the slice may still be
  evidence for a held-out-3 question: the filler is random over the corpus, and the sealed keys were not opened to
  exclude them.
- **A regression that has shipped.** The default baseline is the last wcat on npm. Once a release carries a loss, it
  becomes the baseline and the gate stops naming that loss. Pass `--baseline <last good version>` until it is fixed.

## Files

- [`gate.py`](gate.py): the gate (standard library only); [`runner.mjs`](runner.mjs): the replay in one Node process.
- [`THRESHOLDS.md`](THRESHOLDS.md): the pass rule; [`builder.json`](builder.json): the pinned store builder.
- [`make_slice.py`](make_slice.py): rebuilds `slice/` from the benchmark's local files, to grow or change it.
- [`results/`](results): the reports of the acceptance runs.
