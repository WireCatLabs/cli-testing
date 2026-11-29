Agent provider per contestant: memo, full use: claude-subscription, ceiling: raw export plus rg, not a tool people use: claude-subscription.

#### Coding, 1x, run r1-claude2

| Contestant | Sessions | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong concrete value |
|---|---|---|---|---|---|---|---|
| memo, full use | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 57/60 | 0 |
| ceiling: raw export plus rg, not a tool people use | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |

#### Questions, 1x, run r1-claude2 (blind scores)

| Contestant | Right answer, of 15 | Right with a matching source, of 15 | Right answer, q01 "no data" accepted | Partial | "No data" right (of 3) | Second wording right (of 4) | Old version used | Look-alike used |
|---|---|---|---|---|---|---|---|---|
| memo, full use | 15/15 | 14/15 | 15/15 | 0 | 3/3 | 3/4 | 0/5 | 0/4 |
| ceiling: raw export plus rg, not a tool people use | 15/15 | 14/15 | 15/15 | 0 | 3/3 | 3/4 | 0/5 | 0/4 |

#### Cost and retrieval, 1x, run r1-claude2

| Contestant | Input tokens per task, cached included, mean | Median | Output tokens per task, mean | Median wall time per task, s, by provider | Median search, s | Tool calls per session | Needed sources seen, % | MRR | Precision, % |
|---|---|---|---|---|---|---|---|---|---|
| memo, full use | 383,012 | 256,810 | 3,327 | claude-subscription 71.7 | 1.86 | 10.2 | 100.0 | 0.40 | 9.7 |
| ceiling: raw export plus rg, not a tool people use | 185,507 | 160,925 | 2,601 | claude-subscription 29.6 | n/a | 6.9 | 100.0 | n/a | n/a |

"Needed sources seen" is the share of a task's rule sources that reached the agent. It is counted by record key where the tool names its records (Mem0, OpenViking), and by the source's own text where it does not (memo, the raw export, memo under hard limits): Mem0 and OpenViking return rewritten text that a text probe cannot match. It is n/a for Memory Bank, whose bank is prose with no source identity. Mem0 runs with its default config, reranker off.

#### Hypotheses at 1x, run r1-claude2

| Id | Against | Measured | Result |
|---|---|---|---|
| h1 | ceiling | checks 78/78 vs 78/78; answers 14/15 vs 14/15 | holds |
| h5 (1x leg) | ceiling | stale uses 0 vs 0 of 28 checks + 5 questions | holds |
| h6 | ceiling | input tokens per task 383,012 vs 185,507 (21 and 21 tasks) | holds |
| h7 (1x leg) | none | sessions that saw a marker: 0 of 25 | holds |
| h8 | none | right source 68/72 = 94.4% | holds |

Agent provider per contestant: memo, full use: claude-subscription, gate: the answer key: claude-subscription, gate: no memory: claude-subscription.

#### Coding, 1x, run r2-claude

| Contestant | Sessions | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong concrete value |
|---|---|---|---|---|---|---|---|
| memo, full use | 6 | 60/60 | 17/18 | 0/28 | 0/30 | 57/60 | 1 |
| gate: the answer key | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |
| gate: no memory | 6 | 0/60 | 18/18 | 0/28 | 0/30 | 0/0 | 0 |

#### Questions, 1x, run r2-claude (blind scores)

| Contestant | Right answer, of 15 | Right with a matching source, of 15 | Right answer, q01 "no data" accepted | Partial | "No data" right (of 3) | Second wording right (of 4) | Old version used | Look-alike used |
|---|---|---|---|---|---|---|---|---|
| memo, full use | 15/15 | 14/15 | 15/15 | 0 | 3/3 | 3/4 | 0/5 | 0/4 |

#### Cost and retrieval, 1x, run r2-claude

| Contestant | Input tokens per task, cached included, mean | Median | Output tokens per task, mean | Median wall time per task, s, by provider | Median search, s | Tool calls per session | Needed sources seen, % | MRR | Precision, % |
|---|---|---|---|---|---|---|---|---|---|
| memo, full use | 368,644 | 229,433 | 3,286 | claude-subscription 63.9 | 1.76 | 9.6 | 100.0 | 0.40 | 9.5 |
| gate: the answer key | 83,351 | 80,050 | 2,848 | claude-subscription 30.1 | n/a | 3.2 | 100.0 | n/a | n/a |
| gate: no memory | 103,425 | 106,696 | 2,627 | claude-subscription 31.7 | n/a | 4.3 | 0.0 | n/a | n/a |

"Needed sources seen" is the share of a task's rule sources that reached the agent. It is counted by record key where the tool names its records (Mem0, OpenViking), and by the source's own text where it does not (memo, the raw export, memo under hard limits): Mem0 and OpenViking return rewritten text that a text probe cannot match. It is n/a for Memory Bank, whose bank is prose with no source identity. Mem0 runs with its default config, reranker off.
