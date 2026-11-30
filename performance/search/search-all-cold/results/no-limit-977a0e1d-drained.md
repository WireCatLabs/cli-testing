## 977a0e1d7

```json
{"date":"2026-11-30T03:50:22.609Z","commit":"977a0e1d7","node":"v24.19.0","store":{"mb":175,"user_version":0,"tables":353,"pending":{}},"persons":59,"persons_kind_null":0,"kinds_stored":false,"as_is":false,"cold":{"method":"dd iflag=nocache count=0","cached_bytes_after":0},"lanes":["messages","mail","notes","events","crm","business","meetings","tracker","people","tags","projects","organizations","memories","posts"]}
```

| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |
| --- | --- | --- | --- | --- |
| all, default, start3 (50) | 1004 / 1620 | 109 / 240 | 38.0 / 59.6 | 0/50 |
| all, --exact, start3 (50) | 90 / 903 | 20 / 49 | 2.8 / 39.2 | 0/50 |
| all, quick, start3 (50) | 926 / 1436 | 74 / 156 | 36.8 / 58.6 | 0/50 |
| messages, default (5) | 371 / 526 | 26 / 51 | 12.6 / 18.3 | 0/5 |
| mail, default (5) | 765 / 1075 | 50 / 93 | 28.6 / 35.6 | 0/5 |
| notes, default (5) | 101 / 108 | 14 / 16 | 6.2 / 6.5 | 0/5 |
| events, default (5) | 52 / 54 | 11 / 11 | 3.0 / 3.1 | 0/5 |
| crm, default (5) | 20 / 22 | 7 / 8 | 1.0 / 1.1 | 0/5 |
| business, default (5) | 15 / 15 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| meetings, default (5) | 68 / 77 | 26 / 31 | 3.5 / 3.5 | 0/5 |
| tracker, default (5) | 35 / 40 | 6 / 7 | 1.7 / 2.1 | 0/5 |
| people, default (5) | 819 / 836 | 12 / 21 | 37.3 / 37.4 | 0/5 |
| tags, default (5) | 16 / 17 | 5 / 6 | 0.7 / 0.7 | 0/5 |
| projects, default (5) | 17 / 18 | 5 / 6 | 0.7 / 0.7 | 0/5 |
| organizations, default (5) | 16 / 16 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| memories, default (5) | 18 / 52 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| posts, default (5) | 17 / 17 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| messages, quick (5) | 389 / 524 | 38 / 42 | 12.6 / 18.2 | 0/5 |
| mail, quick (5) | 765 / 977 | 58 / 62 | 28.4 / 35.4 | 0/5 |
| notes, quick (5) | 120 / 129 | 31 / 35 | 6.2 / 6.6 | 0/5 |
| events, quick (5) | 57 / 76 | 14 / 24 | 3.0 / 3.1 | 0/5 |
| crm, quick (5) | 18 / 21 | 7 / 10 | 1.0 / 1.0 | 0/5 |
| business, quick (5) | 16 / 18 | 4 / 5 | 0.7 / 0.7 | 0/5 |
| meetings, quick (5) | 44 / 53 | 13 / 15 | 2.6 / 2.9 | 0/5 |
| tracker, quick (5) | 39 / 56 | 6 / 7 | 1.6 / 2.1 | 0/5 |
| people, quick (5) | 815 / 877 | 13 / 38 | 37.3 / 37.4 | 0/5 |
| tags, quick (5) | 21 / 21 | 10 / 10 | 0.7 / 0.7 | 0/5 |
| projects, quick (5) | 20 / 20 | 9 / 10 | 0.7 / 0.7 | 0/5 |
| organizations, quick (5) | 21 / 22 | 9 / 11 | 0.7 / 0.7 | 0/5 |
| memories, quick (5) | 22 / 22 | 9 / 10 | 0.7 / 0.7 | 0/5 |
| posts, quick (5) | 20 / 21 | 9 / 11 | 0.7 / 0.7 | 0/5 |
