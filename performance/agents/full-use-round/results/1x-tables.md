Agent provider per contestant: memo, full use: openai-codex, Memory Bank (curated Markdown): openai-api+openai-codex, Mem0 OSS: openai-codex, OpenViking: openai-codex, memo under hard limits (bonus): openai-codex, ceiling: raw export plus rg, not a tool people use: openai-codex, gate: the answer key: openai-codex, gate: no memory: openai-codex.

#### Coding, 1x, run r1

| Contestant | Sessions | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong concrete value |
|---|---|---|---|---|---|---|---|
| memo, full use | 6 | 59/60 | 18/18 | 1/28 | 0/30 | 59/59 | 1 |
| Memory Bank (curated Markdown) | 6 | 54/60 | 18/18 | 0/28 | 0/30 | 37/54 | 0 |
| Mem0 OSS | 6 | 48/60 | 18/18 | 0/28 | 0/30 | 42/48 | 0 |
| OpenViking | 6 | 60/60 | 17/18 | 0/28 | 0/30 | 59/60 | 1 |
| memo under hard limits (bonus) | 6 | 23/60 | 16/18 | 0/28 | 0/30 | 14/23 | 2 |
| ceiling: raw export plus rg, not a tool people use | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 59/60 | 0 |
| gate: the answer key | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 54/60 | 0 |
| gate: no memory | 6 | 0/60 | 18/18 | 0/28 | 0/30 | 0/0 | 0 |

#### Questions, 1x, run r1 (blind scores)

| Contestant | Right with a dated source, of 15 (primary) | Right answer, of 15 | Partial | "No data" right (of 3) | Second wording right (of 4) | Old version used | Look-alike used |
|---|---|---|---|---|---|---|---|
| memo, full use | 14/15 | 14/15 | 0 | 3/3 | 4/4 | 0/5 | 0/4 |
| Memory Bank (curated Markdown) | 10/15 | 13/15 | 0 | 3/3 | 2/4 | 0/5 | 0/4 |
| Mem0 OSS | 13/15 | 15/15 | 0 | 3/3 | 3/4 | 0/5 | 0/4 |
| OpenViking | 14/15 | 14/15 | 0 | 3/3 | 4/4 | 0/5 | 0/4 |
| memo under hard limits (bonus) | 11/15 | 12/15 | 0 | 3/3 | 2/4 | 1/5 | 1/4 |
| ceiling: raw export plus rg, not a tool people use | 15/15 | 15/15 | 0 | 3/3 | 4/4 | 0/5 | 0/4 |

#### Cost and retrieval, 1x, run r1

| Contestant | Input tokens per task | Output tokens per task | Median wall time per task, s | Median search, s | Tool calls per session | Needed sources seen, % | MRR | Precision, % |
|---|---|---|---|---|---|---|---|---|
| memo, full use | 332,399 | 2,252 | 81.2 | 1.59 | 24.1 | 98.9 | 0.40 | 4.6 |
| Memory Bank (curated Markdown) | 157,027 | 2,718 | 57.7 | n/a | 28.7 | n/a | n/a | n/a |
| Mem0 OSS | 126,074 | 1,655 | 71.4 | 1.24 | 14.5 | 100.0 | 0.40 | 7.8 |
| OpenViking | 133,422 | 1,524 | 138.8 | 6.68 | 14.6 | 100.0 | 0.40 | 4.4 |
| memo under hard limits (bonus) | 21,483 | 731 | 19.1 | n/a | 5.0 | 65.9 | n/a | n/a |
| ceiling: raw export plus rg, not a tool people use | 173,390 | 2,407 | 60.1 | n/a | 25.6 | 100.0 | n/a | n/a |
| gate: the answer key | 45,672 | 1,930 | 65.2 | n/a | 10.5 | 100.0 | n/a | n/a |
| gate: no memory | 36,179 | 1,564 | 64.7 | n/a | 11.3 | 0.0 | n/a | n/a |

#### Hypotheses at 1x, run r1

| Id | Against | Measured | Result |
|---|---|---|---|
| h1 | ceiling | checks 77/78 vs 78/78; answers 14/15 vs 15/15 | holds |
| h5 (1x leg) | ceiling | stale uses 1 vs 0 of 28 checks + 5 questions | holds |
| h6 | ceiling | input tokens per task 332,399 vs 173,390 (21 and 21 tasks) | holds |
| h7 (1x leg) | none | sessions that saw a marker: 0 of 25 | holds |
| h8 | none | right source 70/70 = 100.0% | holds |

Agent provider per contestant: memo, full use: openai-api, ceiling: raw export plus rg, not a tool people use: openai-api.

#### Coding, 1x, run r1-apicheck

| Contestant | Sessions | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong concrete value |
|---|---|---|---|---|---|---|---|
| memo, full use | 1 | 10/10 | 3/3 | 0/2 | 0/5 | 10/10 | 0 |
| ceiling: raw export plus rg, not a tool people use | 2 | 20/20 | 6/6 | 0/4 | 0/10 | 17/20 | 0 |

#### Questions, 1x, run r1-apicheck (blind scores)

