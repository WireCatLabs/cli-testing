# How we improved message search

Read this account to understand what we tried, why we changed direction, and which improvements
reached the tools. It connects the individual experiment reports without treating their different
fixtures as one accuracy curve. The work covered combined retrieval, lightweight ranking,
natural-language discovery and evidence supplements through **11 October 2026**.

The practical goal was to find useful messages from a question, quickly enough for a local CLI,
without requiring a large model download. We also needed to retain supporting and conflicting
records, respect account/chat/sender/date limits, and avoid confusing a relevant match with a
settled answer. Messages were the main evaluation target; the shared tools also search other
stored sources, but these results do not measure notes, files or meeting-transcript quality.

## The outcome

**Shipped:** explicit model-free discovery with bounded lexical retrieval, question planning and
eligible reply context; storage/index improvements; a fix for English and Russian permission
questions. The strict search default remains available and unchanged by these experiments.
The permission fix was released in messaging **0.229.0**, adopted by tg **0.46.2**, max **0.45.3**,
memo **0.7.1** and zoom **0.3.2**. Telegram and MAX expose message discovery; adopting the shared
SDK does not mean Memo and Zoom expose that mode. Published and installed Telegram/MAX binaries
passed isolated offline checks.

**Experimental:** a compact model can supply two additional messages while preserving the first
ten. The strongest measured merge keeps those additions in their original search order. It
recovers some missed English answers without measured losses on the regression sets. No model
or automatic download was added to the CLI, and no neural replacement ranking qualified.

**Not solved:** general paraphrase retrieval, reliable answer/no-answer decisions, long-message
model scoring, independent real-world accuracy, or model-assisted whole-CLI resource use.

## How we made comparisons

All search fixtures in this sequence are synthetic. Runners create new SQLite stores and never
open an owner's archive or contact a messenger. Inputs, labels, ranked ids, source/build hashes,
model revisions and measured resource costs are retained with each experiment.

We kept several measurements separate:

- **Candidate coverage:** did retrieval put the answer into the pool of up to 300 messages?
  A ranker cannot recover an answer absent from that pool.
- **Answer@1/3/10/12:** does at least one actual-answer message appear within the cutoff?
  Only questions labeled as having an answer enter this denominator.
- **Evidence Recall:** what fraction of all useful labeled messages was found? Support and
  contradictions count, even when no settled answer exists.
- **MRR and nDCG:** how early does useful evidence appear? Later experiments use answer-only
  MRR; the first experiment counted either supporting evidence or answers. nDCG rewards actual
  answers more than support and discounts later positions.
- **Missing-fact hits:** what does search return when the requested fact is absent? A relevant
  partial match is not proof that an answer exists.
- **Stage and resource costs:** retrieval, model loading, scoring, ingestion, bytes on disk and
  process RAM are measured separately. A worker measurement is not a whole-CLI measurement.

