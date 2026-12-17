# Search quality and performance experiments

For the full sequence of ideas, experiments and conclusions, read [PROCESS.md](PROCESS.md).

The [compact pipeline handoff and feasibility check](compact-pipeline/README.md) reuses these
experiments, compares the existing multilingual reranker with a larger CPU export on synthetic
diagnostics, and orders the next mathematical/context/model experiments within explicit budgets.

The [evidence pipeline](evidence-pipeline/README.md) (25 October) then measured those stages on frozen
synthetic splits with Core's published discovery as the baseline. It found discovery returning nothing for
questions ending in "?", and showed native context and E5 fusion help while diversity and mMARCO do not.

Start with [LIGHTWEIGHT-RANKING.md](LIGHTWEIGHT-RANKING.md) for the small-footprint options,
then [MODELS.md](MODELS.md) for the plain-language model explanation, then
[the evaluation guide](combined-search-evaluation.md) for the metrics. The
[model research](combined-search-model-research.md) contains the technical shortlist and sources.
[message-search/README.md](message-search/README.md) describes the fixtures, runners and results.

This area is an offline research harness, outside the published `src/` suites. It uses synthetic
messages and an explicitly selected cli-messaging **build**, including the experimental internal
service. It never imports that project's TypeScript source, opens an existing message store or
contacts a messenger. The public CLI/MCP search defaults are unchanged. Explicit discovery is now released; the
[released-package contract check](released/README.md) verifies both published CLI binaries offline.

The [ONNX Runtime telemetry check](onnx-telemetry/README.md) shows what the native meaning runtime wrote and tried
to send to Microsoft on a search, and that cli-core's switch stops it under Node and Bun.

[Local embedding speed](embedding-speed/README.md) (7 December) asks why a 1M-message archive would take a day and a
half to embed. Mostly the load on the machine: EmbeddingGemma ran 17.8 chunks a second at load 6 and 1.8 at load 50.
More threads or sessions did not help; texts of one token count in one call did, 1.2-1.7x with the same vectors, and
cli-core now does that for EmbeddingGemma. e5-small's 8-bit file drifts even then, so it stays one text a call.

