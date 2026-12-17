# Ranking `tg discover` results by words and meaning together

## Why it was run

The owner looks for WireCat leads in public Telegram channels and groups: posts by people who need an agent that
reads their Telegram, mail and notes, and chats where such people gather. `tg discover` ranked both by word match
only, and that hurt in two ways:

- `discover messages`: on short technical queries the top 10 filled with job ads and digests that merely contained
  the words, and posts that said the same thing in other words were missed.
- `discover chats`: a group whose title said the topic in another word form missed it, and chats the owner's own chats
  mention for other reasons (memes, job boards) filled the top.

The questions:

1. Does ranking kept posts by meaning find more leads than words, and with which model: e5-small, EmbeddingGemma, or
   either one joined with the words?
2. Does the shipped ranking for posts keep what the prototype found?
3. Does the same join, applied to chats, put more on-topic chats into the top and fewer off-topic ones?

The answers fed two decisions: build the words + e5-small hybrid for `discover messages`
([tg-cli #1036](https://github.com/WireCatLabs/tg-cli/pull/1036), tg 0.149.8), and use it for `discover chats` too
([tg-cli #1044](https://github.com/WireCatLabs/tg-cli/pull/1044), on main for tg 0.149.10).

## Setup

- Dates: 2026-12-15 (posts) and 2026-12-17 (chats). Machine: a Linux x64 laptop, AMD Ryzen AI 9 HX 370, 8 threads,
  ONNX Runtime 1.30 native, from cli-core's own runtime and models in `~/.local/share/WireCat`.
- Data: copies of the owner's real discovery catalog (`discovery.db`, what `tg discover` saved from public
  channels and groups). Every run read a copy, with no network (`bwrap --unshare-net`) and no Telegram call.
- Hybrid: reciprocal rank fusion (RRF, k=60) of the word rank and the cosine rank, copies joined by tg's `textKey`
  (the first 200 characters, lower case). The formula was fixed before any labelling and not tuned after.
- This page gives totals only. The queries, topics, chat names, post texts and per-query rows are in the private
  report `cli-private/reports/2026-12-17-discover-hybrid.md`.

### 1. Posts, prototype

- tg 0.149.6, cli-core 3.22.5. 2,010 kept posts from candidate chats.
- 6 lead queries in Russian or mixed Russian and English, as the owner phrases a need.
- 5 methods: **words** (`tg <profile> discover messages "<query>" --offline --all --json`), **e5**
  (multilingual-e5-small, 8-bit, 384 dimensions), **gemma** (EmbeddingGemma 300M q4 ONNX, 768 dimensions), and
  **hybrid-e5**, **hybrid-gemma**.
- Labels: the union of every method's top 15 over all 6 queries, 186 distinct texts, shuffled by a hash, shown as
  text only (no query, method, score or rank), the first 900 characters. 2 = an explicit need or a home-made
  solution, 1 = the right audience without a need, 0 = off topic. The decision used the strict labels: news about
  someone else's product counts as 1, not 2. Metrics: P@10 of label 2, nDCG@10 with gain 2^g − 1 and the ideal
  from the query's whole labelled pool, and "leads", distinct label-2 posts in the top 10 of all queries.

```sh
node posts-embed.mjs <cli-core dir> <copy>/discovery.db <work> e5-small <models dir> queries.txt
node posts-embed.mjs <cli-core dir> <copy>/discovery.db <work> embeddinggemma <models dir> queries.txt
# words<N>.json for each query N, in the order of queries.txt:
tg <profile> discover messages "<query>" --offline --all --json > <work>/words<N>.json
node posts-rank.mjs <work>        # rankings.json and the blind pool.txt
node posts-score.mjs <work>       # reads labels.txt: "<pool id> <0|1|2>" a line
```

### 2. Posts, the shipped code

- The #1036 branch (released in tg 0.149.8, cli-core 3.22.7), run through its built modules on a copy of the catalog.
  The meaning half lists a post the words missed when its cosine is at least 0.8 and it is among the 100 nearest.
- The same 6 queries, old (words) against new (hybrid) top 10.
- No new labels: the prototype's labels were reused, so only posts that appeared in the prototype's top 5 lists have
  one. 37 of the old 60 slots and 43 of the new 60 were rated. The script for this check was not kept; the numbers
  come from the #1036 description.

### 3. Chats

- The #1044 branch, built on tg 0.149.9 and cli-core 3.22.8. Each candidate chat gets a profile (title, description,
  its 5 newest kept posts, minus texts posted in more than one chat), embedded with e5-small. 2,962 profiles in the judged run.
- A chat no source ranked is listed when its profile is among the 30 nearest and its cosine is at least 0.85.
- 6 of the owner's discover topics, each with its extra words.
- Labels: old ∪ new top 20 per topic, shuffled, no list marks, rated by a fresh agent that had not seen the
  rankings: 2 on topic, 1 adjacent, 0 off topic. On topic below means a label of 1 or more.

```sh
# topics.json: [{ "topic": "...", "also": ["...", "..."] }]
node chats-eval.mjs <tg-cli worktree> <copy>/discovery.db <out> <account> topics.json 0.85 30
node chats-blind.mjs prepare <out>/chats-f0.85-n30.json <out> topics.json   # judge-sheet.json for the judge
node chats-blind.mjs score <out>/chats-f0.85-n30.json <out>                 # reads <out>/labels.json
```

`<account>` is the tg account whose observations rank the chats. It is passed explicitly.

## Results

### 1. Posts, prototype: mean of 6 queries, strict labels

| Method | P@10 (label 2) | nDCG@10 | Leads in top 10 |
|---|---:|---:|---:|
| words (before) | 0.22 | 0.36 | 8 |
| e5 | 0.22 | 0.47 | 8 |
| gemma q4 | 0.27 | 0.51 | 8 |
| **hybrid-e5** | **0.32** | **0.55** | **12** |
| hybrid-gemma | 0.25 | 0.53 | 10 |

- P@10 of label 1 or more (the right audience): words 0.55, every meaning method 0.70–0.72.
- hybrid-e5 had a lower nDCG@10 than words on none of the 6 queries. On one it was level (0.47 against 0.46).
- Speed, all 2,010 posts: e5-small 24.7 s (81 posts/s), EmbeddingGemma q4 272 s (7.4 posts/s). 6 queries: 12 ms
  against 74 ms.

### 2. Posts, the shipped code

| | words (before) | hybrid (shipped) |
|---|---:|---:|
| Label-2 posts in the top 10 of 6 queries | 12 | 17 |
| Label 1 or more in the top 10 of 6 queries | 24 | 30 |
| Slots with a label, of 60 | 37 | 43 |

- 29 of the prototype's 30 hybrid-e5 top-5 posts are in the shipped top 5.
- The first run embedded 1,857 distinct texts in about 35 s. Cached reruns took 0.1–0.2 s per query.

### 3. Chats: 6 topics

| | before | hybrid |
|---|---:|---:|
| On topic in the top 10, of 60 | 46 | 54 |
| On topic in the top 20, of 120 | 82 | 102 |
| Off topic in the top 20, of 120 | 38 | 18 |

- 5 of 6 topics gained in the top 20. One lost a chat in the top 10, and another lost one in the top 20.
- The first run embedded about 2,960 chat profiles in 30–55 s (34 s in the judged run), later runs took under 1 s
  per topic.
- Thresholds: e5 cosines between a topic and the profiles have a median of 0.80–0.82, so the posts' floor of 0.8
  would admit about 80% of chats. Hence 0.85 and at most 30 meaning-only chats.

## What it showed

- Meaning alone finds the audience, not the need. Every meaning method raised P@10 of label 1 or more from 0.55 to
  0.70–0.72, but only the hybrid with e5 raised the explicit needs: 0.32 against 0.22, 12 distinct leads against 8.
- Words fail most on short technical queries, where job ads and digests carry both words. Meaning fails on
  conversational phrasings of a need. The hybrid covers both and was worse than words on none of the 6 queries.
- e5-small is the model: 11 times faster than EmbeddingGemma q4 on this CPU, and better inside the hybrid (nDCG 0.55
  against 0.53, 12 leads against 10).
- The shipped code kept what the prototype found (29 of 30 top-5 posts), and added more labelled leads to the top 10
  (12 → 17). Part of that gain may come from the unequal label coverage, see below.
- For chats the same join halved the off-topic chats in the top 20 (38 → 18) and added 20 on-topic ones.
- e5 cosines are compressed: a floor alone lets most of the catalog through. Both commands need a "nearest N" cap
  as well as the floor.

## Not measured

- **A small query set.** 6 queries for posts and 6 topics for chats, all in Russian or mixed with English. The posts
  pool had only 14 strict leads in all. The gap between hybrid-e5, gemma and hybrid-gemma (nDCG 0.51–0.55) is within
  noise. The gap to words (+0.19 nDCG) is steadier, and +4 leads shows a direction, not a size.
- **One judge.** The posts were labelled by one agent, which had seen the first 3 words snippets of each query
  before labelling, so not fully blind. The chats were judged by one fresh agent. No second judge and no agreement
  figure.
- **Partial labels in the shipped posts check.** It reused the prototype's labels: 37 of the old 60 slots against 43
  of the new 60 had one, and an unrated slot counts as 0, which favours the new list.
- **No live Telegram run.** All three ran offline on copies of the catalog. New posts embedded as they arrive, cold
  start of the `tg` process and the speed on another machine were not measured.
- EmbeddingGemma's GGUF variant (`embeddinggemma-gpu`, WireCat's default for search), a reranker, chunking of long
  posts, and English queries.
