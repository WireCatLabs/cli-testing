## 977a0e1d7

```json
{"date":"2026-11-30T03:52:55.485Z","commit":"977a0e1d7","node":"v24.19.0","store":{"mb":177,"user_version":0,"tables":353,"pending":{}},"persons":59,"persons_kind_null":0,"kinds_stored":false,"as_is":false,"cold":{"method":"dd iflag=nocache count=0","cached_bytes_after":0},"lanes":["messages","mail","notes","events","crm","business","meetings","tracker","people","tags","projects","organizations","memories","posts"]}
```

| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |
| --- | --- | --- | --- | --- |
| all, default, start3 (50) | 456 / 590 | 96 / 132 | 37.7 / 50.6 | 0/50 |
| all, --exact, start3 (50) | 49 / 59 | 18 / 24 | 2.8 / 3.8 | 0/50 |
| all, quick, start3 (50) | 176 / 223 | 44 / 56 | 15.5 / 19.3 | 0/50 |
| messages, default (5) | 167 / 236 | 25 / 27 | 12.6 / 18.3 | 0/5 |
| mail, default (5) | 396 / 459 | 43 / 44 | 28.6 / 35.6 | 0/5 |
| notes, default (5) | 55 / 59 | 17 / 44 | 6.2 / 6.5 | 0/5 |
| events, default (5) | 30 / 32 | 10 / 11 | 3.0 / 3.1 | 0/5 |
| crm, default (5) | 14 / 16 | 7 / 8 | 1.0 / 1.1 | 0/5 |
| business, default (5) | 10 / 10 | 4 / 6 | 0.7 / 0.7 | 0/5 |
| meetings, default (5) | 46 / 48 | 26 / 29 | 3.5 / 3.5 | 0/5 |
| tracker, default (5) | 20 / 24 | 6 / 21 | 1.7 / 2.1 | 0/5 |
| people, default (5) | 16 / 20 | 6 / 12 | 1.3 / 1.8 | 0/5 |
| tags, default (5) | 10 / 12 | 4 / 5 | 0.7 / 0.7 | 0/5 |
| projects, default (5) | 10 / 11 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| organizations, default (5) | 10 / 10 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| memories, default (5) | 11 / 12 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| posts, default (5) | 11 / 11 | 4 / 5 | 0.7 / 0.7 | 0/5 |
| messages, quick (5) | 27 / 33 | 8 / 12 | 1.8 / 1.9 | 0/5 |
| mail, quick (5) | 98 / 109 | 14 / 15 | 7.2 / 8.3 | 0/5 |
| notes, quick (5) | 51 / 59 | 13 / 16 | 6.2 / 6.6 | 0/5 |
| events, quick (5) | 30 / 35 | 11 / 13 | 3.0 / 3.1 | 0/5 |
| crm, quick (5) | 13 / 15 | 7 / 9 | 1.0 / 1.0 | 0/5 |
| business, quick (5) | 9 / 10 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| meetings, quick (5) | 28 / 33 | 13 / 15 | 2.6 / 2.9 | 0/5 |
| tracker, quick (5) | 19 / 24 | 6 / 7 | 1.6 / 2.1 | 0/5 |
| people, quick (5) | 15 / 20 | 6 / 19 | 1.3 / 1.8 | 0/5 |
| tags, quick (5) | 11 / 11 | 5 / 6 | 0.7 / 0.7 | 0/5 |
| projects, quick (5) | 10 / 11 | 4 / 5 | 0.7 / 0.7 | 0/5 |
| organizations, quick (5) | 9 / 11 | 4 / 5 | 0.7 / 0.7 | 0/5 |
| memories, quick (5) | 10 / 11 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| posts, quick (5) | 10 / 10 | 4 / 4 | 0.7 / 0.7 | 0/5 |
