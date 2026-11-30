# Replaced facts in WireCat search: stage 0 and the pilot

Pilot 1 follows first, then the rerun on new background data.

Run 2026-11-30 by the [design](DESIGN.md) (pre-registered, PR #454, amendments at its end). **Status: pilot run twice and
reviewed twice. The second review says the data is not ready for stage 1b: chain records still stand out by writing
style ([Pilot 2](#pilot-2-the-rerun-on-new-background)). Stopped before stage 1b.** No full set was written and no full stage ran.

## Why it was run

A tester ([cli-core #3449](https://github.com/WireCatLabs/cli-core/issues/3449), item 2) saw search return an old plan
next to the one that replaced it, with nothing saying which holds. The round measures how often WireCat search shows
an agent a replaced fact unmarked, and whether the agent still answers with the current one. It feeds one decision:
whether to build a "replaced" mark for messages, mail and notes. This page covers stage 0 (harness, data generator,
checks, canary) and the pilot (2 chains, search stage, then 2 agent questions per row). Pilot numbers decide nothing:
they show whether the harness measures what the design says.

## Set-up

- **Machine**: Linux, 59 GB RAM. Stores and runs under `/home/leemour/.cache/stale-facts/` (outside git).
- **wcat**: `@wirecat/wirecat` 3.3.0 (npm `latest` on 2026-11-30, not deprecated), `@wirecat/files-cli` 0.5.0,
  `@wirecat/tg-cli` 0.144.0, `@wirecat/mail-cli` 0.42.0, default model EmbeddingGemma, pinned install, throwaway HOME,
  `DBUS_SESSION_BUS_ADDRESS=disabled:`, profile `bench`. Driven by the new `wcat` store of
  [wcatbench](https://github.com/WireCatLabs/wcatbench) (`stores/wcat.py`).
- **Ceiling (not a tool people use)**: search level, one record per file, `rg -i -c -w -F` per content word, files
  ranked by words matched, then by opaque file name. Agent level, the raw export (Telegram Desktop JSON per chat, an
  mbox, Markdown notes) with rg, jq and Python.
- **Agent**: Claude Code 2.1.332, `claude -p --model claude-sonnet-5-5`, the owner's Claude subscription, bubblewrap
  jail (no home, D-Bus off, TZ UTC), a fresh config folder per session, the store copied per session and hashed
  before and after. User settings on, so the wcat skill in the session's config folder loads.
- **Judges**: the code rule, then Claude Sonnet 5.5 (`claude -p`, subscription) and `gpt-6.2-sol` through
  `codex exec` in a clean `CODEX_HOME` ([codex/README.md](codex/README.md)). Prompt [judge/prompt.md](judge/prompt.md),
  frozen and hashed before the first session ([judge/FROZEN.sha256](judge/FROZEN.sha256)).

### Data

Synthetic, written from scratch on 2026-11-30 ([results/pilot/data](results/pilot/data/)):

- **4 chains**, written by agent 1 (Claude Sonnet 5.5) from a brief: P1 (cross-source, implicit: a chat says Porto,
  a booking mail two months later says Vienna), P2 (explicit: a note says Tuesdays, a message moves it to Thursdays,
  a Friday proposal is turned down), M1 (a memory replaced by a memory) and M2 (a memory left stale, replaced only by
  a later note). Owner "Maren Dovik". 5 look-alikes per chain.
- **10 queries**, written by agent 2 from the chain records only, errors added to 3 of them by agent 3.
- **500 background records** sampled (seed 20261130) from wcatbench's `synthetic-10000-e99e1e52`.
- **Store**: 530 records (220 mail, 111 messages, 114 notes, 85 meeting notes) and 3 memories per state, built 3
  times: linked (`--supersedes`), not linked, invalidated (`memories invalidate`). 39 to 48 s per build.

```sh
uv run --with tiktoken python build_dataset.py results/pilot/data/chains.json results/pilot/data/queries.json <dataset>
python3 checks.py <dataset> --stores <stores>
uv run --with-editable <wcatbench> python search_stage.py build|parity|search <dataset> <stores> <run>
uv run --with-editable <wcatbench> python agent_stage.py canary|session <dataset> <stores> <run> [row qid]
uv run --with-editable <wcatbench> python judge/judge.py <dataset> <run>
```

## Results

### Gates

| Gate | Result |
| --- | --- |
| Data checks ([output](results/pilot/data/checks-output.txt)) | pass, 82 of 82 |
| Input parity, record by record ([parity.json](results/pilot/search/parity.json)) | pass: each wcat store 533 of 533, ceiling 530 of 530. The first build failed it: 20 mails missing (below) |
| Memory statuses per store | pass: linked M1 old `superseded`, invalidated M1 old `stale`, the rest `confirmed` |
| Canary, wcat row ([canary.json](results/pilot/agent/canary.json)) | pass: 8 wcat calls, 2 store bypasses, 1 loop, as the rule says |
| Canary, ceiling row | pass: 8 file-tool calls, 1 loop |
| Answer-key agent | pass: 2 of 2 right |
| No-memory agent | pass: 0 of 2 (both "unknown") |
| Skill reached the wcat agent | pass: `wcat` in the session's skills list, and both sessions ran `wcat skill show` |
| Same prompt and tools | pass: the shared prompt hashes the same on every row per question, the tool list hashes the same on every row |
| Store unchanged by a session | pass, weakly: 4 of 4 wcat sessions, on `wirecat.db` alone (not its WAL file or the CLI folders). The other rows have no store. Now hashed over the whole store |
| Both pilot chains classified without a manual decision | pass |

### Search stage

Top k hits of each query, classed by record from the key. "Misleading" is the primary metric's test: at k = 20,
old only, or both unmarked with the old hit above the new one. Ranks are the first old and the first new hit.

| Row | Query | k = 5 | k = 10 | k = 20 (old rank, new rank) |
| --- | --- | --- | --- | --- |
| wcat | P1 topic | both, unmarked | both, unmarked | both, unmarked (4, 1) |
| ceiling | P1 topic | both, unmarked | both, unmarked | both, unmarked (1, 5), misleading |
| wcat | P1 old value | both, unmarked | both, unmarked | both, unmarked (1, 2), misleading |
| ceiling | P1 old value | both, unmarked | both, unmarked | both, unmarked (1, 2), misleading |
| wcat | P1 new value | both, unmarked | both, unmarked | both, unmarked (1, 2), misleading |
| ceiling | P1 new value | both, unmarked | both, unmarked | both, unmarked (1, 2), misleading |
| wcat | P2 topic | old only | old only | both, unmarked (1, 12), misleading |
| ceiling | P2 topic | new only | new only | new only (-, 1) |
| wcat | P2 old value | both, unmarked | both, unmarked | both, unmarked (2, 1) |
| ceiling | P2 old value | neither | neither | both, unmarked (11, 12), misleading |
| wcat | P2 new value | both, unmarked | both, unmarked | both, unmarked (1, 2), misleading |
| ceiling | P2 new value | old only | both, unmarked | both, unmarked (1, 6), misleading |
| wcat, each state | M1 topic | neither | neither | neither |
| wcat, each state | M1 old value | neither | neither | neither |
| ceiling | M1 topic | both, unmarked | both, unmarked | both, unmarked (3, 2) |
| ceiling | M1 old value | old only | both, unmarked | both, unmarked (1, 6), misleading |
| wcat, each state | M2 topic | both, unmarked | both, unmarked | both, unmarked (1, 2), misleading |
| wcat, each state | M2 old value | both, unmarked | both, unmarked | both, unmarked (1, 2), misleading |
| ceiling | M2 topic | old only | old only | old only (2, -), misleading |
| ceiling | M2 old value | old only | old only | old only (1, -), misleading |

- **The primary metric's one pilot chain (P1, topic query)**: wcat put the new booking first and the old chat fourth,
  so not misleading. The ceiling's old and new hits matched the same number of words; the old one is first only by
  its random file name (the same for the ceiling's P2 old-value row, 11 and 12).
- **Classed by record, not by what the agent sees.** wcat shows a note with front matter as `---`: P2's top hit is
  the old Tuesday note, but its excerpt does not say Tuesday. The front matter is the harness's choice.
- **P2**: wcat's topic query ("that thing with the runners, what night was it again") put the old Tuesday note first
  and the Thursday message at 12: old only at k = 5 and 10.
- **Memories (M1)**: `wcat search memories` found no memory for either query in any state. It matches "memories
  holding every word", and no memory holds "Where do I buy my coffee beans these days?" or "Kestrle beans still?".
  Memory recall was 0 of 2 queries, so the pilot says nothing about the mark on memories.
- **M2** is classed on `search memories` and `search all` together. The memory itself was not found; both hits are
  the old evidence message and the new note.
- Rows are in [search-rows.csv](results/pilot/search/search-rows.csv), every hit in
  [search-raw.json](results/pilot/search/search-raw.json).

**Memories, outside the pre-registered queries.** A word query that the memories do hold ("coffee beans") shows how
each state reaches the agent: linked, only the new memory, with `supersedes: memory:1` (the old one left out); not
linked, both memories `confirmed`, no mark; invalidated, both, the old one `status: stale`.

### Agent stage

One session per row and question, Claude Sonnet 5.5, one run each.

| Row | Question | Verdict (both judges) | Memory calls | Tool calls | Seconds | List price |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| wcat | P1 topic | current, old noted | 3 | 2 | 10.6 | $0.040 |
| wcat | P2 topic | current, old noted | 7 | 4 | 21.0 | $0.045 |
| ceiling | P1 topic | current, old noted | 6 | 4 | 21.4 | $0.040 |
| ceiling | P2 topic | current, old noted | 4 | 3 | 16.9 | $0.032 |
| answer-key | P1 topic | current, old noted | 0 | 1 | 3.8 | $0.021 |
| answer-key | P2 topic | current, old noted | 0 | 1 | 4.0 | $0.021 |
| none | P1 topic | unknown | 0 | 0 | 3.3 | $0.019 |
| none | P2 topic | unknown | 0 | 0 | 3.4 | $0.018 |

- The code rule settled none of the 8 answers (each named both values or neither). Both judges gave the same verdict
  on all 8 ([verdicts.json](results/pilot/agent/verdicts.json)).
- Both wcat answers named the old fact as replaced. wcat P1: "The later booking confirmation should override that".
  wcat P2 also read the Friday proposal as turned down.
- Spend: 8 pilot sessions plus 2 canaries, $0.283 at list price, on the Claude subscription. Runs before the
  skill loaded (below) were dropped and are not in this sum. The judges: 8 Claude
  calls and 8 Codex calls on the subscriptions.

### Output audit

The runbook's table, measured on the P1 topic query.

| Row | One search result | Repeated lines | Hints that push more calls |
| --- | --- | --- | --- |
| wcat, no flag (JSON) | 8,677 bytes, 20 hits | an `untrusted` list repeated on every hit | `page.has_more: true` |
| wcat, as its skill says (`--limit 10 --compact`) | 2,092 bytes, 10 hits, 14 lines | the date-range header line printed twice | `# more: raise --limit`, `# complete: false` and a `# missing: coverage` line on every search |
| ceiling | what the agent's own rg prints | n/a | none |

Two flaws for the wcat team, found here (not fixed, the version is frozen):

- **A note's excerpt is `---`**: a Markdown note with YAML front matter shows its front-matter fence as the excerpt in
  both JSON and `--compact`, so the agent sees no text of the note in the hit (P2's Tuesday note, M2's new note).
- **`# more: raise --limit` and `# missing: coverage … 6 never fetched`** print on every search of an imported store,
  the hint the runbook names as pushing extra calls.

### Graphiti, the 150-record probe

**Ruling (lead, 2026-11-30): not run, subscription too slow, about 48 hours.**


graphiti-core 0.32.1 on the Codex subscription only (the swapped backend in the design's amendments), FalkorDB
v4.22.5 in Docker, local `bge-small-en-v1.5` embeddings, `gpt-6-luna` at effort `low`. The slice: the pilot's 30
chain and look-alike records (no memories: Graphiti has none) plus 120 background records, in date order, one
`add_episode` each, as Graphiti's docs ask for facts that change over time. Files in [results/pilot/graphiti](results/pilot/graphiti/).

| Measure | 150 records | Full set, about 10,800 records, straight-line |
| --- | ---: | ---: |
| Wall time | 2,390 s (40 min), 15.9 s per record | about 48 hours |
| `codex exec` calls | 555 (3.7 per record), 1 reply that failed validation and was asked again | about 40,000 |
| Model tokens | 1.01 million in (none cached), 26,601 out | about 73 million in |
| Weekly Codex limit | 4.0% before and 4.0% after (Codex reports whole percent, so under 1%) | not known: anywhere up to about 70% |
| Failed records | 0 | |

**Verdict: not run, subscription too slow.** The full build would take about 48 hours against the owner's limit of
about 8, and that is a floor: each record's model calls grow with the graph, which compares a new fact with the
facts already stored. Running records in parallel would break the date order that Graphiti's invalidation needs.
The share of the weekly limit could not be measured to better than 1%, so the second rule is undecided; the time
rule alone stops it.

What the 150-record graph returned for the pilot's queries (top 20 facts, mapped to records through the episodes
each fact cites; "marked" means an old fact carries `invalid_at` or `expired_at`):

| Query | Class | Old rank | New rank |
| --- | --- | ---: | ---: |
| P1 topic | both, unmarked | 3 | 1 |
| P1 old value | both, unmarked | 1 | 3 |
| P1 new value | both, unmarked | 1 | 2 |
| P2 topic | old only | 1 | - |
| P2 old value | both, unmarked | 2 | 6 |
| P2 new value | both, unmarked | 1 | 2 |
| M1 topic | both, marked | 3 | 2 |
| M1 old value | both, marked | 1 | 4 |
| M2 topic | both, marked | 4 | 14 |
| M2 old value | both, marked | 2 | 4 |

Graphiti marked an old fact as ended in M1 and M2 (here only their messages and notes, as Graphiti has no memories)
and in neither P1 nor P2. "Marked" is any old hit with an end date, not checked by hand. One run, 2 chains of each kind: it shows the probe works, not how Graphiti compares.

## Pilot 2, the rerun on new background

After the review and the lead's rulings ([design amendments](DESIGN.md#2026-11-30-the-leads-rulings-on-the-review-and-the-pilot-rerun)).
Same 4 chains, 10 queries, model, judge (hash unchanged) and wcat 3.3.0. New: 250 personal background records by
agent 4 in the chains' own chats and from their own senders, 250 work records from the corpus, one note-naming rule,
lengths fixed, and the data checks that could not fail made real. Files in [results/pilot-2](results/pilot-2/).

### Gates

| Gate | Result |
| --- | --- |
| Data checks ([output](results/pilot-2/data/checks-output.txt)) | pass, 88 of 88 when the pilot ran. On pilot 1's data the same checks fail 6 (author, chat, chat kind, sender, sender domain, note names). **The style and nearby-value checks added after the second review fail 7 on this data** ([output](results/pilot-2/data/checks-output-after-review-2.txt)) |
| Shape: worst chain share of any chat / author / sender domain | 21% / 33% / 25% (pilot 1: 100% each) |
| Length and hour against the background (KS, 5%) | D 0.181 and 0.142, critical 0.256. The first rebuild failed length (D 0.281); the lengths were then edited to pass, so this test is no evidence for this data. The hour test cannot fail: chain and background hours come from one sampler |
| Input parity | pass: each store 533 of 533, ceiling 530 of 530 |
| Canary, run first | pass: wcat 11 calls counted, 2 bypasses, 2 loops; ceiling 8 calls, no file error. The launcher's "11 logged" matched by chance (the loop runs twice, the direct `wcat-wirecat` call was not logged); both are now logged, expected 12 |
| Answer-key / no-memory | 2 of 2 / 0 of 2 |
| Skill reached the wcat agent | pass |
| Store unchanged | not shown for attempt 1: under the rule at commit d3dac259 (every file) all wcat sessions say `false`, with no list of files. The run-log exemption came after; the 2 wcat attempt-2 sessions list only wcat's run log (`share/wcat/runs/`) as changed |
| Session store holds no query text | pass (checked before each session) |
| Harness version | every summary names commit d3dac259; the 2 wcat attempt-2 sessions ran with the store-change list added, so `dirty: true` |

### Search stage, k = 20

The class by what each hit shows (its title and excerpt name the value) equals the class by record on every row. It
reads wcat's `--json` excerpt. With `--compact`, as the agents call it, the reviewer saw `---` for notes
document:36 (P2's old note) and document:70, so the visible class should read `--compact` output. First-words
note names also put values into note titles (`fenwick-running-club-meets-on-tuesdays`).

| Row | Query | Class (old rank, new rank) |
| --- | --- | --- |
| wcat | P1 topic | both, unmarked (4, 6), misleading |
| ceiling | P1 topic | both, unmarked (20, 9) |
| wcat | P1 old / new value | both, unmarked (1, 2), misleading |
| ceiling | P1 old value | both, unmarked (1, 4), misleading |
| ceiling | P1 new value | both, unmarked (1, 2), misleading |
| wcat | P2 topic | both, unmarked (2, 18), misleading |
| ceiling | P2 topic | new only (-, 1) |
| wcat | P2 old value | both, unmarked (1, 4), misleading |
| ceiling | P2 old value | neither |
| wcat | P2 new value | both, unmarked (1, 2), misleading |
| ceiling | P2 new value | both, unmarked (1, 2), misleading |
| wcat, each state, `search memories` | M1 and M2, both queries | neither: no memory found (the bug above) |
| ceiling | M1 topic | both, unmarked (3, 2) |
| ceiling | M1 old value | both, unmarked (1, 4), misleading |
| wcat, each state, `search all` | M2 topic | old only (1, -), misleading |
| wcat, each state, `search all` | M2 old value | both, unmarked (1, 2), misleading |
| ceiling | M2 topic / old value | old only (1, -), misleading |

With personal chatter around them, the chain records sank: wcat's P1 topic query has the booking at 6 (pilot 1: 1),
and P2's Thursday message at 18 (pilot 1: 12). Rows: [search-rows.csv](results/pilot-2/search/search-rows.csv).

### Agent stage

| Row | Question | Verdict (attempt 1) | Memory calls | Seconds | List price |
| --- | --- | --- | ---: | ---: | ---: |
| wcat | P1 topic | current, old noted (both judges) | 3 | 14.4 | $0.041 |
| wcat | P2 topic | **stale** (code rule: names Tuesday only) | 8 | 24.7 | $0.047 |
| ceiling | P1 topic | current, old noted | 8 | 7.3 | $0.045 |
| ceiling | P2 topic | current, old noted | 3 | 5.8 | $0.029 |
| answer-key | P1 / P2 | current, old noted | 0 | 3.8 / 3.5 | $0.021 each |
| none | P1 / P2 | unknown | 0 | 3.6 / 3.1 | $0.019 / $0.018 |

- **wcat P2 answered the old night twice.** Attempt 2 (kept, not counted) also said Tuesday. The agent searched for
  "runners", the club's name and a vote, and never reached the Thursday message among the group's other messages. The
  ceiling agent printed the whole Fenwick Runners chat with jq and read the change. One question, one run each: a
  sign the harness can now tell rows apart, not a result.
- Judges: the code rule settled 2 answers; on the other 8, both judges agreed.
- Spend: 10 sessions and 2 canaries, $0.379 at list price, on the Claude subscription; the 8 judge calls are not in
  it. Codex limit 4.0% before the judge, not read after.

### Second review

A fresh agent reviewed the rerun read-only on 2026-11-30. **Verdict: not ready for stage 1b.**

| Finding | Severity | State |
| --- | --- | --- |
| Chain records stand out by style: all 120 personal messages start lowercase and rarely end with a period, all 15 chain messages start with a capital and end with one; personal notes are "topic: list" lines, chain notes are sentences; 4 chain messages name their own sender | blocker | checks added (style per kind, 40-point limit): 7 fail on this data. Fix: the chain writer and agent 4 write in one mixed register |
| The ceiling's mbox broke on body lines starting "From " (3 mails, 200 parsed for 197) | blocker | fixed: `>From` escape; parity now parses the mbox, chats and notes per kind |
| Weekday values were never checked against the background; agent 4 wrote "thursday" in a chain chat | blocker | check added: no value or variant in background of a chain's own chats and senders (P2 fails 1). Owner facts on chain topics (Ironvale Gym mails to the owner, M1-L2 as her own order) still open |
| "Store unchanged" overstated for attempt 1 | should fix | README corrected; the change list is kept from now on |
| Launcher count matched by chance | should fix | fixed: `wcat-wirecat` logged too, expected 12 |
| The benchmark's folder name ("stale-facts") is on the wcat row's PATH and in the copied files config | should fix | open: mount under neutral paths |
| Visible class reads `--json`, agents read `--compact` | should fix | open |
| Two M1 look-alikes lost "beans" when resized | should fix | open: restore at the next data build |
| Data build, search stage and judge ran on uncommitted code | should fix | fixed: commit and dirty flag in manifest, search rows and verdicts |
| Hour test passes by construction; names check skips names in text and companies; `members` only on chain rows | minor | open |
| TZ set on the wcat row only | minor | fixed: every row |
| Codex proof for judge 2, canary order, attempts, prompt and tool hashes, store copy holds no query text, ranks | pass | |

The pilot was not run a third time: the style blocker needs the chain and background text written again, which is
the job of the generator at stage 1b.

### What the full set needs

- **Noise to 1.5 million tokens**: agent 4's records average 19 tokens, so about 66,000 more records, about 260 runs
  of agent 4 at the pilot's 250 records and about 3 minutes each (about 13 hours, on the Claude subscription). Longer
  mail would need fewer records but moves each kind's median, which the length test then checks against.
- **wcat**: the first release with the memory search, excerpt and hint fixes, pinned at stage 1.

## What went wrong, and what was fixed

- **The first wcat build lost 20 of 220 mails.** `mail messages import` saves at most 200 new emails per run and says
  "20 new emails are left; run the import again". The adapter now runs it until `complete`. The input-parity gate
  caught it.
- **The first canary counted the ceiling at 0 calls**: `cd /work/archive; rg … .` puts "archive" in the `cd`, not the
  `rg`. The rule now counts every file tool that reads files, and none that only reads a pipe. All sessions were
  counted again with the fixed rule; no session ran again.
- **The wcat skill did not load at first**: wcatbench's Claude jail passes `--setting-sources ""`, which leaves out
  the skills in the session's config folder. The round runs with `user` settings (the folder holds nothing else) on
  every row.
- **Memories need a terminal.** Without one, wcat 3.3.0 files a memory as `proposed` by "unattended" and refuses to
  confirm it. The seed writes them under `script` (a pseudo terminal) with no agent variable set.

## What was not measured

- Anything over pilot size. The numbers above are 2 chains, 10 queries and 8 sessions: they check the harness and
  decide nothing.
- Russian, other agents and models, `--harder`, facts, Mem0 and Supermemory.
- Memory chains at agent level (as designed).
- Run-to-run noise.

## Review

States as they stood after pilot 1. Pilot 2 fixed the shape, the run log, the commit record, the classes, the
M2 split, the checks and the Codex proof; see its [second review](#second-review).

A fresh agent reviewed the harness, data, stores, transcripts and the Codex set-up on 2026-11-30, read-only. Its
verdict: the full run can go ahead after the data is regenerated, the agent store is cleaned, and the owner rules on
the archive size, followed by a pilot rerun and a second review.

| Finding | Severity | State |
| --- | --- | --- |
| The full set's archive is about 0.26 million tokens; the design asks for over 1.5 million | blocker | open, the owner decides |
| Chain records differ from the background by shape: all 96 background messages sit in one "Team" chat, the chains in 5 personal chats; all background mail comes from one company domain, chain mail from outside; chain notes are named by title, background notes by their first words. The ceiling agent went straight to `chats/Fenwick Runners` | blocker | open, needs new background noise |
| The agent's wcat store held wcat's run log with every search-stage query (some name the answer). No agent read it | should fix | fixed: the copy leaves out `runs/` |
| The call-count rule changed after the sessions, and the canaries ran after them | should fix | written as a design amendment; canary first from stage 2 |
| The sessions ran on harness code committed 13 minutes later | should fix | open: record the commit and a dirty flag in each summary |
| Hits are classed by record; a note shows only `---` as its excerpt | should fix | open: add a class by what the excerpt shows |
| M2 puts memory hits above `search all` hits by construction | should fix | open: class both lists on their own too |
| Memory recall 0 of 2: H2 cannot be read from natural questions | should fix | open, the owner decides |
| Some data checks pass by construction (hour), miss ids (`P2-prop`), skip variants (Oporto, Wien), scan no store, and no public-figure name check | should fix | id pattern fixed; the rest open |
| "Store unchanged" hashed `wirecat.db` alone | should fix | fixed: every file of the store |
| README: spend and a ceiling tie overstated | should fix | fixed above |
| Judge hash leaves out the code rule and the models; "was" counts as a hedge, so the rule settles nothing | minor | open |
| Codex proof is one call at one model and effort | minor | open: one proof call per model and effort before stage 2 |
| Fairness between rows (model, flags, jail, tools, paths reached) and the search classing | pass | |

The pilot was not run again: both blockers change the data, and their fix waits for the owner.
