## a779bc17b

```json
{"date":"2026-11-30T05:41:46.912Z","commit":"a779bc17b","node":"v24.19.0","store":{"mb":182,"user_version":0,"tables":353,"pending":{}},"persons":59,"persons_kind_null":0,"kinds_stored":false,"as_is":false,"upkeep_only":false,"no_limit":true,"cold":{"method":"dd iflag=nocache count=0","cached_bytes_after":0},"lanes":["messages","mail","notes","events","crm","business","meetings","tracker","people","tags","projects","organizations","memories","posts"]}
```

| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |
| --- | --- | --- | --- | --- |
| all, default, start3 (50) | 652 / 848 | 179 / 244 | 20.2 / 24.7 | 0/50 |
| all, --exact, start3 (50) | 128 / 182 | 39 / 66 | 2.9 / 3.5 | 0/50 |
| all, quick, start3 (50) | 614 / 737 | 145 / 186 | 19.1 / 23.6 | 0/50 |
| messages, default (5) | 202 / 243 | 79 / 81 | 5.0 / 5.2 | 0/5 |
| mail, default (5) | 337 / 380 | 57 / 68 | 9.1 / 10.1 | 0/5 |
| notes, default (5) | 125 / 132 | 32 / 33 | 6.4 / 6.6 | 0/5 |
| events, default (5) | 73 / 77 | 20 / 23 | 2.7 / 2.8 | 0/5 |
| crm, default (5) | 38 / 44 | 21 / 22 | 0.8 / 0.8 | 0/5 |
| business, default (5) | 22 / 24 | 8 / 10 | 0.7 / 0.7 | 0/5 |
| meetings, default (5) | 108 / 126 | 49 / 63 | 3.3 / 3.5 | 0/5 |
| tracker, default (5) | 56 / 56 | 14 / 19 | 1.7 / 2.0 | 0/5 |
| people, default (5) | 53 / 94 | 18 / 22 | 1.4 / 1.6 | 0/5 |
| tags, default (5) | 24 / 25 | 9 / 13 | 0.7 / 0.7 | 0/5 |
| projects, default (5) | 24 / 28 | 10 / 11 | 0.7 / 0.7 | 0/5 |
| organizations, default (5) | 23 / 29 | 9 / 10 | 0.7 / 0.7 | 0/5 |
| memories, default (5) | 28 / 35 | 10 / 12 | 0.7 / 0.7 | 0/5 |
| posts, default (5) | 31 / 34 | 11 / 12 | 0.7 / 0.7 | 0/5 |
| messages, quick (5) | 228 / 242 | 60 / 65 | 5.0 / 5.2 | 0/5 |
| mail, quick (5) | 448 / 641 | 68 / 95 | 9.0 / 10.0 | 0/5 |
| notes, quick (5) | 128 / 139 | 29 / 33 | 6.4 / 6.6 | 0/5 |
| events, quick (5) | 71 / 77 | 23 / 25 | 2.7 / 2.8 | 0/5 |
| crm, quick (5) | 33 / 36 | 14 / 17 | 0.8 / 0.8 | 0/5 |
| business, quick (5) | 22 / 30 | 8 / 11 | 0.7 / 0.7 | 0/5 |
| meetings, quick (5) | 80 / 97 | 28 / 35 | 2.6 / 2.9 | 0/5 |
| tracker, quick (5) | 53 / 58 | 13 / 19 | 1.6 / 2.0 | 0/5 |
| people, quick (5) | 51 / 63 | 18 / 20 | 1.4 / 1.6 | 0/5 |
| tags, quick (5) | 27 / 30 | 9 / 10 | 0.7 / 0.7 | 0/5 |
| projects, quick (5) | 22 / 26 | 10 / 12 | 0.7 / 0.7 | 0/5 |
| organizations, quick (5) | 23 / 25 | 9 / 10 | 0.7 / 0.7 | 0/5 |
| memories, quick (5) | 25 / 26 | 11 / 13 | 0.7 / 0.7 | 0/5 |
| posts, quick (5) | 30 / 30 | 11 / 13 | 0.7 / 0.7 | 0/5 |