The [search bench on real data](real-search-bench/README.md) (16 December) sends each of 63 real questions to wcat
and qmd once, no agent, and scores by script whether the answer is on the page: wcat 47 of 63, qmd 9 with queries
built for it by script. Neither returns a whole list in one search, or the latest value on the one question asking.
Round 2 (17 December, 80 questions, 17 of them held out) showed wcat's misses sit a few messages after a hit; showing
the next 5 messages under every hit (cli-core 3.22.10) took the held-out set from 11 to 14 of 17 and all 80 from 58
to 67, none lost. Round 3 (17 December) simulated two more reach mechanisms for lists and latest values (the dialog
before a hit and its replies, and the newest message per question word in the hit's chat): at best held-out 14 to 15
of 17 at twice the tokens, short of the 17 the bar asked, so nothing shipped. The later lane's newer-copy lookup for
documents went from 0.6 s to 75 ms cold a page (cli-core#3987).

[Search models on a small arm64 board](arm64-cpu-models/README.md) (17 December) compares every text model on a
Radxa Cubie A7A's CPU. The 4-bit ONNX EmbeddingGemma finds the same records as the GGUF file within one question of
45 and embeds 2.5 times faster in less memory. Indexing is fastest on the 2 big cores with 2 threads.

The [tool review](TOOL-RESEARCH.md) examines QMD, Meilisearch and Typesense. The
[lightweight matrix](matrix/README.md) records 23 tested approaches, fresh held-out results and
small-model resource measurements.

The [robustness validation](validation/README.md) challenges negation, conditional approvals and
reply context. It shows why the first feature model is not ready for production and distinguishes
cheap ranking from reliable answer-availability decisions.

[Search all while typing](search-all-quick/README.md) (29 November) is the baseline for Desktop's Ctrl+K: on a 175 MB
synthetic store, cli-core answers 3 letters in 21 ms (p50) with `--exact` and 53 ms without, but wcat as Desktop runs
it takes 0.6–0.9 s per query as a cold spawn, mostly process start. With `--exact`, 3 letters find only notes. A store
written since its last upkeep makes the next writable search 5 to 10 times slower; wcat cannot open a store read-only.
The re-run after P3 (30 November) measures `--quick`: 3 letters in 69 ms p50 and 85–111 ms p95 warm, every kind found,
and 78 ms per query through a warm `wcat commands --serve`, so the 100 ms p95 target is narrowly missed. A cold file
cache is about 1 s. Run it with `pnpm bench:search-all-quick` in cli-core.

[Search all with a cold file cache](search-all-cold/README.md) (30 November) finds what made cold searches slow after
the search parity work. P2's word starts from 3 letters made a 3-letter query read every candidate row in messages and
mail: 11.7 → 37.5 MB read per cold search, 95 → 416 ms p50. P3's new people lane reads every message of each sender
for its "chat" tie (37 MB on this store, its worst case; 12 ms with a covering index). The 11 s seen for people was those bytes on a moment when the
disk took 2 ms per random read instead of 0.13 ms. P1's trigram tables and P3's read-only open cost nothing measurable.
[After the fixes](search-all-cold/README.md#after-the-fixes) (cli-core #3513, store version 82): indexes replace the
row reads. Default 3-letter searches read 44.8 → 20.2 MB cold, people 38.0 → 1.4 MB, the same 684 answers hit for hit. [Follow-ups](search-all-cold/README.md#follow-ups-cli-core-3519) (cli-core #3519): a read-only open reads a version
81 store as it is, with the same hits and no write; a lane out of time is skipped; the warm messages regression is
halved (52 → 27 ms over 5 queries), cold bytes unchanged. [Index build during serve](search-all-cold/README.md#index-build-during-serve) (cli-core #3522): the v82 build takes about 1.5 s on a 1.9 GB store, and the first quick search sent to `commands --serve` waited for it (2.8 s). Now the idle work leaves the migration to `store migrate` or a sync, and that search answers in 0.6–0.8 s.

[Search a message with its chat, sender and date](context-fields/README.md) (2 December) replays the agents' queries
from the wcat benchmark on synthetic stores. Matching the chat title, sender and local date, and embedding each
message under a header line with them, brought a key record into the top 5 for 179 instead of 162 of 225 queries at
1x, and 200 instead of 149 of 387 at 10x. One mail-answered question (k08) got worse at both sizes.

[Three ranking faults](ranking-faults/README.md) (3 December) replays every agent query of the 31 questions again.
A month in a question now moves a hit past only the one above it, instead of up to 50: a month often says when
the thing happens, not when it was written. A mail is now found by its recipient's name. A key record in the top 5
for 422 instead of 415 of 593 queries at 1x, and 270 instead of 263 of 482 at 10x; at #1 259 instead of 245, and 190
instead of 181. No question got worse. A short message that Mem0 ranks #1 and wcat #12 is a list of key words no record
holds all of; an any-word fallback fixed it but lowered the #1 count, and was dropped.

[Merging the sources](merge-sources/README.md) (3 December) tries 20 ways to merge `search all`'s per-source lists on
the same queries, replayed once and merged offline. Keeping each source's best hit first and giving a hit that holds
every query word 0.05 over its cosine raised all totals at both sizes with no question lost; every variant that
weakened the head rule lost questions, and the any-word retry lost questions under every merge.

[The remaining dev losses](remaining-dev-losses/README.md) (3 December) reads the three dev questions wcat 3.10.17
still loses at 10x, next to Mem0's sessions. One is the skill: the agent stopped with half of a two-part answer,
because the skill allowed a second search only when no hit was about the question. That rule is fixed. One is the
agent taking a lure as the answer. One is ranking plus the agent's wording: a full name pulls up the person's own
messages, so a cancel that names him by first name ranks #12. No search change was built.

[A full name in the query](full-name-query/README.md) (4 December) takes a named person's surname, or the whole
name, out of the text the meaning search embeds. The cancel moves to #1 and dev 10x rises 29 → 31 in the top 5. But
questions whose answer is the person's own messages lose: top 5 falls at 1x 435 → 433 and at 10x 268 → 266 with the
surname out, and more with the whole name out. Neither variant passed the rule written before the replay, so nothing
was built.

[Both texts, the better score](full-name-dual-score/README.md) (4 December) embeds the query with the full name and
without it, and each hit keeps its higher cosine. Almost nothing moves: dev top 5 stays 29 and 31, and recall@5 dips
at 1x (0.479 → 0.478). The cancel stays #12, because the named person's own messages keep their higher scores from
the text with the name. It failed the rule written before the replay, so nothing was built.

[Experiment B, rounds 12–14](experiment-b-rounds-12-14/README.md) (19–24 November) tuned `tg search conversations`
on a copy of one person's Telegram store, totals only. Ranking words by rarity inside each chat gave more than every
meaning tweak together: shown answers went from 19 to 24 of 30. A fresh set and a held-out set from a separate writer
told a real gain from a tuned one. With agents, `tg` 0.135.0 and grep over an export tied, 16.0 against 14.75 of 20.

The [conversation readiness check](conversation-readiness/README.md) (16 November) found that `search conversations`
spent about 10 of its 12 s on the "changed since the last build" hint: without planner statistics SQLite read every
chunk of the store once per chat. With `CROSS JOIN` the check took 0.7 s instead of 9.4 s, with the same answers.

The [mail meaning index](mail-meaning-index/README.md) (6 November) replaced the full scan of mail vectors in
`search all` with the vector index: same answers, about 5 times faster at 100,000 vectors. The
[topic-less replies](topicless-replies/README.md) check shows a question in `memo search messages` now finds a short
reply by the message it answers (0/10 → 10/10).

The [model-free path](model-free/README.md) now tests actual questions end to end without manual
keyword anchors: bounded lexical planning, stemmed BM25 and eligible reply context. It records
ranking failures and full-process RAM. The [fresh validation](model-free/FRESH-VALIDATION.md)
now measures the built storage-backed discovery option and archive scaling, with strict defaults
preserved and missing-fact partial hits explicitly retained. The
[candidate/ranking follow-up](model-free/RANKING-VALIDATION.md) separates missing candidates from
poor ordering and records unsuccessful cheap rerankers. The
[compact-model comparison](compact/README.md) tests 5 MB and 24 MB models, evidence loss and a
bounded supplement design. The [supplement validation](supplement/README.md) adds crowded cases,
byte limits and a stable merge, while keeping production model-free.

The [image search levels](images/README.md) compare caption, context and picture models (CLIP, SigLIP2) on one
person's images, totals only.

[A piece inside any title](title-substring/README.md) (29 November): scanning every title for a 3-letter piece took
about 120 ms on the owner's store, and missed capitalised Cyrillic titles. A trigram index per title column answers in
under 2 ms, costs 35 MB and 1.5 s once, and lets `documents list` and `search events` find `miner` in
"AsicMinerValue".

[Notes by part of a word](substring-notes/README.md): today's notes search missed two thirds of mixed-case Cyrillic
matches and read every row; a trigram index over the normalized text finds them all in milliseconds.

[A leading `*`](leading-wildcard/README.md): what `*word*` costs when a search reads every word of the index (1.7-2 s
at a million distinct words), and why it stays refused there with a hint to write `word*`.

[`*word*` in chat messages, end to end](infix-chat-text/README.md): once cli-core reads the existing trigram index
of message text, `*договор*` is no longer refused and takes 0.5–1.0 s at 1M messages, half of it a coverage step that
every search pays.

[The coverage step](coverage-step/README.md): every message search counted and dated every message of every chat
for its coverage, 0.45 s at 1M messages; read off the chats' counts and time index, `договор*` takes 31 ms instead of
478 ms, and a frequent word end (`*ени`) answers instead of being refused.

[Mentions](mentions/README.md): how long finding phones, e-mail, links and documents by rules takes on one person's
messages, and how many of each it finds, totals only.

[Startup stages](startup/README.md) separates process start, built store import, empty-store opening and text-model loading.

[A larger embedding model](embedding-models/README.md): multilingual-e5-large 8-bit downloads with its pinned hashes,
gives 1024-length vectors and embeds about 3.4 chunks a second, about eight times slower than e5-small (2026-11-07).

[Tracker items by meaning](tracker-meaning/README.md): on 2,000 synthetic issues, projects and comments with 60 queries,
words alone found 25% of the targets in the first ten, and cli-core 0.730.0's words + meaning 87% (e5-small) or 92%
(EmbeddingGemma), for 0.55–0.85 s more per CLI search, nearly all of it opening the model. A comment embedded with its
issue's key and title is found more often, but short comments then crowd the page (2026-11-23).

[Vector index](vector-index/README.md) compares Core's current vector scan with an index on chunks, int8 vectors,
sqlite-vec, usearch, hnswlib and packed blocks of vectors, on synthetic stores of 100k and 1M chunks (2026-10-25).
Its [Core implementation](vector-index/README.md#core-implementation-cli-core2001) section measures the `vec0` index
Core adopted: the same answers as the scan, 1.2 s → 0.2 s warm and 1.9 s → 0.6 s cold for one account at 600k
message vectors.

[Reranker speed](rerank-speed/README.md) splits `--discover`'s time after Core 0.435.0 (words 0.8 s, meaning 1.9 s,
with mMARCO 5.1 s on one archive), shows that batching the reranker's pairs does not help in WebAssembly and changes
the 8-bit model's scores, and measures onnxruntime-node: a real `--discover` 4.6 s → 3.2 s with the same answers,
no build for Alpine or Intel Macs; and which reranker input keeps the answers on real long messages — the reply's
parent cut to 300 characters (2026-10-26). It also times CLIP picture models on the native runtime: about 2× faster once loaded,
vectors at cosine 0.99 or more to WebAssembly's.

[Reranker in `search all`](rerank-tuning/README.md) finds why the experimental reranker lost answers (the cross-lane
merge re-sorted its order by inherited cosine: only 5 of its first 10 survived) and tests thirteen variants on 65 real
questions: keeping the original top 3 in the first 10, or carrying the cosines in the reranked order, shows the
answer on 56 pages and first on 29 (switch off: 55 and 21). Warm native scoring of 50 pairs is ~0.6 s; the L6 model and the VNNI file lose first places
(2026-12-13). With an agent on the 19 questions where the arms differ, carrying the cosines gets both judges' "correct"
in 35 of 38 sessions (switch off: 14 of 21), with a fifth less input.

[Notes and documents through the vector index](notes-index/README.md) replaces a scan of every chunk in the store
with the sqlite-vec index for documents and notes: 5.2–5.5 s → 0.03–0.13 s for the same 20 results on a 612k-chunk
archive copy, and released `memo search all` 6.6 s → 1.4 s with identical results (2026-10-27).

## Layout

| Path | Purpose |
|---|---|
| [message-search/](message-search/README.md) | Synthetic corpus, question supplement, benchmark runners, pinned model manifest and historical JSON reports |
| [title-substring/](title-substring/README.md) | A 3+ letter piece inside any title: a trigram index per title column, sized on the owner's store (35 MB, 1.5 s) and timed before and after cli-core store version 81 (2026-11-29) |
| [substring-notes/](substring-notes/README.md) | Notes, documents, annotations and contact notes found by any part of a word in any letter case: five indexes compared, then cli-core store version 39 measured (2026-10-30) |
| [coverage-step/](coverage-step/README.md) | The coverage step every message search paid, and word-end patterns checked only up to the page, before and after at 100k and 1M (2026-11-11) |
| [infix-chat-text/](infix-chat-text/README.md) | `*word*` in chat-message text through `messages_fts`, timed through `searchStore` at 100k and 1M, before and after (2026-11-11) |
| [stemming/](stemming/README.md) | Do Russian and Spanish word forms get found: Snowball stems against trigrams on UD treebanks, with the cost and the gate of the stem index (2026-10-05) |
| [context-fields/](context-fields/README.md) | Recall@5 when a message is also matched by its chat title, sender and date: 1x 162 → 179, 10x 149 → 200 of the replayed queries (2026-12-02) |
| [ranking-faults/](ranking-faults/README.md) | A month in the question as a weak hint, mail found by its recipient's name: key in the top 5 for 1x 415 → 422, 10x 263 → 270 replayed queries, none worse; a short message ranked #12 has its cause found, fix rejected (2026-12-03) |
| [merge-sources/](merge-sources/README.md) | How `search all` merges its sources: 20 variants simulated on dumped lists; shipped a 0.05 gain for hits that hold every query word, key at #1 for 1x 259 → 273, 10x 190 → 196 replayed queries, no question lost (2026-12-03) |
| [remaining-dev-losses/](remaining-dev-losses/README.md) | The three dev questions wcat 3.10.17 loses at 10x, by cause: skill (fixed in wirecat), reasoning, ranking plus wording; baseline replay of every agent query, no search change (2026-12-03) |
| [full-name-query/](full-name-query/README.md) | A full name taken out of the meaning query: u01 gains, questions about a person's own messages lose, both variants fail the rule, not built (2026-12-04) |
| [replay-gate/](replay-gate/README.md) | A release gate: the agents' saved `search all` calls replayed with no model on a 2,000-record synthetic slice; fails wcat 3.10.33 (person cards on 3 → 144 of 293 pages) and the fix too, on a lost correction (cli-core #3779) (2026-12-06) |
| [full-name-dual-score/](full-name-dual-score/README.md) | The query with and without a full name, each hit at its better cosine: almost no change, u01 stays #12, fails the rule, not built (2026-12-04) |
| [coverage-notes/](coverage-notes/README.md) | `wcat search all --compact` on the owner's store copy: coverage notes cut to those that can change the answer, 33-37 % fewer bytes on dated queries; `# more:` gives the `--page 2` command (2026-12-11) |
| [everywhere/](everywhere/README.md) | Latency of a bare word that also looks in transcripts, file names and file text (2026-10-13) |
| [envelope-s4/](envelope-s4/README.md) | Ranking before and after search moved onto the list envelope: identical (2026-10-14) |
| [search-all-real-store/](search-all-real-store/README.md) | `search all` on the owner's 10 GB store: cold runs read 2.1–2.9 GB (1.36 GB is one vector partition), warm time was the contacts query fixed in 3.20.5 (10–24 → 5–6 s); organizations count 1.03 → 0.01 s and mail thread cut 6.1 → 0.7 s fixed in cli-core #3933; one-word noise comes from meaning search, no safe change (2026-12-11) |
| [ann-in-sqlite/](ann-in-sqlite/README.md) | Cold search by meaning on the owner's 438,892 Telegram vectors: an `int8[768]` vec0 index on today's sqlite-vec keeps recall@10 1.000 with every filter and cuts a cold search 3.1 → 1.3 s (1,438 → 426 MB read, index −1 GB); sqlite-vec 0.1.10-alpha DiskANN reads 12 MB (0.19 s) but cannot filter (ignores `rowid IN`), reaches 0.96 and deletes take 272 ms each; built-in rescore, usearch, vectorlite compared (2026-12-11) |
| [search-all-cold-reads/](search-all-cold-reads/README.md) | What a cold `search all` reads on the owner's store v95: about 880 MB, 500 MB of it the int8 vector scan; no missing index, but scattered pages (the vector partition reads 4–7× faster from a compact copy); four statements fixed in cli-core #3940 (messages words 2.3 → 0.45 s cold, note links 0.5 → 0.03 s, notes filter meaning 1.0 → 0.3 s warm) (2026-12-11). Compacted: the owner's store 10.9 → 8.9 GB, cold `search all` 15–17 → 6–7 s; `store compact` on a synthetic 1.57 GB store: −34%, cold scans 6–11× faster (2026-12-14) |
| [search-all-own-lane/](search-all-own-lane/README.md) | Why cold `search all` went from 1.2–1.8 GB (wcat 3.13.2) to 2.1–2.8 GB read (3.15.x): the own-messages lane listed own messages by reading every message row (865 MB, 9 s cold) and counted their chunks by reading every chunk of the account; cli-core #3969: 40 MB / 0.3 s and 17 MB, same rows (2026-12-14). Every statement's plan: no missing index, the rest is vectors (sqlite-vec 0.1.9 has no ANN); LanceDB at 988,000 synthetic vectors: one cold search 0.73 s / 177 MB against 3.5 s / 964 MB for int8, recall@10 0.96–1.00 (2026-12-14) |
| [cold-search-all-breakdown/](cold-search-all-breakdown/README.md) | Where a cold `search all` goes on the owner's store with wcat 3.15.7 (13.7–19.6 s, 1.7–1.9 GB, totals only): stage by stage, the int8 scan 2.4 s / 630 MB and the rescore 1.7–2.9 s are under a third; five statements read 0.56–0.72 GB for nothing, fixed in cli-core #3974 (10.1–16.7 s, 1.0–1.3 GB, same output; the released wcat 3.15.8 measured 10.0–16.2 s and the same bytes). A 1-bit prefilter needs about 3,200 candidates to keep recall@10 0.995 on the owner's 530,000 message vectors, and their cold rescore takes back most of the saved scan: not built (2026-12-16) |
| [int8-vector-index/](int8-vector-index/README.md) | cli-core's int8 vector index (store version 95) through its own store code on synthetic vectors: recall@10 1.000 at widths 384–3,072 (depth 200), index 3.8× smaller, warm time equal, fill about 45,000 vectors a second; cli-core 3.21.0 searches, writes and checks a migrated store (2026-12-11) |
| [lancedb-backend/](lancedb-backend/README.md) | cli-core's optional LanceDB backend (`vector_backend: lancedb`) through its own store code on 200,000 synthetic vectors: asking for four times the limit (not int8's 200, which made `refineFactor(100)` read 142 MB and cancelled the gain) keeps recall@10 ≥ 0.99 under all four filters, 3–4× faster than int8 warm, 3× cold with its library cached, 1.2× with it cold; catch-up of 10,000 vectors 0.27 s; a 158 s catch-up query found and fixed; copy 634 MB settled (2026-12-11) |
| [lancedb-settings/](lancedb-settings/README.md) | How cli-core asks LanceDB, after an audit of the owner's 7.2 GB folder (totals only): refine 20 instead of 100 at every widening step, no query for a kind and account with no rows, one version kept. A 253,000-vector `search all` replay reads 788 → 512 MB and sends 83 → 37 queries, exact top 10 kept; the folder shrinks 3.2 → 0.8 GB on its next upkeep; int8 still reads less on this store (351 MB). On the owner's store after the release (totals only) a cold `search all` takes the same time with either backend (12-20 s) and LanceDB reads 150-350 MB more, so int8 stays the default (2026-12-15) |
| [vector-index-file/](vector-index-file/README.md) | A vector index in its own file next to SQLite, on the owner's 454,842 Telegram vectors: LanceDB IVF_PQ with `refineFactor(100)` keeps recall@10 ≥ 0.99 under every filter at about 0.1 s on a cold index against 1.1–1.4 s for int8 in SQLite (0.54 s against 1.09 s in a fresh process with its library cold too), but brings a 241 MB native package and its own 1.4 GB copy; a usearch HNSW + SQLite hybrid finds 73 % for a big group, cannot change its file in place and is slower cold than int8 with a broad or medium filter (2026-12-11) |
| [bit-vector-index/](bit-vector-index/README.md) | A `bit[768]` index rescored by the full vectors: saves 41 % of vector storage, but recall@10 ≥ 0.99 on questions needs depth 2,000–4,096, slower than the float index; not shipped (2026-12-09) |
| [vector-index/](vector-index/README.md) | Storage and index options for search by meaning, 100k and 1M chunks: packed blocks recommended; then Core's `vec0` index measured at 100k and 600k (2026-10-25) |
| [search-all-meaning/](search-all-meaning/README.md) | What searching messages by meaning adds to `search all`, and sharing the model with notes: 1.7 s → 0.9 s (2026-10-25) |
| [local-documents/](local-documents/README.md) | qmd compared with memo and drive search on the owner's notes and Drive documents (2026-10-13) |
| [messages-meaning-filters/](messages-meaning-filters/README.md) | `search messages --discover`: meaning hits for `-`, `NOT`, `OR` and groups that obey the query, and ranking inside a narrow filter, before and after cli-core #2254 (2026-10-31) |
| [notes-meaning-filters/](notes-meaning-filters/README.md) | Hits found by meaning that break the query's `date:` and `tag:` in memo and drive, before and after cli-core 0.496.0 (2026-10-31) |
| [business-lane/](business-lane/README.md) | The business lane of `search all` on stores seeded with 1,000 to 300,000 synthetic records: about 1 ms to 250–330 ms, growing with the store (2026-11-08) |
| [tracker-meaning/](tracker-meaning/README.md) | Issues, projects and comments in `search all` by words and by words + meaning, e5-small and EmbeddingGemma, comments with and without their issue's title, at 2,000 and 20,000 synthetic items (2026-11-23) |
| [experiment-b-rounds-12-14/](experiment-b-rounds-12-14/README.md) | `tg search conversations` on a real store copy: three question sets, the shipped ranking changes, the dropped ideas, and an agent round against grep (2026-11-24) |
| [vector-scan/](vector-scan/README.md) | Bare vector scan time as the number of vectors grows, 10,000 to 300,000; superseded by vector-index (2026-10-13) |
| [run.py](run.py) | Portable launcher against a chosen cli-messaging build; also checks the benchmark TypeScript |
| [migration.json](migration.json) | Original file hashes and source commit before the transfer |
| [MODELS.md](MODELS.md) | Worked example, model architectures, download/RAM explanation and experiment plan |

## Run against the prototype

The selected cli-messaging checkout must contain the combined-search prototype from
[merged PR 803](https://github.com/WireCatLabs/cli-messaging/pull/803), installed dependencies and a fresh
`pnpm build`. Build it in its own checkout, then run these commands from the cli-testing root:

```sh
export SEARCH_MESSAGING_ROOT=/absolute/path/to/cli-messaging-checkout
python3 performance/search/run.py --messaging-root "$SEARCH_MESSAGING_ROOT" typecheck
python3 performance/search/run.py --messaging-root "$SEARCH_MESSAGING_ROOT" run > /tmp/search-baseline-new.json
python3 performance/search/run.py --messaging-root "$SEARCH_MESSAGING_ROOT" combined > /tmp/search-combined-new.json
```

The launcher stages the benchmark scripts in a new temporary directory and links only
`dist/` and installed dependencies from the selected checkout. This preserves their relative
imports without committing a machine-specific path or installing another copy of the runtime.
The selected build must use WireCat packages; no retired-scope import aliases are needed. It records
both repository commits, package version, Node version
and command in `launch.json`; existing reports also record input and relevant build-file hashes.
The temporary harness, launch metadata and benchmark stores are retained for inspection.

Model preparation is an explicit download step, separate from offline evaluation:

```sh
python3 performance/search/message-search/prepare-reranker.py /tmp/message-search-reranker-1427fd6
MESSAGE_RERANKER_DIR=/tmp/message-search-reranker-1427fd6 \
  python3 performance/search/run.py --messaging-root "$SEARCH_MESSAGING_ROOT" semantic --crossencoder > /tmp/search-reranked-new.json
MESSAGE_RERANKER_DIR=/tmp/message-search-reranker-1427fd6 \
  python3 performance/search/run.py --messaging-root "$SEARCH_MESSAGING_ROOT" resources > /tmp/search-resources-new.json
```

For e5, use `semantic` without `--crossencoder`; that requires the separately installed, pinned
e5-small cache expected by the selected build. No runner downloads weights automatically.

## Historical evidence and new results

The original reports and fixtures came from cli-messaging commit
`13d352ad5735042e716cfb62a85262bac296f374`. Package names in the historical copies now use WireCat.
`migration.json` keeps the original import hashes and records normalized copies separately.
Changing a package name does not create a new measurement. Formatting and import sorting remain disabled for
the transferred harness. Its JSON report output is allowed on stdout;
other lint checks and the explicit benchmark typecheck still apply.
The archived reports are synthetic research evidence, explicitly kept here at the owner's request.
Operational audit results and any private-account results retain the repository's private-results policy.

Write new runs to an explicit output location, normally outside the checkout. Preserve the old
reports rather than overwriting them. Review synthetic-only results before deliberately adding a
new research artifact here. Keep production unit tests beside their implementation in cli-messaging.
The existing conversation-search benchmark was outside this migration.

## Migration validation

On 2026-10-09, the launcher passed the separate benchmark TypeScript check. A new baseline run
reproduced every archived aggregate metric and every query's ranked output exactly. The relocated
resource probe loaded the existing pinned cache and completed its 300-pair run. An invalid build
path was rejected before staging or inference. All transferred scripts, fixtures, model pins and
historical JSON reports matched the original hashes in `migration.json`. Documentation was
updated separately. Package lint, typechecking, coverage and document checks passed in both
repositories; no new model weights were downloaded during the migration.

[Meeting garbled words](meeting-garbled/README.md): widening a query word to the spellings speech recognition
made of it, and the cost of reading the stored word list at query time instead of keeping a trigram table.

[Meeting words, meaning, or both](meeting-hybrid/README.md): combined meeting search against words-only and
meaning-only on invented Russian and English meetings. After cli-core#1738 fixed the three gaps it found, combined
answered 20 of 24 questions (83 %), kept literal words at 100 %, and an exact word hit wins its tie with a meaning
passage.

[Message garbled words](message-garbled/README.md): voice-note transcripts in message search found in any form of a
word and widened to garbled spellings (store version 29), on a copy of one person's store, totals only.

[Search all, first search](search-all-first-run/README.md) (29 November): why the owner's first `wcat search all` took
10.7 s and a repeat 3.7 s. Pushing only the store out of the OS cache took a search from 3.4 s to 7.2 s, and it read
430 MB of the store back, a third of it the `vec0` meaning index. Two repeated maintenance reads were removed
(cli-core#3476): warm 2.20 → 1.98 s, 377 → 338 MB of distinct store pages per search.

[Word starts](word-starts/README.md) (29 November): a word of 3 letters or more finds the words it begins in every
engine, and a 1–2 letter query matches word starts. On 100,000 synthetic messages a 3-letter start cost a few ms more
(median 3.7 → 12.6 ms); a 1-letter start took 141 ms, so a typing mode needs a cap; `--exact` did not change.

[Search all on a Telegram archive](person-lane-latency/README.md) (9 December, cli-core #3900): no Telegram path
records who is in a private chat, so the person lane found nobody, and its contacts query read every chat of the
account per contact (1.8 s a word). The fix reads a private chat by its partner's id and leads by the member index
(11 ms), and the GGUF model stays in the warm worker. Synthetic store with 22,000 contacts: 6.0 → 1.4 s short,
14.1 → 1.9 s long.

[Warm models in wcat's long-running processes](warm-models/README.md) (13 December, cli-core #3949): wcat's MCP
server and Desktop's command server loaded the meaning model for each `search all` call where the warm worker does
not run. Kept in a child process with a 10-minute idle close, a call takes 100–160 ms instead of 470–890 ms.