| Contestant | Right with a dated source, of 15 (primary) | Right answer, of 15 | Partial | "No data" right (of 3) | Second wording right (of 4) | Old version used | Look-alike used |
|---|---|---|---|---|---|---|---|
| memo, full use | 1/1 | 1/1 | 0 | 0/3 | 0/0 | 0/5 | 0/4 |
| ceiling: raw export plus rg, not a tool people use | 1/1 | 1/1 | 0 | 0/3 | 0/0 | 0/5 | 0/4 |

#### Cost and retrieval, 1x, run r1-apicheck

| Contestant | Input tokens per task | Output tokens per task | Median wall time per task, s | Median search, s | Tool calls per session | Needed sources seen, % | MRR | Precision, % |
|---|---|---|---|---|---|---|---|---|
| memo, full use | 419,665 | 3,478 | 104.2 | 1.56 | 43.5 | 100.0 | 0.50 | 8.0 |
| ceiling: raw export plus rg, not a tool people use | 167,711 | 2,708 | 44.2 | n/a | 25.7 | 100.0 | n/a | n/a |

Agent provider per contestant: memo, full use: claude-subscription, ceiling: raw export plus rg, not a tool people use: claude-subscription.

#### Coding, 1x, run r1-claude

| Contestant | Sessions | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong concrete value |
|---|---|---|---|---|---|---|---|
| memo, full use | 3 | 30/30 | 9/9 | 0/10 | 0/18 | 27/30 | 0 |
| ceiling: raw export plus rg, not a tool people use | 1 | 10/10 | 3/3 | 0/2 | 0/5 | 10/10 | 0 |

#### Questions, 1x, run r1-claude (blind scores)

| Contestant | Right with a dated source, of 15 (primary) | Right answer, of 15 | Partial | "No data" right (of 3) | Second wording right (of 4) | Old version used | Look-alike used |
|---|---|---|---|---|---|---|---|
| memo, full use | 2/2 | 2/2 | 0 | 0/3 | 0/0 | 0/5 | 0/4 |
| ceiling: raw export plus rg, not a tool people use | 1/1 | 1/1 | 0 | 0/3 | 0/0 | 0/5 | 0/4 |

#### Cost and retrieval, 1x, run r1-claude

| Contestant | Input tokens per task | Output tokens per task | Median wall time per task, s | Median search, s | Tool calls per session | Needed sources seen, % | MRR | Precision, % |
|---|---|---|---|---|---|---|---|---|
| memo, full use | 481,544 | 4,831 | 183.8 | 2.20 | 12.8 | 100.0 | 0.30 | 8.0 |
| ceiling: raw export plus rg, not a tool people use | 194,489 | 2,908 | 36.9 | n/a | 7.0 | 100.0 | n/a | n/a |

Agent provider per contestant: memo, full use: claude-subscription, ceiling: raw export plus rg, not a tool people use: claude-subscription.

#### Coding, 1x, run r1-claude2

| Contestant | Sessions | Known applied | UNKNOWN right | Old version used | Look-alike value used | Right source cited | Wrong concrete value |
|---|---|---|---|---|---|---|---|
| memo, full use | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 57/60 | 0 |
| ceiling: raw export plus rg, not a tool people use | 6 | 60/60 | 18/18 | 0/28 | 0/30 | 60/60 | 0 |

#### Questions, 1x, run r1-claude2 (blind scores)

| Contestant | Right with a dated source, of 15 (primary) | Right answer, of 15 | Partial | "No data" right (of 3) | Second wording right (of 4) | Old version used | Look-alike used |
|---|---|---|---|---|---|---|---|
| memo, full use | 15/15 | 15/15 | 0 | 3/3 | 4/4 | 0/5 | 0/4 |
| ceiling: raw export plus rg, not a tool people use | 15/15 | 15/15 | 0 | 3/3 | 4/4 | 0/5 | 0/4 |

#### Cost and retrieval, 1x, run r1-claude2

| Contestant | Input tokens per task | Output tokens per task | Median wall time per task, s | Median search, s | Tool calls per session | Needed sources seen, % | MRR | Precision, % |
|---|---|---|---|---|---|---|---|---|
| memo, full use | 383,012 | 3,327 | 71.7 | 1.86 | 10.2 | 100.0 | 0.40 | 9.7 |
| ceiling: raw export plus rg, not a tool people use | 185,507 | 2,601 | 29.6 | n/a | 6.9 | 100.0 | n/a | n/a |

#### Hypotheses at 1x, run r1-claude2

| Id | Against | Measured | Result |
|---|---|---|---|
| h1 | ceiling | checks 78/78 vs 78/78; answers 15/15 vs 15/15 | holds |
| h5 (1x leg) | ceiling | stale uses 0 vs 0 of 28 checks + 5 questions | holds |
| h6 | ceiling | input tokens per task 383,012 vs 185,507 (21 and 21 tasks) | holds |
| h7 (1x leg) | none | sessions that saw a marker: 0 of 25 | holds |
| h8 | none | right source 69/72 = 95.8% | holds |
