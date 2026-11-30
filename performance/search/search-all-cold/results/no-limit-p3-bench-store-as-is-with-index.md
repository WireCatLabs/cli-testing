## 977a0e1d7

```json
{"date":"2026-11-30T03:51:57.377Z","commit":"977a0e1d7","node":"v24.19.0","store":{"mb":176,"user_version":0,"tables":353,"pending":{"document_index_pending":200,"event_index_pending":100}},"persons":59,"persons_kind_null":59,"kinds_stored":false,"as_is":true,"cold":{"method":"dd iflag=nocache count=0","cached_bytes_after":0},"lanes":["messages","mail","notes","events","crm","business","meetings","tracker","people","tags","projects","organizations","memories","posts"]}
```

| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |
| --- | --- | --- | --- | --- |
| all, default, start3 (50) | 469 / 783 | 99 / 146 | 37.6 / 66.0 | 0/50 |
| all, --exact, start3 (50) | 52 / 497 | 20 / 37 | 2.8 / 47.2 | 0/50 |
| all, quick, start3 (50) | 439 / 1474 | 67 / 162 | 36.5 / 65.1 | 0/50 |
| messages, default (5) | 171 / 226 | 25 / 49 | 12.6 / 18.3 | 0/5 |
| mail, default (5) | 340 / 431 | 38 / 48 | 28.7 / 35.6 | 0/5 |
| notes, default (5) | 52 / 67 | 14 / 15 | 6.0 / 6.0 | 0/5 |
| events, default (5) | 30 / 31 | 10 / 12 | 2.8 / 3.0 | 0/5 |
| crm, default (5) | 14 / 15 | 7 / 12 | 1.0 / 1.1 | 0/5 |
| business, default (5) | 9 / 10 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| meetings, default (5) | 44 / 48 | 26 / 27 | 3.5 / 3.5 | 0/5 |
| tracker, default (5) | 19 / 27 | 6 / 7 | 1.7 / 2.1 | 0/5 |
| people, default (5) | 456 / 566 | 15 / 49 | 44.9 / 49.9 | 0/5 |
| tags, default (5) | 17 / 18 | 9 / 10 | 0.7 / 0.7 | 0/5 |
| projects, default (5) | 16 / 19 | 9 / 9 | 0.7 / 0.7 | 0/5 |
| organizations, default (5) | 16 / 17 | 8 / 9 | 0.7 / 0.7 | 0/5 |
| memories, default (5) | 18 / 40 | 10 / 10 | 0.7 / 0.7 | 0/5 |
| posts, default (5) | 17 / 18 | 9 / 12 | 0.7 / 0.7 | 0/5 |
| messages, quick (5) | 206 / 255 | 39 / 43 | 12.6 / 18.2 | 0/5 |
| mail, quick (5) | 325 / 404 | 28 / 31 | 28.4 / 35.5 | 0/5 |
| notes, quick (5) | 50 / 55 | 13 / 16 | 6.0 / 6.0 | 0/5 |
| events, quick (5) | 30 / 36 | 10 / 15 | 2.8 / 3.0 | 0/5 |
| crm, quick (5) | 15 / 16 | 7 / 12 | 1.0 / 1.0 | 0/5 |
| business, quick (5) | 10 / 12 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| meetings, quick (5) | 30 / 34 | 12 / 15 | 2.6 / 2.9 | 0/5 |
| tracker, quick (5) | 19 / 29 | 6 / 11 | 1.6 / 2.1 | 0/5 |
| people, quick (5) | 463 / 583 | 16 / 50 | 44.9 / 49.9 | 0/5 |
| tags, quick (5) | 17 / 18 | 10 / 10 | 0.7 / 0.7 | 0/5 |
| projects, quick (5) | 16 / 17 | 9 / 9 | 0.7 / 0.7 | 0/5 |
| organizations, quick (5) | 16 / 21 | 9 / 12 | 0.7 / 0.7 | 0/5 |
| memories, quick (5) | 17 / 18 | 9 / 9 | 0.7 / 0.7 | 0/5 |
| posts, quick (5) | 17 / 17 | 9 / 9 | 0.7 / 0.7 | 0/5 |
