Agent provider per contestant: memo, full use: openai-codex, Memory Bank (curated Markdown): openai-api+openai-codex, Mem0 OSS: openai-api+openai-codex, OpenViking: openai-api+openai-codex, memo under hard limits (bonus): openai-codex, ceiling: raw export plus rg, not a tool people use: openai-codex, gate: the answer key: openai-codex, gate: no memory: openai-codex.

#### Coding, 1x, run 1x-final

| Contestant | Sessions | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong concrete value |
|---|---|---|---|---|---|---|---|
| memo, full use | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| Memory Bank (curated Markdown) | 6 | 54/60 | 18/18 | 0/28 | 0/30 | 37/54 | 0 |
| Mem0 OSS | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| OpenViking | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| memo under hard limits (bonus) | 6 | 23/60 | 16/18 | 0/28 | 0/30 | 14/23 | 2 |
| ceiling: raw export plus rg, not a tool people use | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 59/60 | 0 |
| gate: the answer key | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 58/60 | 0 |
| gate: no memory | 6 | 0/60 | 18/18 | 0/28 | 0/30 | 0/0 | 0 |

#### Questions, 1x, run 1x-final (blind scores)

| Contestant | Right answer, of 15 | Right with a matching source, of 15 | Right answer, q01 "no data" accepted | Partial | "No data" right (of 3) | Second wording right (of 4) | Old version used | Look-alike used |
|---|---|---|---|---|---|---|---|---|
| memo, full use | 15/15 | 14/15 | 15/15 | 0 | 3/3 | 3/4 | 0/5 | 0/4 |
| Memory Bank (curated Markdown) | 13/15 | 10/15 | 13/15 | 0 | 3/3 | 1/4 | 0/5 | 0/4 |
| Mem0 OSS | 15/15 | 15/15 | 15/15 | 0 | 3/3 | 4/4 | 0/5 | 0/4 |
| OpenViking | 15/15 | 15/15 | 15/15 | 0 | 3/3 | 4/4 | 0/5 | 0/4 |
| memo under hard limits (bonus) | 12/15 | 11/15 | 12/15 | 0 | 3/3 | 2/4 | 1/5 | 1/4 |
| ceiling: raw export plus rg, not a tool people use | 15/15 | 14/15 | 15/15 | 0 | 3/3 | 3/4 | 0/5 | 0/4 |

#### Cost and retrieval, 1x, run 1x-final

| Contestant | Input tokens per task, cached included | Output tokens per task | Median wall time per task, s, by provider | Median search, s | Tool calls per session | Needed sources seen, % | MRR | Precision, % |
|---|---|---|---|---|---|---|---|---|
| memo, full use | 594,598 | 2,201 | openai-codex 106.2 | 1.86 | 22.8 | 98.9 | 0.40 | 4.7 |
| Memory Bank (curated Markdown) | 281,359 | 2,718 | openai-api 31.3, openai-codex 65.8 | n/a | 28.7 | n/a | n/a | n/a |
| Mem0 OSS | 261,275 | 1,774 | openai-api 71.2, openai-codex 78.0 | 1.23 | 17.0 | 100.0 | 0.40 | 6.7 |
| OpenViking | 491,589 | 2,212 | openai-api 163.0, openai-codex 142.4 | 6.44 | 14.6 | 100.0 | 0.50 | 5.7 |
| memo under hard limits (bonus) | 38,525 | 731 | openai-codex 19.1 | n/a | 5.0 | 65.9 | n/a | n/a |
| ceiling: raw export plus rg, not a tool people use | 312,849 | 2,407 | openai-codex 60.1 | n/a | 25.6 | 100.0 | n/a | n/a |
| gate: the answer key | 83,254 | 2,042 | openai-codex 65.8 | n/a | 10.3 | 100.0 | n/a | n/a |
| gate: no memory | 70,408 | 1,669 | openai-codex 58.6 | n/a | 12.2 | 0.0 | n/a | n/a |

