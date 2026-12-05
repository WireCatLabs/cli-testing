# Message labels without an LLM: a small classifier bake-off (2026-12-01)

## Why this was run

The owner wants WireCat to label messages from messengers, mail and notes without a generative LLM. The labels are
spam/promo, automated/bot, and "worth remembering". A local model may see real data only if it sends nothing out at
run time. So the questions were:

1. Which cheap local classifier labels these well enough? The data is mostly Russian, with some English.
2. Does metadata (sender, chat type, links…) beat text, or add to it?
3. Does any candidate library try to reach the network?

The answer feeds the choice of a default labeller for WireCat. The research note behind the candidate list is kept
on the owner's machine and is not published.

## Setup

- **Machine:** AMD Ryzen AI 9 HX 370 laptop (24 logical CPUs), Linux 7.0. Every model ran with **4 threads**,
  because another benchmark ran at the same time. Speed numbers carry that noise.
- **Software:** Python 3.12.8, scikit-learn 1.9.1, onnxruntime 1.32.0 (Python wheel), tokenizers 0.23.3,
  model2vec 0.11.0, fasttext-numpy2-wheel 0.9.2. WireCat's own runtime was probed separately: onnxruntime 1.30.0,
  the native library `@wirecat/cli-core-onnx` 1.2.0 downloads.
