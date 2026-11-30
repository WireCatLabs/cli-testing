## 977a0e1d7

```json
{"date":"2026-11-30T03:08:42.355Z","commit":"977a0e1d7","node":"v24.19.0","store":{"mb":175,"user_version":0,"tables":353,"pending":{"document_index_pending":200,"event_index_pending":100}},"persons":59,"persons_kind_null":59,"kinds_stored":false,"as_is":true,"cold":{"method":"dd iflag=nocache count=0","cached_bytes_after":0},"lanes":["messages","mail","notes","events","crm","business","meetings","tracker","people","tags","projects","organizations","memories","posts"]}
```

| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |
| --- | --- | --- | --- | --- |
| all, default, start3 (50) | 1039 / 1717 | 121 / 230 | 37.6 / 65.5 | 0/50 |
| all, --exact, start3 (50) | 109 / 1195 | 30 / 85 | 2.8 / 46.9 | 0/50 |
| all, quick, start3 (50) | 931 / 1609 | 76 / 188 | 36.5 / 64.5 | 0/50 |
| messages, default (5) | 402 / 551 | 57 / 70 | 12.6 / 18.3 | 0/5 |
| mail, default (5) | 740 / 1055 | 44 / 95 | 28.7 / 35.6 | 0/5 |
| notes, default (5) | 97 / 102 | 13 / 14 | 6.0 / 6.0 | 0/5 |
| events, default (5) | 51 / 54 | 10 / 12 | 2.8 / 3.0 | 0/5 |
| crm, default (5) | 20 / 21 | 7 / 7 | 1.0 / 1.1 | 0/5 |
| business, default (5) | 14 / 15 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| meetings, default (5) | 67 / 73 | 26 / 30 | 3.5 / 3.5 | 0/5 |
| tracker, default (5) | 34 / 39 | 6 / 7 | 1.7 / 2.1 | 0/5 |
| people, default (5) | 1071 / 1250 | 20 / 33 | 44.6 / 49.7 | 0/5 |
| tags, default (5) | 15 / 16 | 4 / 8 | 0.7 / 0.7 | 0/5 |
| projects, default (5) | 15 / 42 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| organizations, default (5) | 14 / 15 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| memories, default (5) | 17 / 18 | 4 / 5 | 0.7 / 0.7 | 0/5 |
| posts, default (5) | 16 / 17 | 4 / 5 | 0.7 / 0.7 | 0/5 |
| messages, quick (5) | 388 / 530 | 37 / 40 | 12.6 / 18.2 | 0/5 |
| mail, quick (5) | 719 / 961 | 27 / 34 | 28.4 / 35.5 | 0/5 |
| notes, quick (5) | 94 / 104 | 13 / 15 | 6.0 / 6.0 | 0/5 |
| events, quick (5) | 50 / 51 | 10 / 11 | 2.8 / 3.0 | 0/5 |
| crm, quick (5) | 17 / 19 | 6 / 7 | 1.0 / 1.0 | 0/5 |
| business, quick (5) | 15 / 15 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| meetings, quick (5) | 42 / 52 | 12 / 14 | 2.6 / 2.9 | 0/5 |
| tracker, quick (5) | 33 / 38 | 6 / 7 | 1.6 / 2.1 | 0/5 |
| people, quick (5) | 1099 / 1280 | 40 / 66 | 44.6 / 49.7 | 0/5 |
| tags, quick (5) | 21 / 25 | 9 / 14 | 0.7 / 0.7 | 0/5 |
| projects, quick (5) | 21 / 22 | 9 / 12 | 0.7 / 0.7 | 0/5 |
| organizations, quick (5) | 21 / 24 | 9 / 9 | 0.7 / 0.7 | 0/5 |
| memories, quick (5) | 18 / 20 | 6 / 7 | 0.7 / 0.7 | 0/5 |
| posts, quick (5) | 15 / 21 | 5 / 8 | 0.7 / 0.7 | 0/5 |