In the early report, **43.75% was macro Evidence Recall@10**, not the fraction of questions with
an answer. On those saved rankings, 50% of questions had at least one useful hit, 37.5% had all
labeled evidence, and 42.5% had an actual-answer hit. The
[evaluation guide](combined-search-evaluation.md#what-438-percent-means) gives the arithmetic.

Questions and labels were frozen before the relevant runs. The same agent authored and judged
these fixtures. Once a failure informed a change, that fixture became a development/regression
control. “Fresh” means new relative to preceding work; it does not mean independent human or
blind certification. Shared templates and correlated query variants limit generalisation.

## 1. Combining lexical matchers was insufficient

The initial benchmark used 2,616 invented messages and 96 queries, split into development and
held-out topics. Strict Lucene search avoided missing-fact noise but missed spelling variants;
the legacy fallback recovered some variants but returned many irrelevant fallback hits.

The idea was to let independent lexical matchers contribute candidates, then merge their lists
with reciprocal rank fusion and inexpensive lexical signals. We tried **180 configurations**
covering candidate depth, fusion constants, ranking signals and chat caps, preserving explicit
query syntax and existing labels.

Every configuration produced the same development Recall@10 **0.3625**, MRR **0.375** and nDCG
**0.3264**, with zero no-answer false hits. All failed the approved **0.45 / 0.50 / 0.40** gates.
The dev failure prevented a combined held-out evaluation. Repeating nearby weight combinations
was providing no evidence of progress, so the next step was to diagnose retrieval versus ranking.

Evidence: [initial benchmark and reports](message-search/README.md#combined-lexical-experiment).

## 2. Candidate coverage explained where ranking could help

At candidate depths 50, 100, 300 and 500, development evidence recall was **43.75%, 75%, 90% and
90%**. Three hundred was the smallest tested pool reaching the maximum. Paraphrase evidence
remained absent, so more reranking could not solve every miss.

We compared two model uses. The existing e5-small embedding model encoded text separately and
compared vectors; it reduced development Recall@10 from 36.25% to 27.5%. A multilingual
cross-encoder read each query/message pair together and improved the original held-out Recall@10
from strict **26.25%** and legacy **33.75%** to **43.75%**. It still missed the agreed recall/MRR
and latency gates, so “better than baseline” did not mean “ready to ship.”

That cross-encoder scored 300 uncached pairs in roughly **3–4 seconds** in the measured Node/WASM
path, plus model loading. Candidate lookup was not the source of that entire delay. Question
ranking looked stronger when we supplied manual topic anchors, but that was a diagnostic,
not an implemented end-to-end question-search feature.

Evidence: [candidate and model comparison](message-search/README.md#candidate-recall-and-semantic-ranking).

## 3. We narrowed the footprint and borrowed specific tool ideas

The large-checkpoint research and measured resource table referred to different models. The
measured multilingual reranker had **118.6 MB** quantized weights and **135.7 MB** selected assets;
the original Node/WASM process peaked near **1.33 GB**. Model bytes and resident RAM were not
interchangeable. Larger researched alternatives were not installed.

We also reviewed Jev/System One and open-source shared-state, listwise and late-interaction
approaches. Their appeal was avoiding repeated work or generation for relevance decisions. Our
cross-encoder already returned a scalar without generating text; adopting a new architecture
would still require footprint, language and runtime evidence. We made no hosted Jev call and
did not benchmark a late-interaction index. The [architecture research](combined-search-model-research.md)
and [model explanation](MODELS.md) distinguish researched alternatives from tested models.

This motivated a comparison from simplest to most expensive: lexical formulas, matching
features, small learned feature rankers, role classifiers, compact cross-encoders and dense
representation scoring. We also inspected QMD, Meilisearch and Typesense for bounded inference,
retrieval-position protection and explainable lexical priorities. We adapted individual ideas;
we did not benchmark those complete engines or establish that QMD was inefficient.

The matrix tested **23 variants plus the baseline**. A 1,345-byte pairwise feature model improved
fresh keyword Answer@10 **40/60 → 48/60**, while small neural alternatives often lost evidence.
Its size was attractive, but one synthetic fixture was too little evidence to adopt it.

Evidence: [footprint rationale](LIGHTWEIGHT-RANKING.md), [tool review](TOOL-RESEARCH.md),
[methods and resource matrix](matrix/README.md).

## 4. Harder wording broke the promising feature model

The next stress test included negated decisions, conditional approvals, superseded records,
terse replies, conflicts and absent facts. The frozen feature model's proposal/negation penalties
also penalised real answers such as “do not keep logs beyond 21 days.” Its earlier improvement
was valid on that fixture, but did not transfer well enough to ship.

A more useful finding was contextual: short replies often omit the question's keywords. Adding
eligible direct replies raised answer coverage **40/48 → 48/48**. BM25 with reply context reached
48/48 answers within ten on the anchored question diagnostic. Both parent and reply still had
to satisfy the scope filters.

Score-floor experiments also showed why ranking and answer availability are separate tasks.
Some lexical thresholds achieved zero false answers by rejecting every answer. Good ordering
alone did not provide a reliable confidence threshold. These findings directed effort toward
retrieval and context rather than a universal score floor or more role-keyword penalties.

Evidence: [robustness and answer-availability validation](validation/README.md).

## 5. We removed the manual keyword anchors

The next prototype accepted the question itself. A small English/Russian planner removed question
scaffolding, retained content and unknown qualifiers, and used bounded domain aliases. Lexical
retrieval, stemmed BM25 and eligible parent/reply context required no neural weights.

On the 56-answer template holdout, the snapshot context prototype reached **52/56** answers within
ten. New individually authored questions then exposed a large drop: the frozen path found only
**9/16**. This was the reason to change retrieval, rather than keep polishing its ranking formula.
Missing query words had excluded useful messages before scoring.

A bounded partial-word lookup over content terms and supported aliases recovered those answers.
The storage-backed implementation reached **16/16** on the fresh set. It used indexed retrieval,
stemmed coverage and retrieval-rank fusion, avoiding a whole-archive JavaScript statistics snapshot.
Reply candidates inherited parent rank before the final cutoff. On the older templates its order
was different: **48/56**, rather than the snapshot's 52/56. We retained that regression control.

Explicit discovery was shipped alongside strict search, with bounded candidates, reply additions,
body bytes and execution time. It still returns partial matches when facts are missing; the
original strict no-answer gate did not become a passed discovery gate.

Evidence: [question prototype](model-free/README.md),
[fresh wording and storage-backed implementation](model-free/FRESH-VALIDATION.md).

## 6. Fresh diagnostics found a small, shippable retrieval bug

Another frozen 24-question set showed that English “Can…” and Russian “Могут…” permission
questions were not recognised as questions. Their trailing question mark was treated as a
wildcard, and discovery fell back to strict retrieval. Two answers disappeared from the pool.

Fixing the planner raised candidate coverage and Answer@10 **14/16 → 16/16**, without new model
weights or ranking parameters. Three cheap candidate rerankers—BM25, coverage then BM25, and
rare-term coverage—lowered early-answer and graded ranking metrics. We did not ship them.

The released model-free path was also measured on 100,284 synthetic messages: ten-result query
p50/p95 **36.9/77.9 ms**, first query **112 ms**, query-process peak **128.3 MiB**. Indexing took
about 6.1 minutes and had a separate memory peak. Background receipts are a scaling workload,
not 100,000 independently judged conversations or a slower-PC performance promise.

The exact published SDK artifact matched the measured search-module hashes. Telegram/MAX
published and installed binaries passed offline permission-question, reply and sender-filter
checks. These small binary checks establish delivery of the contract, not general search accuracy.

Evidence: [fix and candidate diagnostics](model-free/RANKING-VALIDATION.md),
[released-package verification](released/README.md).

## 7. Compact models improved answers but lost supporting evidence

The remaining eight old-template answers were all in the 300-candidate pool at **rank 62**.
That made ranking the bottleneck and ruled out a top-40 cascade for these misses. We compared
pinned TinyBERT and MiniLM-L6 using body or eligible parent context, 100 or 300 candidates,
and single-pair or batched inference. Relevance labels never entered model inputs.

MiniLM improved older Answer@10 **48/56 → 52/56**, but Evidence Recall@10 fell **90.6% → 81.3%**.
TinyBERT also lost support. Raw neural order, reciprocal rank fusion and preserving the first
three results all failed the replacement gates. Batched quantized inference sometimes changed
scores and order, so we evaluated execution modes separately.

The compact alternatives were practical sizes: TinyBERT assets **5.23 MB**, MiniLM **23.91 MB**.
The compact comparison's MiniLM worker peaked near **129.8 MiB** and scored top-100 English
queries at p95 about **302 ms**. These were native-worker measurements, not whole-CLI costs.
The size improvement did not erase the evidence-loss problem.

Evidence: [compact models, replacement gates and resources](compact/README.md).

## 8. We changed the model's job: supply extra evidence

The support loss suggested preserving the existing ten and adding two distinct model selections.
At the same twelve-result cutoff, this recovered older answers **48/56 → 52/56** and improved
Evidence Recall **90.6% → 93.8%**. It did not improve the first ten or establish answerability.

A new crowded fixture recovered answers **8/14 → 10/14**. Long messages exposed the model's
512-token limit: the unchanged worker aborted, so the follow-up explicitly excluded overlength
pairs from the original top-100 shortlist. It did not silently clip text or remove baseline hits.
The policy therefore cannot recover long answers outside the baseline.

The first new fixture had no useful baseline results at 11–12 and every twelve-result payload
fit under 4 KiB. Its passing result did not test displacement or a binding byte limit. We added
five targeted cases and tighter byte budgets. One case exposed a small nDCG regression when the
model swapped an answer and support at 11–12.

The stable merge keeps the same two model selections but orders them by their original search
positions. It fixed that observed regression and passed measured per-query answer/evidence/nDCG
checks on all **157 questions** across five sets and the tested budgets. It was designed after
viewing the failure, so these are regression results, not a new independent holdout success.

Unit counterexamples establish the remaining structural limits: preserving ten can still discard
useful evidence at 11–12, and a long addition can prevent a later answer fitting. Tight byte
budgets can erase the twelve-result gain. The simulated id/text JSON payload is not the CLI's
actual response schema or a model-token budget.

Evidence: [supplement design and results](supplement/README.md),
[frozen protocol and follow-up decisions](supplement/PROTOCOL.md).

## 9. A field test moved search past message text

On 2026-10-12 the owner used tg, memo and drive on a real project. A word said only in a voice note, and words
only in a file's name or text, were not found by a plain search. The owner ruled that a plain word looks in
message text, voice transcripts, file names and file text, ranked in that order. The first build cost ~270 ms per
search at 100k messages because it read every file name; a word index of file names (store version 5) brought it
back to 15–40 ms over text alone. The same day we compared our document search with qmd on the owner's notes and
Drive documents, to see whether a local hybrid engine finds documents we miss. It did not: once drive's documents had
vectors, which its sync does not compute by default, drive matched qmd's top 3 in 1.3 s against 11–25 s.

Evidence: [search everywhere](everywhere/README.md), [qmd on local documents](local-documents/README.md).

## 10. Rules find what a text mentions, cheaply

The owner wanted phones, e-mail addresses, links and documents found in messages, grouped by site, and chose
rules over a 10 MB phone library: "looks like a phone" is enough. On one person's 4,436 messages a full pass took
0.66 s and found 861 mentions in 256 kB; every phone found was a phone. Links written without `http` first caught
method calls in pasted program code; one rule fixed it. [mentions/](mentions/README.md).

## 11. Words and meaning together for meetings

The owner asks meetings both literal words and natural questions, and recognition garbles Russian words. cli-core#1738
ranks word hits and passage vectors together. On 48 invented meetings and 62 queries, combined found every literal fact
line first, as words did, where meaning alone missed 4 of 15 Russian literal queries. On questions it reached 67 %
against 96 % for meaning alone: a question the detector misses fails the whole search on its `?`, and the 0.8 floor
for e5-small drops correct passages that score 0.77–0.80. A probe showed the literal result is luck of the corpus: a
word hit whose passage the floor drops ties with the first meaning passage and loses the tie. After #1738 fixed all
three, combined answered 20 of 24 questions (83 %), kept literal words at 100 %, and the word hit wins the tie.
[meeting-hybrid/](meeting-hybrid/README.md).

## What we concluded

The most useful shipped gains came from retrieving the right evidence: question planning,
partial lexical matching, eligible replies and a small planner fix. A more complex ranker was
not automatically better. We rejected measured regressions instead of promoting an aggregate
answer gain that hid lost support.

For optional neural help, stable evidence supplementation is the strongest measured candidate.
Before rollout it needs independent judgments, a portable runtime and actual CLI latency/RAM
and response-size checks. More sweeps over the exposed fixtures would add little confidence.
Model-free discovery remains the production path, without a compulsory model download.

The experiments now live in `cli-testing/performance/search`; implementation tests stay beside
the SDK/client code. Public search and testing documentation were updated separately, keeping
reader explanations simple and deeper benchmark details here. Historical reports remain available;
this account does not replace their protocols or raw evidence.

## Search startup stages

The [startup measurement](startup/README.md) separates process, store and model costs on synthetic data.
Model loading dominates this component run; end-to-end CLI versus long-lived MCP comparison remains next.

## Compact evidence pipeline handoff

The [25 October feasibility check](compact-pipeline/README.md) inventories prior arithmetic/feature/
neural results and prepares a next-agent experiment sequence. The existing 136 MB multilingual model
and a 588 MB BGE export run on a small authored EN/RU diagnostic; the larger export does not improve
rank-one answers there. This is feasibility evidence, not a new held-out ranking comparison or a model
selection for shipping. Native context, candidate coverage, equal evidence budgets and cheap ranking
remain first; optional larger controls have explicit download/runtime/index accounting.

## Evidence pipeline: one cheap stage at a time

The [25 October evidence pipeline](evidence-pipeline/README.md) ran that sequence on five synthetic projects,
with sealed evaluation questions written by a separate agent. Published discovery found nothing for a quarter to
half of natural questions, because a trailing "?" parsed as a wildcard
([cli-core#1935](https://github.com/WireCatLabs/cli-core/pull/1935)). With that fixed, native context improved 7
eval questions and worsened none, and E5 fusion put the answer among the candidates for 94% of them. Diversity
changed nothing, and mMARCO was a wash (5 better, 4 worse, revocations lost), so it stays a comparator. Conflicts,
off-question bytes and abstention remain open.

## Vector search storage

The [25 October vector-index comparison](vector-index/README.md) measured Core's search by meaning on synthetic
stores of 100k and 1M chunks. The current scan takes 2.9 s warm and over a minute cold for one account's 385k
message chunks at 1M; joins and per-row reads cost more than the arithmetic. Packed blocks (1,024 vectors per row,
per account and type) and sqlite-vec `vec0` both cut the first query to about 0.2–0.4 s warm, exactly; cold, packed
took 2.4–3.4 s and `vec0` 1.4 s. Packed blocks need no native library, so they are the recommendation, with the SQL
scan kept for narrow filters, where every score-first layout loses results. ANN indexes were faster per query but cost an index open per process
and a second store to keep in step.

Meaning search over documents and notes still scanned every chunk after messages moved to the vector index; on one
archive that was most of `memo search all`'s time. Ranking them through the same index with the scan's own filters
gave the same results 100× faster ([notes-index](notes-index/README.md), 2026-10-27).

## Notes found by any part of a word

The owner wants notes found by a part of a word in any letter case. Notes, annotations and contact notes were
searched with `instr(lower(...))`: it missed two thirds of mixed-case Cyrillic matches and took 1.5–4 s on a
synthetic store five times today's size. Five indexes were compared on 20k and 100k synthetic notes; a contentless
trigram index over the same normalized text as the word index (A2) found what a folded column finds, in under
1 ms for a rare word, for +65% disk. cli-core store version 39 ships it, filling the old rows in 9.7 s at scale 1
([substring-notes](substring-notes/README.md), 2026-10-30).

## Field filters hold for notes found by meaning

WireCat Desktop sent `date:today` and `tag:work` to memo and drive and got about 20 notes that matched neither:
the meaning half embedded the whole query, fields included. On the owner's store every field-only query returned
20 hits outside its filter, and a Drive document's `date:` read its import time while the hit showed its Drive edit
time (4 of 20 in range). cli-core 0.496.0 embeds only the words and checks every meaning candidate against the
query's fields; both counts went to zero, so the Desktop can drop `--exact`
([notes-meaning-filters](notes-meaning-filters/README.md), 2026-10-31).

## Explicit syntax and narrow filters keep meaning in messages

`search messages --discover` ran strict search for any query with `-`, `NOT`, `OR` or brackets, so it gave no
meaning hits. cli-core #2254 keeps the whole query for the words. It adds meaning hits that must match every field
and excluded word, and it ranks a filter's own messages when the filter holds at most 100,000 messages. On the owner's
store, no hit broke the query (0 of 220), and explicit queries went from 0 to 10–17 meaning hits in 20. A 1,000-message
chat filter went from 9 hits to 20
([messages-meaning-filters](messages-meaning-filters/README.md), 2026-10-31).

## A question finds a reply that does not name its topic

In a project test run, a short reply that put off a piece of work was missed: it never named the work, and
`memo search messages` searched strictly, so reply context (section 4) never ran. `search all` already discovered a
question typed as a sentence. memo's message search now does the same: on ten synthetic topic-less replies, a
question found 0/10 before and 10/10 after; plain words still find none, by design. The same run's slow `search all`
came from reading every mail vector; the vector index gives the same answers about 5 times faster.

Evidence: [topic-less replies](topicless-replies/README.md), [mail meaning index](mail-meaning-index/README.md).

## Business data in `search all`

`search all` reads invoices, wallets and other business data in its `business` lane. On stores filled by the
streaming records import with 1,000 to 300,000 synthetic records, one warm lane call took about 1 ms at 1,000
records, 60–130 ms at 100,000 and 250–330 ms at 300,000. A query that finds one invoice costs about as much as one
that finds nothing, so the time follows the store's size, not the hits
([business-lane](business-lane/README.md), 2026-11-08).

## Word forms in Russian and Spanish

Exact word search found about a quarter of the relevant Russian messages and 39 % of the Spanish ones on public
treebanks, because it does not know that `квартиру` is a form of `квартира`. An index of Snowball stems, read after
the exact word index, raised recall to 0.88 in Russian and 0.96 in Spanish at precision 0.84 and 0.69. Trigram
neighbours reached lower recall with half the precision. The stem index shipped as store migration 15, and it passed
six of the seven gate numbers, then met the owner's relaxed query target of twice the exact search
([stemming](stemming/README.md), 2026-10-05).

## A pattern that starts with `*`

The owner asked for part-of-value matching by default. A pattern with a known start reads a slice of the word list;
`*word*` reads all of it. On a synthetic list of a million distinct words, listing them and testing each with
cli-core's automaton took 1.7-2.0 s, the whole time limit of a search. `*word*` in the text stays under the
expansion budget and its refusal suggests `word*`; names, chats, subjects, mailboxes and tags take patterns anywhere
([leading-wildcard](leading-wildcard/README.md), 2026-11-11).

Chat messages already keep a trigram index of their text, so cli-core now answers `*word*` there from it instead of
the word list. Timed through the whole search, it is no longer refused and takes 0.5-1.0 s at 1M messages; about
0.5 s of every search at that size is the coverage step, not the pattern. Mail, transcripts and file text keep the
word list ([infix-chat-text](infix-chat-text/README.md), 2026-11-11).

## The coverage step every search paid

That coverage step counted and dated every message of every chat on each search. Read off the trigger-kept count and
each chat's newest message on its time index, it takes 0.2 ms instead of 0.45 s at 1M messages, and `договор*` falls
from 478 ms to 31 ms. Word-end patterns (`*ени`) are now checked in the answer's order up to the page, so a frequent
one answers with a page instead of a refusal ([coverage-step](coverage-step/README.md), 2026-11-11).

## The readiness hint of a conversation search

`search conversations` took 12 s on a store with 950,000 messages. The vector search took under 2 s. The rest went to
the check behind the "changed since the last build" hint. That check runs for every built chat on every search. No
index was missing. Without planner statistics, SQLite read every chunk of the store once per chat. Forcing the join
order with `CROSS JOIN` took the check from 9.4 s to 0.7 s with the same answers, and the search from 12 s to 3 s
([conversation-readiness](conversation-readiness/README.md), 2026-11-16).

## Search conversations on a real store, and agents again (Experiment B)

An agent with `tg` should do no worse than an agent with a Telegram export and grep. On a copy of one person's store,
each search idea ran on 2 questions, then 5, then all 30 in two modes, and was rejected when an answer that search
already found lost more than 2 places. Ranking words by rarity inside each chat gave the biggest gain, and showing more
lines was always safe. A full-store markup for $7.76 reversed its sample win. A fresh set and a held-out set from a
separate writer kept one idea and held another. With agents, `tg` 0.135.0 tied with grep, 16.0 against 14.75 of 20. Its
losses came from usage errors and an unread skill, not from ranking
([experiment-b-rounds-12-14](experiment-b-rounds-12-14/README.md), 2026-11-24).

## Issues, projects and comments by meaning

cli-core 0.730.0 embeds a tracker's issues, projects and comments and fuses them with the word hits in `search all`. On
2,000 synthetic items under two accounts and 60 queries written before the runs, words alone found 25% of the targets in
the first ten: only exact words and some questions, because the tracker word index has no stems. Words + meaning found
87% with e5-small and 92% with EmbeddingGemma, and put 67% and 83% first. Each CLI search took 0.55 s and 0.85 s longer,
nearly all of it opening the model; with a warm model the lookup takes 6–25 ms. Putting the issue's key and title in
front of a comment found more comments (63% → 81%, 75% → 94%), but it turned `LGTM` into a near copy of its issue.
Leaving short comments out as well scored best or equal for both models, by one to three queries; with e5-small the
prefix still cost issue targets a little. Two accounts on one workspace show every hit twice, so ten results hold about
five items ([tracker-meaning](tracker-meaning/README.md), 2026-11-23).

## The first search all of the day

The owner's first `wcat search all` took 10.7 s, a repeat 3.7 s. With only the store pushed out of the OS cache, a
search took 7.2 s instead of 3.4 s and read 430 MB of the store back; the model, the runtime and the code cost nothing
measurable cold. A third of the reads is the `vec0` meaning index, and most of the rest is needed by the lanes as
built. Two pieces of maintenance work ran again and again for nothing: the mail index drain read the text of every
email attachment before each of 9 mail queries, and the meeting search read its whole word list for each meeting
account. Without them a warm search took 1.98 s instead of 2.20 s and read 338 MB instead of 377 MB
([search-all-first-run](search-all-first-run/README.md), 2026-11-29).

## What the meaning runtime sent to Microsoft

The owner found `~/.cache/Microsoft/DeveloperTools/.onnxruntime/` (a device id and `onnxruntime.db`) after a search.
Microsoft's native ONNX Runtime 1.30.0 turns telemetry on by default. In a sandbox where nothing could leave, a single
native session wrote both files, read `/etc/machine-id` and asked for `mobile.events.data.microsoft.com:443` 8 times
in two 45 s runs. `ORT_DISABLE_TELEMETRY=1` before the binding loads stops all of it. Under Bun, a `process.env` write
does not reach the library, so cli-core also sets it through libc there. Windows reads only `ORT_RUNNING_UNIT_TESTS`.
With the fix, Node and Bun wrote nothing and opened no socket ([onnx-telemetry](onnx-telemetry/README.md), 2026-11-29).

## A piece inside any title

The owner missed a file called "AsicMinerValue" when typing `miner` in Desktop's Documents page, and ruled that a 3+
letter piece inside any title or name matches, below whole-word hits. A plain scan of every title took about 120 ms a
piece on the owner's store and missed capitalised Cyrillic titles, because SQLite's `lower()` folds Latin letters only.
One trigram index per title column answered in under 2 ms. It cost 35 MB and 1.5 s to build on a 5.3 GB store, and
about 6 ms per 1,000 synced mails. cli-core store version 81 adds them, and `documents list` and `search events` then
found 14 and 13 of 15 pieces that had found nothing ([title-substring](title-substring/README.md), 2026-11-29).

## Word starts from 3 letters, and 1–2 letter queries

The engines matched a word's start from 4 letters, from 3, or never. Now every engine takes 3 letters, and a word that is
the whole query starts words at any length; inside a longer query function words and 1–2 letter words stay whole. On 100,000 synthetic messages 3-letter starts cost
little, because the word tables keep a `prefix='3'` index. A 1-letter start has none: `в` took 141 ms, in proportion
to the 44% of messages it matches, and ranking newest first saved only about 20%. A typing mode needs a cap for 1–2
letters. `--exact` kept its speed and hits ([word-starts](word-starts/README.md), 2026-11-29).

## Search all while typing (the Ctrl+K baseline, before P1 and P2)

Measured on cli-core `3e19f1118`, before the two sections above merged. Desktop's quick search runs `wcat search all`
once per query and wants results after 3 letters. On a 175 MB synthetic store (100k messages, 20k mail, every `search
all` kind), cli-core's `search all` took 21–32 ms p50 for 1–3 letters with `--exact` and 46–108 ms without, warm. wcat
as Desktop runs it took 0.6–0.9 s, most of it starting the process. With `--exact` every 3-letter and 1–2 letter hit was
a note, through the notes title tier: no messages, mail or meetings. A fresh writable copy with 1,000 rows written since
the last upkeep took 244–361 ms, against 4 ms for a read-only open; wcat fails on a store it cannot write. Cold, whole
words took about 0.8 s and sometimes hit the 2 s limit. The search parity packages re-run it before their pull requests
([search-all-quick](search-all-quick/README.md), 2026-11-29).

## Search all with a cold file cache (after P1–P4 and P3)

The re-run after P3 found cold searches about five times slower than the baseline. Measured commit by commit on the
same synthetic store, bytes read from the disk per cold search stayed at 11.7 MB until P2 and rose to 37.5 MB with it:
a 3-letter query now matches word starts, so `ana` has 3,154 message and 2,464 mail candidates instead of 0, and the
search reads each candidate's row before it keeps 20. P3's people lane adds a statement that reads every message of
each sender to find a private chat (37 MB alone on this store, its worst case; 1.8 MB and 12 ms with an index on
sender, outgoing and chat), and 45 MB more when people kinds are not stored yet. P1's
trigram tables and the read-only open added nothing. Time per byte depended on the moment: a cold random read took
0.13 ms or 2 ms on the same machine, which turned 37 MB into 1 s or 11 s. Fixes ranked by gain: the newest-rows window
for 3-letter quick queries, the covering index, then cutting candidates before reading rows in the default mode
([search-all-cold](search-all-cold/README.md), 2026-11-30).

## A message's chat, sender and date

The wcat benchmark against Mem0 found agents missing answers whose topic was only in the chat's title, the sender's
name or the date. cli-core #3606 matches a query word the text lacks against those three, at query time, when the
message holds another query word itself, and embeds each message under a header line with them. Replaying the
agents' own queries on the synthetic stores: a key record in the top 5 for 179 instead of 162 of 225 queries at 1x,
and 200 instead of 149 of 387 at 10x. Words alone gave one query; the header in the vectors gave the rest. A
title-only header was tried and rejected. One question answered by a mail (k08) lost at both sizes
([context-fields](context-fields/README.md), 2026-12-02).

## A month in the question, a mail's recipient

The month boost gave a hit inside the named period +0.5 on a `1 - rank/100` scale, so it passed up to 50 better
hits; on the agents' queries every lower gain scored better. cli-core #3667 sets 0.015 (a hit passes only the one above
it) and matches a name word against a mail's recipients as it does against the sender. Replaying all agent queries:
key record in the top 5 1x 415 → 422, 10x 263 → 270; at #1 245 → 259 and 181 → 190; no question worse, the date
questions included. An any-word fallback for a list of key words no record holds all of was measured and dropped: it
lowered the #1 count by 16 at each size ([ranking-faults](ranking-faults/README.md), 2026-12-03).

## Merging the sources

`search all` puts each source's best hit first, then the rest by cosine. One replay dumped every query's per-source
lists; 20 merges were then scored offline, checked against the CLI's own pages (all 1,186 matched). Weakening the head
rule (cosine alone, a minimum strength, rank fusion, per-source calibration) lost questions: cosines of mail threads
and messages are not on one scale, and the head keeps all-word hits that meaning scores low. A gain of 0.05 over the
cosine for hits that hold every query word raised the totals at both sizes with no question lost (1x top 5 422 → 435,
#1 259 → 273; 10x 270 → 273, 190 → 196). The any-word retry lost questions under every merge. The 10x u01 message is
not fixed: all its hits are meaning-only, and it loses to other short messages, not to long mails
([merge-sources](merge-sources/README.md), 2026-12-03).

## The remaining dev losses

On the dev set at 10x, wcat 3.10.17 loses u01, u03 and u06. Here is the cause of each:

- **u03 is the skill.** It allowed a second search only when no hit was about the question, so the agent answered
  half of a two-part question. wirecat's skill now searches again for the missing part.
- **u06 is reasoning.** The agent took a lure as the answer.
- **u01 is ranking plus wording.** On Mem0's query the cancel is #12. Without the person's surname it is #1: a full
  name pulls up that person's own messages by meaning. The agent's own queries used words from the stale answer.

No search change was built. The probes were the any-word OR (already rejected), two-word groups (worse) and leaving
out the surname (one query, and a risk to questions about what a person said)
([remaining-dev-losses](remaining-dev-losses/README.md), 2026-12-03).

The surname idea was then replayed on every agent query. Taking the surname, or the whole name, out of the meaning
query fixes u01 but loses questions whose answer is the named person's own messages. Both variants failed the rule
written before the replay, so nothing was built ([full-name-query](full-name-query/README.md), 2026-12-04).

Scoring each hit against both texts, with the name and without it, and keeping the higher cosine changes almost
nothing. The named person's own messages keep their higher scores from the text with the name, so u01 stays #12. It
failed its rule too, and nothing was built ([full-name-dual-score](full-name-dual-score/README.md), 2026-12-04).

## A replay gate before each release

cli-core 3.14.6 put person cards on page 1 of `search all` that the query never named, and no check saw it before
the release. The gate replays the benchmark agents' saved search calls on a 2,000-record slice of the synthetic
corpus, with no model call, the last wcat on npm against the candidate. It fails on unnamed person cards over 5% of
pages, on fewer answer records reached, and on a lost newest record in the first three calls. The pass rule was
written before the first run. The broken build fails it (person cards on 3 → 144 of 293 pages). The fixed build
fails it too, for two real losses (cli-core 3.15.1-dev, the same fix as the released 3.15.1), one of them cli-core
#3779
([replay-gate](replay-gate/README.md), 2026-12-06).

## How fast local embedding runs

A benchmark pilot embedded 4.4 conversation chunks a second, which scales to a day and a half for a 1M-message
archive. The load on the shared laptop explained most of it: 17.8 a second at load 6, 1.8 at load 50, same code.
More threads, more sessions and spinning off did not help. Padded batches moved short texts' vectors below cosine
0.9999, as in November; rows of one token count did not (0.99999), and gave about 1.2-1.4x at load 11-22 and
1.6-1.7x at load 45-54 once sync hands the model 128 texts a call. cli-core does this for EmbeddingGemma only: e5-small's 8-bit file
quantizes a call's texts together and drifts to 0.9927 even with same-length rows
([embedding-speed](embedding-speed/README.md), 2026-12-07).

## Which model on a small arm64 board

A Radxa Cubie A7A (2 Cortex-A76 and 6 Cortex-A55 cores, 6 GB) runs every model on the CPU. On 45 synthetic questions
the GGUF EmbeddingGemma put a key record in the top 10 for 40, the 4-bit ONNX file for 39, e5-large 39, e5-small 33.
The ONNX file embedded 2.32 chunks a second on the 2 A76 cores against 0.94 for the GGUF file on all 8, in 0.8 GB
instead of 1.1. 8 threads were at most 4% faster than 2 on the A76 cores, and 1.7 times slower for the ONNX file
([arm64-cpu-models](arm64-cpu-models/README.md), 2026-12-17).

## The person lane on a Telegram archive

One `wcat search` on a 954,000-message Telegram archive took 9.7 s, 15.7 s for a long question (a private profile
by stage). Most of it was the person lane: one contacts query per name-like word at 1.5 s, which found nobody,
because no Telegram path records a private chat's members. A private chat is now read as its partner's by id, the
query leads by the member index (1.8 s → 11 ms a word on a synthetic copy), and the GGUF model stays in the warm worker (2.9 s load, 15 ms a query). On a synthetic
store with 22,000 contacts `search all` went 6.0 → 1.4 s for short questions and 14.1 → 1.9 s for long ones; pages
that name no Telegram contact stayed hit for hit the same
([person-lane-latency](person-lane-latency/README.md), 2026-12-09).

## Coverage notes that can change the answer

On the owner's store every dated `wcat search all --compact` printed about 14 `# missing: coverage:` lines, a quarter
of the output, for accounts no hit came from, accounts never synced, and a Telegram account wrongly said to start
after the period asked (one chat synced in part reached back a week). Notes are now kept only for the hits' accounts
and the ones `--source` names, and for every account on an answer where no word was found. Dated queries got 33-37 %
shorter; `# more:` now prints the `--page 2` command instead of "change the words"
([coverage-notes](coverage-notes/README.md), 2026-12-11).

## Search all on the owner's store

On the owner's 10 GB store a `search all` read 2.1–2.9 GB from disk when the file cache was cold (19–60 s): meaning
search scans every vector of a partition, and the Telegram message partition alone is 1.36 GB. Running the lanes at
once would not help, since `node:sqlite` reads on one thread. Warm, the installed wcat 3.12.2 spent 4.4–7.2 s per
name-like word on the contacts query that cli-core 3.20.5 already fixed. Two warm costs left after it are fixed in
cli-core #3933: the organizations member count (1.03 → 0.01 s) and the mail thread cut (6.1 → 0.7 s on the 200
longest threads, same pieces). Unrelated hits for a one-word query came from meaning search; EmbeddingGemma has no floor, no
Gemma floor was ever measured, and e5-small's runs found none that kept the answers, so nothing changed ([search-all-real-store](search-all-real-store/README.md), 2026-12-11).

With the int8 index (store version 95) a cold search still read about 880 MB in 15–21 s. No index was missing: 500 MB
is the brute-force vector scan, and the store's pages are scattered (2.57 GB free pages; the int8 vector partition read
4–7× faster from a compact copy), so the cold read ran at 40–120 MB/s. Four statements read more than their answers
needed and are fixed in cli-core #3940: the messages words statement read whole rows for a sender id and walked every
message attachment (2.3 → 0.45 s cold), the note links scanned the table per note (0.5 → 0.03 s), and meaning inside a
notes filter checked liveness per chunk (1.0 → 0.3 s warm). Compacting the store is the owner's decision
([search-all-cold-reads](search-all-cold-reads/README.md), 2026-12-11).

With wcat 3.15.7 (cli-core 3.22.6) a cold `search all` took 13.7–19.6 s and read 1.7–1.9 GB. The vectors (int8 scan
2.4 s / 630 MB, rescore 1.7–2.9 s) were under a third of it. Five statements read 0.56–0.72 GB for rows they never
kept: the page's people ties ran for an empty page and listed every outgoing mail's recipients (330–600 MB), a chat
count read message rows, the messages lane counted hits nobody shows, the meetings lane counted vectors to learn
whether one exists, and the later lane read whole FTS vocabularies. cli-core #3974: 10.1–16.7 s, 1.0–1.3 GB, same
output; released in wcat 3.15.8 (cli-core 3.22.7), it measured 10.0–16.2 s cold and the replay's bytes. A 1-bit prefilter on the owner's 530,000 message vectors needs about 3,200 candidates to keep today's
recall@10 (0.995); rescoring them cold (0.9–1.0 s) takes back most of the saved scan, so it was not built
([cold-search-all-breakdown](cold-search-all-breakdown/README.md), 2026-12-16).

## Search by meaning without reading every vector

sqlite-vec's `vec0` is brute force: a search reads every vector of its partition, and the chat and date filters are
checked during that scan, so they do not cut the bytes (1,438 MB read cold with or without "one chat, last 30 days").
On the owner's 438,892 Telegram message vectors, an `int8[768]` index on today's sqlite-vec 0.1.9, quantized in SQL
and rescored on 100 candidates, kept recall@10 1.000 with every filter, cut a cold search 3.1 → 1.3 s (426 MB) and
the index by 1 GB. sqlite-vec 0.1.10-alpha.4's DiskANN read 12 MB (0.19 s) but reached recall@10 0.96, refuses
partition keys and metadata, silently ignores `rowid IN`, and took 272 s to delete 1,000 rows; its built-in rescore
keeps a second float copy and adds nothing over int8. A month partition key helps dated searches only. Recommended:
int8 in cli-core, a draft first ([ann-in-sqlite](ann-in-sqlite/README.md), 2026-12-11).

cli-core ships it as store version 95: an `int8` table per model, rescored on 200 candidates by the float vectors.
Through cli-core's own code on synthetic vectors it kept recall@10 1.000 at every model width (384–3,072), the index
3.8× smaller and warm time equal; the fill runs about 45,000 vectors a second, 2 s per writable open, while the float
index keeps serving. cli-core 3.21.0 searches (by scan), writes and checks a migrated store
([int8-vector-index](int8-vector-index/README.md), 2026-12-11).

## A vector index in its own file

The owner then asked for a separate index file next to SQLite. On 454,842 Telegram vectors and 40 new questions,
LanceDB 0.42 with IVF_PQ, its prefilter and `refineFactor(100)` at nprobes 100 kept recall@10 0.99–1.00 with no
filter, the last 30 days, one chat in the last 30 days and one big group, at about 0.1 s on a cold index (37–55 MB
read) against 1.1–1.4 s for int8 in SQLite; in a fresh process with its 241 MB library also cold, 0.54 s against
1.09 s. Its defaults reach only 0.16–0.44. It
costs a 241 MB native package per platform (none for Intel Macs), its own 1.4 GB copy of the vectors and a change log
to keep it in step; adding 1,000 vectors took 20 ms plus 0.1 s to reindex, and it made no network call. A usearch HNSW
file with a SQLite planner (exact below 20,000 rows, HNSW above) never reached 0.99, found 73 % for the big group,
cannot change a mapped file, and read most of the file cold with a filter. int8 (shipped above) stays the
no-dependency option; LanceDB is the owner's call ([vector-index-file](vector-index-file/README.md), 2026-12-11).

The owner chose LanceDB as an option (`vector_backend: lancedb`), int8 staying the default. Through cli-core's own code
on 200,000 synthetic vectors, asked for int8's 200 candidates, it was no faster cold: `refineFactor(100)` read 20,000
full vectors. Asked for four times the limit it keeps recall@10 ≥ 0.99 under all four filters and is 3–4× faster than
int8 warm, 3× cold with its library cached (0.26 against 0.81 s) and 1.2× with the library cold too. Catch-up of
10,000 new vectors takes 0.27 s, after a fix the run prompted (one id list made SQLite walk every embedding: 158 s for
5,000 ids)
([lancedb-backend](lancedb-backend/README.md), 2026-12-11).

On the owner's store LanceDB then lost to int8 (16-17 s against 13-15 s for a cold `search all`, a 7.2 GB folder). An
audit of his folder found cli-core's use of it at fault: refine 100 over four times the limit, widening with the same
refine (1.6 GB for one query), 45 of 83 queries on empty kind and account pairs, and a cleanup that kept the versions a
compaction had just replaced (3.5 GB). cli-core now refines 20, skips empty pairs and keeps one version. On a 253,000
vector replay of `search all` LanceDB reads 788 → 512 MB (83 → 37 queries) and a folder shrinks 3.2 → 0.8 GB on its
next upkeep; int8 still reads less there (351 MB). On the owner's store after the release (cli-core 3.22.6) a cold
`search all` took the same time with either backend (12-20 s) and LanceDB read 150-350 MB more, so int8 stays the
default and LanceDB an option ([lancedb-settings](lancedb-settings/README.md), 2026-12-15).

## Warm models in long-running processes

The owner ruled that models load on demand and unload after about 10 idle minutes. wcat's MCP server and the command
server Desktop keeps had no model holder of their own. Where the warm embedding worker runs (Linux with
`XDG_RUNTIME_DIR`), it already kept queries warm. Elsewhere each `search all` loaded EmbeddingGemma again: 470–890 ms
a call. cli-core's `keepModelsWarm()` keeps one copy in a child process, as the tg MCP server does: 100–160 ms after
the first call, and the child exits after the idle time ([warm-models](warm-models/README.md), 2026-12-13).

## One search on the owner's real questions

The paid agent rounds on the owner's Telegram archive mix search and reading. A free bench sends each of the 63
answerable questions to wcat and qmd once, with no agent, and scores by script whether an answer message is on the
first page or in the reads it offers. wcat (3.15.8 on cli-core 3.22.7) put an answer on the first page for 47 of 63,
qmd 2.9.0 with script-built queries for 9 (22 with its top 3 files read). Neither returned a whole list (0 of 5 lists,
wcat 3 of 23 items) or the latest value on the one question asking for it. Lists and latest values are the next wcat
fixes. One-to-one chats also pass less often (15 of 20 against 33 of 37 in groups, lists and latest left out), a gap
that needs more questions ([real-search-bench](real-search-bench/README.md), 2026-12-16).

Round 2 rewrote the keys (80 answerable questions, 9 lists and 5 latest values) and held 17 new questions out of wcat
development. With 100 hits instead of 20 most list items still did not appear while the right chat ranked 1 to 3: the
answers sat a few messages after a hit, sharing no word with the question. Of four settings tried on the development
set, the next 5 messages under each of the 20 hits did best (47 to 53 of 63). Run once on the shipped build, the
held-out set went from 11 to 14 of 17, none lost, at about 2.5 times the page tokens. Lists (4 of 9) and latest values
(3 of 5) moved little: what is left is reach, not page length (cli-core 3.22.10,
[real-search-bench](real-search-bench/README.md#round-2-keys-v5-and-the-messages-after-a-hit), 2026-12-17).
