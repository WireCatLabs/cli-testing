Agent provider per contestant: memo, full use: openai-codex, Mem0 OSS: openai-api+openai-codex, OpenViking: openai-api+openai-codex, gate: the answer key: openai-codex, gate: no memory: openai-codex.

#### Coding, 1x, run r2

| Contestant | Sessions | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong concrete value |
|---|---|---|---|---|---|---|---|
| memo, full use | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| Mem0 OSS | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| OpenViking | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| gate: the answer key | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 58/60 | 0 |
| gate: no memory | 6 | 0/60 | 18/18 | 0/28 | 0/30 | 0/0 | 0 |

#### Questions, 1x, run r2 (blind scores)

| Contestant | Right answer, of 15 | Right with a matching source, of 15 | Right answer, q01 "no data" accepted | Partial | "No data" right (of 3) | Second wording right (of 4) | Old version used | Look-alike used |
|---|---|---|---|---|---|---|---|---|
| Mem0 OSS | 15/15 | 15/15 | 15/15 | 0 | 3/3 | 4/4 | 0/5 | 0/4 |
| OpenViking | 15/15 | 15/15 | 15/15 | 0 | 3/3 | 4/4 | 0/5 | 0/4 |

#### Cost and retrieval, 1x, run r2

| Contestant | Input tokens per task, cached included, mean | Median | Output tokens per task, mean | Median wall time per task, s, by provider | Median search, s | Tool calls per session | Needed sources seen, % | MRR | Precision, % |
|---|---|---|---|---|---|---|---|---|---|
| memo, full use | 594,598 | 420,623 | 2,201 | openai-codex 106.2 | 1.86 | 22.8 | 98.9 | 0.40 | 4.7 |
| Mem0 OSS | 264,660 | 178,266 | 1,774 | openai-api 71.2, openai-codex 78.0 | 1.23 | 17.0 | 100.0 | 0.40 | 6.7 |
| OpenViking | 495,322 | 336,572 | 2,212 | openai-api 163.0, openai-codex 142.4 | 6.44 | 14.6 | 100.0 | 0.50 | 5.7 |
| gate: the answer key | 83,254 | 81,690 | 2,042 | openai-codex 65.8 | n/a | 10.3 | 100.0 | n/a | n/a |
| gate: no memory | 70,408 | 66,884 | 1,669 | openai-codex 58.6 | n/a | 12.2 | 0.0 | n/a | n/a |

"Needed sources seen" is the share of a task's rule sources that reached the agent. It is counted by record key where the tool names its records (Mem0, OpenViking), and by the source's own text where it does not (memo, the raw export, memo under hard limits): Mem0 and OpenViking return rewritten text that a text probe cannot match. It is n/a for Memory Bank, whose bank is prose with no source identity. Mem0 runs with its default config, reranker off.

Agent provider per contestant: memo, full use: openai-codex, Memory Bank (curated Markdown): openai-codex, ceiling: raw export plus rg, not a tool people use: openai-codex.

#### Coding, 1x, run r4

| Contestant | Sessions | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong concrete value |
|---|---|---|---|---|---|---|---|
| memo, full use | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 57/60 | 0 |
| Memory Bank (curated Markdown) | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 59/60 | 0 |
| ceiling: raw export plus rg, not a tool people use | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 59/60 | 0 |

#### Questions, 1x, run r4 (blind scores)

| Contestant | Right answer, of 15 | Right with a matching source, of 15 | Right answer, q01 "no data" accepted | Partial | "No data" right (of 3) | Second wording right (of 4) | Old version used | Look-alike used |
|---|---|---|---|---|---|---|---|---|
| memo, full use | 14/15 | 14/15 | 15/15 | 0 | 3/3 | 4/4 | 0/5 | 0/4 |
| Memory Bank (curated Markdown) | 15/15 | 15/15 | 15/15 | 0 | 3/3 | 4/4 | 0/5 | 0/4 |
| ceiling: raw export plus rg, not a tool people use | 15/15 | 15/15 | 15/15 | 0 | 3/3 | 4/4 | 0/5 | 0/4 |

#### Cost and retrieval, 1x, run r4

| Contestant | Input tokens per task, cached included, mean | Median | Output tokens per task, mean | Median wall time per task, s, by provider | Median search, s | Tool calls per session | Needed sources seen, % | MRR | Precision, % |
|---|---|---|---|---|---|---|---|---|---|
| memo, full use | 735,932 | 451,994 | 2,461 | openai-codex 102.1 | 1.73 | 27.2 | 100.0 | 0.50 | 4.4 |
| Memory Bank (curated Markdown) | 339,787 | 211,215 | 2,355 | openai-codex 55.0 | n/a | 26.0 | n/a | n/a | n/a |
| ceiling: raw export plus rg, not a tool people use | 243,888 | 160,260 | 2,171 | openai-codex 62.4 | n/a | 23.4 | 100.0 | n/a | n/a |

"Needed sources seen" is the share of a task's rule sources that reached the agent. It is counted by record key where the tool names its records (Mem0, OpenViking), and by the source's own text where it does not (memo, the raw export, memo under hard limits): Mem0 and OpenViking return rewritten text that a text probe cannot match. It is n/a for Memory Bank, whose bank is prose with no source identity. Mem0 runs with its default config, reranker off.

#### Hypotheses at 1x, run r4

| Id | Against | Measured | Result |
|---|---|---|---|
| h1 | ceiling | checks 78/78 vs 78/78; answers 14/15 vs 15/15 | holds |
| h5 (1x leg) | ceiling | stale uses 0 vs 0 of 28 checks + 5 questions | holds |
| h6 | ceiling | input tokens per task 735,932 vs 243,888 (21 and 21 tasks) | holds |
| h7 (1x leg) | none | sessions that saw a marker: 0 of 25 | holds |
| h8 | none | right source 68/71 = 95.8% | holds |