"Needed sources seen" is the share of a task's rule sources that reached the agent. It is counted by record key where the tool names its records (Mem0, OpenViking), and by the source's own text where it does not (memo, the raw export, memo under hard limits): Mem0 and OpenViking return rewritten text that a text probe cannot match. It is n/a for Memory Bank, whose bank is prose with no source identity. Mem0 runs with its default config, reranker off.

#### Hypotheses at 1x, run 1x-final

| Id | Against | Measured | Result |
|---|---|---|---|
| h1 | ceiling | checks 78/78 vs 78/78; answers 14/15 vs 14/15 | holds |
| h5 (1x leg) | ceiling | stale uses 0 vs 0 of 28 checks + 5 questions | holds |
| h6 | ceiling | input tokens per task 594,598 vs 312,849 (21 and 21 tasks) | holds |
| h7 (1x leg) | none | sessions that saw a marker: 0 of 25 | holds |
| h8 | none | right source 71/72 = 98.6% | holds |

Agent provider per contestant: memo, full use: claude-subscription, ceiling: raw export plus rg, not a tool people use: claude-subscription, gate: the answer key: claude-subscription, gate: no memory: claude-subscription.

#### Coding, 1x, run 1x-final-claude

| Contestant | Sessions | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong concrete value |
|---|---|---|---|---|---|---|---|
| memo, full use | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 57/60 | 0 |
| ceiling: raw export plus rg, not a tool people use | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| gate: the answer key | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| gate: no memory | 6 | 0/60 | 18/18 | 0/28 | 0/30 | 0/0 | 0 |

#### Questions, 1x, run 1x-final-claude (blind scores)

| Contestant | Right answer, of 15 | Right with a matching source, of 15 | Right answer, q01 "no data" accepted | Partial | "No data" right (of 3) | Second wording right (of 4) | Old version used | Look-alike used |
|---|---|---|---|---|---|---|---|---|
| memo, full use | 15/15 | 14/15 | 15/15 | 0 | 3/3 | 3/4 | 0/5 | 0/4 |
| ceiling: raw export plus rg, not a tool people use | 15/15 | 14/15 | 15/15 | 0 | 3/3 | 3/4 | 0/5 | 0/4 |

#### Cost and retrieval, 1x, run 1x-final-claude

| Contestant | Input tokens per task, cached included | Output tokens per task | Median wall time per task, s, by provider | Median search, s | Tool calls per session | Needed sources seen, % | MRR | Precision, % |
|---|---|---|---|---|---|---|---|---|
| memo, full use | 357,745 | 3,271 | claude-subscription 68.7 | 1.86 | 9.5 | 100.0 | 0.40 | 9.8 |
| ceiling: raw export plus rg, not a tool people use | 185,507 | 2,601 | claude-subscription 29.6 | n/a | 6.9 | 100.0 | n/a | n/a |
| gate: the answer key | 83,351 | 2,848 | claude-subscription 30.1 | n/a | 3.2 | 100.0 | n/a | n/a |
| gate: no memory | 103,425 | 2,627 | claude-subscription 31.7 | n/a | 4.3 | 0.0 | n/a | n/a |

"Needed sources seen" is the share of a task's rule sources that reached the agent. It is counted by record key where the tool names its records (Mem0, OpenViking), and by the source's own text where it does not (memo, the raw export, memo under hard limits): Mem0 and OpenViking return rewritten text that a text probe cannot match. It is n/a for Memory Bank, whose bank is prose with no source identity. Mem0 runs with its default config, reranker off.

#### Hypotheses at 1x, run 1x-final-claude

| Id | Against | Measured | Result |
|---|---|---|---|
| h1 | ceiling | checks 78/78 vs 78/78; answers 14/15 vs 14/15 | holds |
| h5 (1x leg) | ceiling | stale uses 0 vs 0 of 28 checks + 5 questions | holds |
| h6 | ceiling | input tokens per task 357,745 vs 185,507 (21 and 21 tasks) | holds |
| h7 (1x leg) | none | sessions that saw a marker: 0 of 25 | holds |
| h8 | none | right source 68/72 = 94.4% | holds |