- **Models** (pinned):
  - multilingual-e5-small, 8-bit ONNX: `Xenova/multilingual-e5-small@761b726d`, prefix `passage: `, mean pooling.
  - EmbeddingGemma 300M, 4-bit ONNX: `onnx-community/embeddinggemma-300m-ONNX@5090578d`, prefix
    `title: none | text: `, the model's `sentence_embedding` output.
    Both are the same files and settings as [cli-core `src/embeddings/models.ts:35-100`](https://github.com/WireCatLabs/cli-core/blob/main/src/embeddings/models.ts#L35-L100).
  - `minishlab/potion-multilingual-128M@73908c34` and `minishlab/blink-multilingual-64M@be0565fc` (model2vec).
- **Synthetic data:** 601 messages written from scratch for this test, in 100 chats. 71% are Russian. Chat types:
  169 1-1, 101 small group, 134 large group, 68 channel, 69 mail (subject + snippet), 60 service notices (banks,
  delivery, schools, government). 172 messages are under 20 characters and 4 are 500+.
  - Hard cases are included: promo that looks personal, a useful fact inside a bot notice, "ок, в 7" that fixes a
    meeting, spam with no link, phishing.
  - Labels: spam 108, bot 121, remember 113 of the 399 messages where it is scored, content type 38–42 per class over
    the 202 large-group and channel messages.
  - The label rules are in `data/LABEL-GUIDE.md`.
- **Label check:** a second, independent pass (a separate agent) relabelled a stratified 20% sample (121 messages)
  blind. Agreement: spam 100% (kappa 1.00), bot 99.2% (kappa 0.97), remember 97.5% (kappa 0.94, n=80), content
  92.7% (kappa 0.91, n=41). Both passes were Claude, so this agreement is optimistic. It shows the guide is clear,
  not that people would agree.
- **Freeze:** the data, the 5-fold split, the label guide and the decision rule were frozen and hashed before any
  model saw the data (`data/FREEZE.json`). The zero-shot label texts were frozen the same way
  (`data/zero_shot_labels.json`). The split is grouped by chat (no chat in both train and test), stratified on the
  label combination.
- **Public data:** `alt-gnome/telegram-spam@af298cd3` (CC0, Russian, 21,411 rows, no exact duplicates). One fixed
  stratified sample of 4,000 messages (1,310 spam) was used for every contestant, to keep the slow encoder in
  time. Text only: the set has no metadata.
- **Real-data smoke check:** the owner labelled 22 of his own Telegram messages. Models trained on all synthetic data
  were frozen and then scored on them. The texts were read only inside the scripts, with no network, and are not
  quoted anywhere. Only totals are reported here.

### Contestants

| Id | What | Trained on our labels? |
|---|---|---|
| rules | What WireCat ships today, reimplemented on the synthetic fields: the mail sender score (spam) and the messenger `is_bot` flag (bot) | No |
| meta only | Logistic regression on metadata only: sender is me, sender is a bot, chat type, chat size, forwarded, has link, length, hour, reply, sender's message count, mail flags | Yes |
| tfidf | Character 2–5-gram TF-IDF + logistic regression | Yes |
| fasttext | fastText supervised from scratch (no pretrained vectors), 50 epochs, char 2–5-grams, word bigrams | Yes |
| e5 / gemma / potion / blink | Logistic regression over the frozen embeddings | Yes (head only) |
| `+meta` | The metadata appended to the text features (fastText: as tokens) | Yes |
| `+meta stacked` | The text model's out-of-fold score (inner 3-fold by chat) plus the metadata, in a second logistic regression. **Added after the first look**: see "What changed after the freeze" | Yes |
| `+chat prior` | The score mixed 50/50 with the mean score of the other messages in the same chat (label propagation inside a chat, from predictions only) | Yes |
| zero-shot | Cosine of the message vector to a label description minus a "not this label" description. No training. The frozen variant picks its threshold on the training folds; `margin>0` uses no labels at all | No |

All logistic regressions: `class_weight="balanced"`, C=1, threshold 0.5.

### Metrics

- **Macro-F1:** binary tasks average the F1 of both classes; content type averages its 5 classes.
- **95% CI:** bootstrap over whole chats, 1,000 resamples.
- **PR-AUC:** average precision; for content, the mean of the 5 one-vs-rest values. It does not depend on a
  threshold, so it is the fair column for rules and zero-shot.
- **"Useful messages dropped":** the spam threshold is set where out-of-fold spam precision first reaches 0.95. The
  number is the share of remember=1 messages at or above that threshold.
- **msgs/s:** messages per second over the 601 synthetic messages: the median of 3 runs, no strace, no network,
  4 threads, mean message length ~85 characters. Load time includes one warm-up encode of 32 messages: model2vec's
  first call takes 2–8 s, and later calls are 1,000 times faster. For encoders the embedding dominates; the head adds microseconds.
  Load time is the median of 3 runs.
- **Size:** the model files on disk.
- With about 600 messages, **gaps under ~5 F1 points are noise**. Read the CIs.

### Network check

- `unshare -rn` is not permitted on this machine, so I used `bwrap --unshare-net`. Every inference and training run
  went in a new network namespace with no interfaces except a down loopback. Each run was under
  `strace -f -e trace=connect,sendto,sendmsg`, and `HF_HUB_OFFLINE=1` was set for the repeat runs.
- Each library was run 5 times on synthetic data. Then came 3 long runs each for e5 in Python (4,000 messages)
  and for WireCat's native runtime in Node (90 s), and 2 long runs each with `ORT_DISABLE_TELEMETRY=1`.
- The first runs, which built the vectors (including the real 22), ran under the same sandbox and strace. Their logs
  stayed on the machine (they are not in this folder); the real-set ones are kept private.
- The sandbox shares the file system, so Unix sockets would still work. The only Unix connects were to
  `/var/run/nscd/socket`, which does not exist here (ENOENT), so nothing reached a resolver outside.

## Results

### Short answer

- **No single winner, and nothing here is ready to ship on synthetic numbers alone.** The real 22 messages disagree
  with the synthetic results for spam and remember (see below).
- **ONNX Runtime telemetry: shipped WireCat is silent. A direct onnxruntime run is not, unless
  `ORT_DISABLE_TELEMETRY=1` is set.**
  - This test loaded onnxruntime directly: the Python wheel 1.32, and WireCat's native library 1.30 through a raw
    Node probe (`node-probe/probe.mjs`, which calls the package's `openNative`). Neither went through cli-core's
    loader.
  - In the no-network sandbox, both direct runs tried DNS for `mobile.events.data.microsoft.com`. That happened in
    every long run (3 of 3 per runtime, 32–40 queries), in every gemma run (5 of 5) and in some short e5 runs. The
    sandbox has no route, so nothing left the machine.
  - With `ORT_DISABLE_TELEMETRY=1` in the process environment, there were 0 attempts in 7 runs (2 long Python e5,
    2 long Node, 3 gemma). The Python call `onnxruntime.disable_telemetry_events()` alone did not stop it: 2 of 5
    runs still tried.
  - **Shipped WireCat already sets the switch.** cli-core main sets `ORT_DISABLE_TELEMETRY=1` and
    `ORT_RUNNING_UNIT_TESTS=1` before the native binding loads
    ([cli-core#3483](https://github.com/WireCatLabs/cli-core/pull/3483),
    `src/embeddings/onnx-runtime.ts:189-201`), and cli-testing#444 measured it silent. So this is not an open
    WireCat issue. It matters for anyone who runs onnxruntime outside cli-core, as this benchmark did.
  - The event queue at `~/.cache/Microsoft/DeveloperTools/.onnxruntime/onnxruntime.db` (209 events, plus a
    `deviceid` file) comes from such direct runs without the variable. Runs with the variable did not write to it.
    Payloads were not read.
  - The direct gemma run over the owner's 22 real messages tried 16 lookups, and the sandbox blocked them. A DNS
    lookup carries only the host name.
- **Network verdict per contestant:** e5 and EmbeddingGemma are silent in WireCat (the switch is set). In a direct
  run they need the variable or a no-network sandbox. potion, blink (model2vec), TF-IDF and fastText were silent in
  every run.

### Recommendation

The rule frozen before the data: pick the cheapest network-silent contestant within 3 macro-F1 points of the best,
per task. Gaps under 5 points are noise.

| Task | Best | Cheapest silent within 3 points | Pick |
|---|---|---|---|
| Spam/promo | gemma+meta stacked 92.3 (gemma alone 87.6) | none: fastText+meta 81.2 is 6–11 points behind | **EmbeddingGemma vectors + logistic regression.** It also wins the transfer to real Telegram spam (alt-gnome 97.5 vs e5 92.8, TF-IDF 84.5, fastText 70.2). If gemma is too slow, e5 + head is the next pick. |
| Bot/automated | metadata, 96.9 (all `+meta` rows tie) | meta only (no text) | **Metadata, not text.** A small model on `is_bot`, mail flags, sender history and chat type. Text alone tops out at 81. The synthetic metadata flatters this; check on real metadata first. |
| Worth remembering | gemma 87.6 | fastText+meta 85.9 (1.7 behind) | **Not decided.** By the rule, fastText. But on the real 15, every text model got 8–10 right, and saying "no" to everything gets 8. Only the chat-type prior worked (1-1 → remember). Needs a check on real labelled messages before any choice. |
| Content type (large groups, channels) | gemma+meta stacked 90.0, gemma 89.0 | none: e5 81.7 and blink+meta stacked 75.7 trail by 7+ | **EmbeddingGemma + head.** |

Why gemma, and its cost:
- It is the best or tied-best on every text-heavy task, and the only model that keeps its lead when tested on data it
  was not trained on.
- Its cost is speed: about **15 messages/s** on 4 threads, so 1M messages take about 18 hours. e5 does about
  190/s (about 1.5 hours). The static models do 120,000–470,000/s, fastText 53,000/s, TF-IDF 9,800/s.
- If WireCat already stores gemma or e5 vectors for messages (`conversations embed`), the head costs microseconds
  on top. I did not check what the owner's store holds (inferred, not verified).

Other hypotheses:
- **(a) Metadata only:** decides bot (96.9). Weak alone for spam (65.2), remember (74.5) and content (49.7).
- **(b) Metadata + text:** helps only when stacked. Plain concatenation hurt most text models (spam e5 78.2 → 71.9).
  Stacking added 0–5 points, which is within noise except for bot.
- **(c) Chat-level label propagation:** no gain anywhere. It cost up to 12 points on remember and content, because
  chats mix spam, chatter and facts.
- **(d) Zero-shot by cosine to label descriptions:** 8–30 points below a trained head on every task. Fine as a
  label-free start only. Best: gemma on remember (76.7) and e5 on alt-gnome transfer (71.9).
- **The shipped rules** catch little: mail score PR-AUC 0.31 on spam; the `is_bot` flag misses SMS banks, mail
  newsletters and service senders (bot F1 76.7).

### Useful messages a spam filter would drop

At the threshold where spam precision reaches 0.95 (out-of-fold):

| Contestant | Spam caught | Remember=1 messages dropped |
|---|---|---|
| gemma+meta stacked | 85% | 2 of 113 (1.8%) |
| gemma | 71% | 2 of 113 (1.8%) |
| fasttext+meta | 46% | 0 of 113 |
| e5 | 33% | 1 of 113 (0.9%) |
| fasttext | 24% | 0 of 113 |
| tfidf | 14% | 0 of 113 |
| rules (mail score) | 11% | 0 of 113 |

Full list: `results/TABLES.md`.

### The owner's 22 real messages (smoke check)

- 22 messages: 8 1-1, 7 small group, 7 large group or channel. Positives: 2 spam, 0 bot, 7 remember (scored on the
  15 that are not large).
- **Spam:** models trained on synthetic data over-flag real messages. Most rows flag 2–11 of the 20 non-spam
  messages. Best rows: e5+meta stacked 19 of 22 right (1 spam caught, 2 false alarms); gemma zero-shot 20 of 22
  (2 caught, 2 false alarms); fastText 20 of 22 (but it caught no spam).
- **Bot:** there are no bot messages. The `+meta` rows have no false alarms. Text-only rows flag 1–5, zero-shot up
  to 14.
- **Remember:** potion+meta 14 of 15, meta only 12 of 15. Both lean on "1-1 chat → remember". Text-only models got
  8–10 of 15, and answering "no" to all gets 8.
- With 22 messages, none of this is a ranking. It says synthetic training does not carry over cleanly to real
  chats, especially for remember.

### Per-task results (synthetic, 5-fold grouped by chat; main rows, every row in results/TABLES.md)

msgs/s and size are per model family (the head adds microseconds). Network is the verdict over all direct runs of that library (no cli-core loader), short and long, without `ORT_DISABLE_TELEMETRY`; shipped WireCat sets it, see above. "n/a" means no model library runs.

#### Spam / promo

| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s | Size | Network |
|---|---|---|---|---|---|
| gemma+meta stacked +chat prior | 92.8 [89.6–95.6] | 0.938 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| gemma+meta stacked | 92.3 [88.7–95.5] | 0.97 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| gemma | 87.6 [83.6–91.2] | 0.918 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| fasttext+meta | 81.2 [76.0–86.0] | 0.848 | 52,785 | 401 MB | silent (0 of 6 runs) |
| e5+meta stacked | 80.1 [75.6–84.8] | 0.824 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| tfidf | 78.9 [74.0–83.4] | 0.744 | 9,821 | 1 MB | silent (0 of 6 runs) |
| e5 | 78.2 [74.0–82.3] | 0.772 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| potion+meta stacked | 77.9 [73.2–82.2] | 0.764 | 120,875 | 531 MB | silent (0 of 6 runs) |
| fasttext | 77.6 [72.0–82.9] | 0.764 | 52,785 | 401 MB | silent (0 of 6 runs) |
| tfidf+meta stacked | 77.3 [71.9–82.5] | 0.741 | 9,821 | 1 MB | silent (0 of 6 runs) |
| potion | 76.5 [72.5–80.1] | 0.681 | 120,875 | 531 MB | silent (0 of 6 runs) |
| blink+meta stacked | 76.0 [70.7–80.8] | 0.782 | 473,271 | 268 MB | silent (0 of 6 runs) |
| blink | 74.5 [69.7–79.0] | 0.667 | 473,271 | 268 MB | silent (0 of 6 runs) |
| gemma zero-shot | 71.9 [66.6–76.7] | 0.6 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| e5 zero-shot | 69.1 [64.1–74.0] | 0.506 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| meta only | 65.2 [59.1–70.9] | 0.53 | — | — | n/a |
| rules (mail score >= 3) | 58.0 [48.5–66.7] | 0.31 | — | — | n/a |

#### Automated / bot

| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s | Size | Network |
|---|---|---|---|---|---|
| meta only | 96.9 [93.4–99.3] | 0.962 | — | — | n/a |
| tfidf+meta stacked | 96.9 [93.7–99.3] | 0.962 | 9,821 | 1 MB | silent (0 of 6 runs) |
| e5+meta stacked | 96.9 [93.3–99.3] | 0.964 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| potion+meta stacked | 96.9 [93.2–99.3] | 0.963 | 120,875 | 531 MB | silent (0 of 6 runs) |
| gemma+meta stacked +chat prior | 96.6 [93.1–99.2] | 0.96 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| gemma+meta stacked | 96.4 [92.8–99.1] | 0.969 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| blink+meta stacked | 96.4 [92.8–99.0] | 0.963 | 473,271 | 268 MB | silent (0 of 6 runs) |
| fasttext+meta | 92.4 [87.2–96.3] | 0.961 | 52,785 | 401 MB | silent (0 of 6 runs) |
| gemma | 81.4 [74.7–86.5] | 0.76 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| rules (is_bot flag) | 76.7 [65.7–85.2] | 0.545 | — | — | n/a |
| tfidf | 73.7 [66.2–80.1] | 0.577 | 9,821 | 1 MB | silent (0 of 6 runs) |
| e5 | 72.6 [66.0–78.3] | 0.702 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| potion | 72.3 [65.8–77.8] | 0.597 | 120,875 | 531 MB | silent (0 of 6 runs) |
| blink | 71.8 [65.6–77.3] | 0.569 | 473,271 | 268 MB | silent (0 of 6 runs) |
| fasttext | 70.0 [63.5–76.4] | 0.604 | 52,785 | 401 MB | silent (0 of 6 runs) |
| gemma zero-shot | 62.7 [56.1–69.0] | 0.389 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| e5 zero-shot | 57.0 [51.9–61.8] | 0.264 | 192 | 135 MB | **attempts** in 3 of 8 runs |

#### Worth remembering (1-1, small groups, mail, service DMs)

| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s | Size | Network |
|---|---|---|---|---|---|
| gemma | 87.6 [84.2–90.8] | 0.899 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| gemma+meta stacked | 87.3 [83.9–90.0] | 0.907 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| fasttext+meta | 85.9 [81.5–89.8] | 0.879 | 52,785 | 401 MB | silent (0 of 6 runs) |
| fasttext | 85.5 [81.8–88.9] | 0.853 | 52,785 | 401 MB | silent (0 of 6 runs) |
| gemma+meta stacked +chat prior | 84.8 [81.4–88.1] | 0.784 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| potion+meta stacked | 84.6 [80.7–88.2] | 0.857 | 120,875 | 531 MB | silent (0 of 6 runs) |
| tfidf | 82.6 [78.3–86.3] | 0.842 | 9,821 | 1 MB | silent (0 of 6 runs) |
| e5+meta stacked | 82.2 [77.6–86.1] | 0.852 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| potion | 82.1 [77.7–86.2] | 0.838 | 120,875 | 531 MB | silent (0 of 6 runs) |
| blink+meta stacked | 81.9 [78.0–85.2] | 0.822 | 473,271 | 268 MB | silent (0 of 6 runs) |
| e5 | 80.7 [76.4–84.7] | 0.854 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| tfidf+meta stacked | 80.1 [75.7–83.9] | 0.82 | 9,821 | 1 MB | silent (0 of 6 runs) |
| blink | 78.7 [74.6–82.8] | 0.757 | 473,271 | 268 MB | silent (0 of 6 runs) |
| gemma zero-shot | 76.7 [72.2–80.9] | 0.727 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| meta only | 74.5 [70.3–78.5] | 0.655 | — | — | n/a |
| e5 zero-shot | 67.8 [61.7–72.9] | 0.577 | 192 | 135 MB | **attempts** in 3 of 8 runs |

#### Content type in large groups and channels (5 classes)

| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s | Size | Network |
|---|---|---|---|---|---|
| gemma+meta stacked | 90.0 [85.9–94.1] | 0.955 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| gemma | 89.0 [85.1–92.6] | 0.946 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| gemma+meta stacked +chat prior | 86.9 [81.8–91.7] | 0.912 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| e5 | 81.7 [75.7–86.4] | 0.86 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| e5+meta stacked | 78.1 [72.0–83.7] | 0.849 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| blink+meta stacked | 75.7 [70.8–79.9] | 0.81 | 473,271 | 268 MB | silent (0 of 6 runs) |
| potion+meta stacked | 72.6 [66.1–78.5] | 0.789 | 120,875 | 531 MB | silent (0 of 6 runs) |
| blink | 69.3 [62.8–75.9] | 0.753 | 473,271 | 268 MB | silent (0 of 6 runs) |
| tfidf | 68.7 [61.9–74.7] | 0.746 | 9,821 | 1 MB | silent (0 of 6 runs) |
| tfidf+meta stacked | 67.1 [59.5–73.4] | 0.729 | 9,821 | 1 MB | silent (0 of 6 runs) |
| potion | 66.8 [59.0–73.5] | 0.733 | 120,875 | 531 MB | silent (0 of 6 runs) |
| gemma zero-shot | 63.0 [56.0–69.2] | 0.77 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| fasttext | 54.4 [48.7–59.2] | 0.626 | 52,785 | 401 MB | silent (0 of 6 runs) |
| meta only | 49.7 [42.7–55.0] | 0.526 | — | — | n/a |
| e5 zero-shot | 45.6 [40.3–50.9] | 0.602 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| fasttext+meta | 43.0 [36.8–48.5] | 0.583 | 52,785 | 401 MB | silent (0 of 6 runs) |


### alt-gnome/telegram-spam (4,000-message stratified sample, text only)

| Contestant | Train synthetic → test alt-gnome: macro-F1 [CI] | PR-AUC | 5-fold within alt-gnome: macro-F1 [CI] | PR-AUC |
|---|---|---|---|---|
| gemma | 97.5 [97.0–98.0] | 0.993 | 99.5 [99.3–99.7] | 0.999 |
| e5 | 92.8 [91.9–93.6] | 0.975 | 98.9 [98.6–99.2] | 0.999 |
| fasttext | 70.2 [68.5–71.8] | 0.834 | 98.7 [98.3–99.1] | 0.998 |
| potion | 81.6 [80.3–82.8] | 0.829 | 98.2 [97.8–98.6] | 0.997 |
| blink | 81.2 [79.8–82.5] | 0.854 | 98.1 [97.6–98.5] | 0.996 |
| tfidf | 84.5 [83.3–85.7] | 0.877 | 98.0 [97.5–98.4] | 0.998 |
| e5 zero-shot | 71.9 [70.3–73.6] | 0.857 | 82.9 [81.7–84.2] | 0.857 |
| gemma zero-shot | 63.8 [62.0–65.5] | 0.626 | 69.3 [67.8–70.8] | 0.626 |
| blink zero-shot | 50.9 [49.4–52.5] | 0.376 | 53.1 [51.5–54.6] | 0.376 |
| potion zero-shot | 44.5 [43.1–45.7] | 0.315 | 48.7 [47.2–50.1] | 0.315 |

The within-set column is likely inflated by near-duplicate spam campaigns. The transfer column is the honest one.

#### Owner's 22 real messages: every row (smoke check; trained on all synthetic, frozen)

| Contestant | Spam: correct of 22 (TP/FP/FN) | Bot: correct of 22 (FP) | Remember: correct of 15 (TP/FP/FN) | Remember F1 (positive class) |
|---|---|---|---|---|
| potion+meta (meta mostly missing) | 15 (2/7/0) | 22 (0) | 14 (7/1/0) | 0.93 |
| meta only (meta mostly missing) | 11 (2/11/0) | 22 (0) | 12 (7/3/0) | 0.82 |
| fasttext+meta stacked (meta mostly missing) | 13 (1/8/1) | 22 (0) | 12 (5/1/2) | 0.77 |
| gemma+meta (meta mostly missing) | 14 (2/8/0) | 22 (0) | 12 (5/1/2) | 0.77 |
| blink+meta (meta mostly missing) | 14 (2/8/0) | 22 (0) | 12 (6/2/1) | 0.8 |
| blink+meta stacked (meta mostly missing) | 15 (2/7/0) | 21 (1) | 12 (5/1/2) | 0.77 |
| tfidf+meta (meta mostly missing) | 13 (2/9/0) | 22 (0) | 11 (6/3/1) | 0.75 |
| tfidf+meta stacked (meta mostly missing) | 12 (2/10/0) | 22 (0) | 11 (4/1/3) | 0.67 |
| e5+meta (meta mostly missing) | 13 (2/9/0) | 22 (0) | 11 (6/3/1) | 0.75 |
| e5+meta stacked (meta mostly missing) | 19 (1/2/1) | 22 (0) | 11 (4/1/3) | 0.67 |
| potion+meta stacked (meta mostly missing) | 17 (2/5/0) | 22 (0) | 11 (4/1/3) | 0.67 |
| e5 zero-shot, margin>0 | 6 (2/16/0) | 13 (9) | 10 (4/2/3) | 0.62 |
| potion zero-shot | 18 (0/2/2) | 21 (1) | 10 (3/1/4) | 0.55 |
| potion zero-shot, margin>0 | 17 (2/5/0) | 18 (4) | 10 (4/2/3) | 0.62 |
| blink | 17 (1/4/1) | 17 (5) | 10 (3/1/4) | 0.55 |
| blink zero-shot, margin>0 | 14 (2/8/0) | 8 (14) | 10 (4/2/3) | 0.62 |
| tfidf | 16 (2/6/0) | 19 (3) | 9 (2/1/5) | 0.4 |
| fasttext | 20 (0/0/2) | 21 (1) | 9 (1/0/6) | 0.25 |
| e5 | 17 (2/5/0) | 17 (5) | 9 (2/1/5) | 0.4 |
| gemma | 18 (1/3/1) | 19 (3) | 9 (2/1/5) | 0.4 |
| gemma+meta stacked (meta mostly missing) | 18 (1/3/1) | 22 (0) | 9 (2/1/5) | 0.4 |
| blink zero-shot | 18 (1/3/1) | 13 (9) | 9 (3/2/4) | 0.5 |
| fasttext+meta (meta mostly missing) | 19 (1/2/1) | 22 (0) | 8 (1/1/6) | 0.22 |
| e5 zero-shot | 17 (0/3/2) | 21 (1) | 8 (1/1/6) | 0.22 |
| gemma zero-shot | 20 (2/2/0) | 16 (6) | 8 (1/1/6) | 0.22 |
| gemma zero-shot, margin>0 | 18 (2/4/0) | 14 (8) | 8 (2/2/5) | 0.36 |
| potion | 19 (1/2/1) | 18 (4) | 8 (0/0/7) | 0.0 |
| rules (mail score >= 3) (meta mostly missing) | 20 (0/0/2) | — | — | — |
| rules (is_bot flag) (meta mostly missing) | — | 22 (0) | — | — |

### Network check (no-network sandbox, strace, synthetic data)

| Library run | Runs with attempts | DNS queries per attempting run | Unix sockets reached |
|---|---|---|---|
| e5_python_ort1.32 | 0 of 5 | — | 0 |
| gemma_python_ort1.32 | 5 of 5 | 24, 24, 24, 32, 32 | 0 |
| potion_model2vec | 0 of 5 | — | 0 |
| blink_model2vec | 0 of 5 | — | 0 |
| tfidf_fasttext | 0 of 5 | — | 0 |
| e5_wirecat_node_ort1.30 | 0 of 5 | — | 0 |
| e5_python_ort1.32_long | 3 of 3 | 32, 32, 32 | 0 |
| e5_wirecat_node_ort1.30_long | 3 of 3 | 40, 40, 40 | 0 |
| e5_python_ort1.32_long_ORT_DISABLE_TELEMETRY | 0 of 2 | — | 0 |
| e5_wirecat_node_ort1.30_long_ORT_DISABLE_TELEMETRY | 0 of 2 | — | 0 |
| gemma_python_ort1.32_ORT_DISABLE_TELEMETRY | 0 of 3 | — | 0 |
| potion_model2vec_long | 0 of 1 | — | 0 |
| blink_model2vec_long | 0 of 1 | — | 0 |
| tfidf_fasttext_long | 0 of 1 | — | 0 |

Short runs: 601 messages, 1–45 s (gemma is the slow one). Long runs: 4,000 messages (Python e5) or 90 s of inference (Node, model2vec, TF-IDF + fastText). The repeat runs set `HF_HUB_OFFLINE=1`. The first vector-building runs did not, and their pattern was the same: model2vec silent, onnxruntime attempting. The `_ORT_DISABLE_TELEMETRY` rows set that variable.


## What changed after the freeze

- **Stacked `+meta` rows were added after the first look.** The frozen `+meta` rows simply join standardized
  metadata to TF-IDF or embedding columns. That lowered spam and remember scores for TF-IDF, e5 and the static
  models, because the metadata columns are about 20 times larger than text features and dominate the regularized
  model. The stacked variant is the usual fix. Both are reported. Treat the stacked rows as exploratory.
- **The label-free zero-shot row (`margin>0`) was added** next to the frozen zero-shot. The frozen one picks a
  threshold from labels, and the owner asked for "no training".
- **`has_link` on the real 22** uses the same pattern as the synthetic set, and the hour comes from the message time.

## What this does not measure

- **Synthetic text is cleaner than real chats.** Also, **the synthetic metadata was set per sender in line with the
  labels**: spammers have almost no history, phishing has a spoof flag, bank bots have `is_bot`. So "meta only"
  and the bot task look better on synthetic data than they will on real data. The alt-gnome transfer and the real
  22 are the counterweights. Neither has real metadata.
- **The real 22 is a smoke check, not a measurement.** It has 2 spam, 0 bot and 7 remember positives (in the 15 1-1
  and small-group messages). Its metadata is mostly missing: only the chat type and the time are known. Sender,
  bot flag, reply, forwarded and history are constants, so the meta rows there mean little. There is no chat id, so
  no chat prior.
- **The mail rule is partial.** Reimplemented: Spam folder +4, never opened +2, DKIM not passed +2, Reply-To
  elsewhere +1, brand spoof +3 (a flag, not the BRANDS parser), bulk never replied +1, replied −5. Not
  reimplemented: DMARC fail (needs headers and a date), young domain (needs RDAP lookups), disposable domain (needs
  the list). The threshold `>= 3` is mine: [cli-core `src/mail/rules.ts`](https://github.com/WireCatLabs/cli-core/blob/main/src/mail/rules.ts) takes a user-set `score_at_least`. Use
  PR-AUC to compare. Group moderation rules (flood, blocked names) were not reimplemented. **No shipped rule
  exists for remember or content type.**
- **alt-gnome within-set scores (98–99.5) are likely inflated.** There are no exact duplicates, but spam campaigns
  repeat with small changes. Near-duplicates were not removed. The transfer column (train synthetic, test
  alt-gnome) is the honest one.
- **Not measured:** 1-thread speed; batch-size effects; int8 or ONNX builds of the static models; fastText
  quantization (the full model is 400 MB, mostly the 2M-bucket hash table; `quantize()` or fewer buckets would cut
  it); English and Russian scored separately; a model2vec model distilled by us; USER2, Granite and other encoders
  from the research file; what the blocked onnxruntime telemetry would have sent (only DNS lookups were seen,
  because the sandbox has no route); the content of the queued telemetry payloads; and the WebAssembly build of
  onnxruntime that WireCat uses where the native one is missing.

## Files

- Data: [synthetic.jsonl](data/synthetic.jsonl), [folds.json](data/folds.json), [FREEZE.json](data/FREEZE.json),
  [LABEL-GUIDE.md](data/LABEL-GUIDE.md), [src/](data/src/) (the hand-written chats the set is built from),
  [zero_shot_labels.json](data/zero_shot_labels.json), [relabel/](data/relabel/) (the blind sample and the second
  pass). The alt-gnome sample is not copied: `scripts/prep_altgnome.py` rebuilds it from the pinned dataset commit.
- Scripts, in run order: `build_data.py`, `agreement.py`, `prep_altgnome.py`, `embed.py`, `evaluate.py`, `speed.sh`,
  `tables.py`; the network probes `netcheck.sh`, `netcheck_long.sh`, `netcheck_off.sh`, `netcheck_final.sh`,
  `train_light.py`, `long_light.py`, `ort_probe.py` and [node-probe/probe.mjs](node-probe/probe.mjs). Paths inside
  them are absolute constants for the machine that ran them (`/home/leemour/.cache/wcat-bench2/classifiers`); change
  `ROOT` to rerun. Python 3.12 venv with the versions under Setup; `uv pip install numpy scikit-learn onnxruntime
  tokenizers model2vec huggingface_hub pandas pyarrow fasttext-numpy2-wheel`.
- Results: [synthetic_cv.json](results/synthetic_cv.json), [altgnome.json](results/altgnome.json),
  [netcheck.csv](results/netcheck.csv), `speed_*_run*.json`, [timing_light.json](results/timing_light.json),
  [agreement.json](results/agreement.json), [TABLES.md](results/TABLES.md) (every row).
- Not published: the owner's 22 messages, their vectors, per-row predictions and the strace logs of the runs that read
  them. Only the totals in this page leave the machine.
