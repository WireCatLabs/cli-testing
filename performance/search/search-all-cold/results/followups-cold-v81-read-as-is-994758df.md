## 6a4375b43

```json
{"date":"2026-11-30T06:25:49.233Z","commit":"6a4375b43","node":"v24.19.0","store":{"mb":175,"user_version":0,"tables":353,"pending":{}},"persons":59,"persons_kind_null":0,"kinds_stored":false,"as_is":false,"upkeep_only":false,"no_limit":true,"cold":{"method":"dd iflag=nocache count=0","cached_bytes_after":0},"lanes":["messages","mail","notes","events","crm","business","meetings","tracker","people","tags","projects","organizations","memories","posts"]}
```

| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |
| --- | --- | --- | --- | --- |
| all, default, start3 (50) | 1390 / 2325 | 148 / 627 | 50.2 / 70.6 | 0/50 |
| all, --exact, start3 (50) | 354 / 1572 | 33 / 581 | 11.5 / 40.1 | 0/50 |
| all, quick, start3 (50) | 1041 / 1960 | 134 / 502 | 38.3 / 66.6 | 0/50 |
| messages, default (5) | 436 / 594 | 36 / 56 | 15.6 / 21.3 | 0/5 |
| mail, default (5) | 528 / 576 | 48 / 74 | 19.7 / 19.8 | 0/5 |
| notes, default (5) | 120 / 130 | 30 / 33 | 6.2 / 6.5 | 0/5 |
| events, default (5) | 74 / 75 | 24 / 26 | 2.6 / 2.8 | 0/5 |
| crm, default (5) | 28 / 31 | 12 / 17 | 1.0 / 1.1 | 0/5 |
| business, default (5) | 17 / 24 | 5 / 8 | 0.7 / 0.7 | 0/5 |
| meetings, default (5) | 78 / 83 | 27 / 31 | 3.5 / 3.5 | 0/5 |
| tracker, default (5) | 40 / 54 | 7 / 13 | 1.7 / 2.1 | 0/5 |
| people, default (5) | 1245 / 1795 | 400 / 843 | 38.0 / 38.4 | 0/5 |
| tags, default (5) | 17 / 21 | 4 / 6 | 0.7 / 0.7 | 0/5 |
| projects, default (5) | 17 / 19 | 5 / 7 | 0.7 / 0.7 | 0/5 |
| organizations, default (5) | 16 / 18 | 5 / 6 | 0.7 / 0.7 | 0/5 |
| memories, default (5) | 19 / 21 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| posts, default (5) | 18 / 18 | 5 / 9 | 0.7 / 0.7 | 0/5 |
| messages, quick (5) | 143 / 157 | 28 / 31 | 4.3 / 4.5 | 0/5 |
| mail, quick (5) | 440 / 484 | 31 / 42 | 16.2 / 16.3 | 0/5 |
| notes, quick (5) | 122 / 133 | 19 / 44 | 6.2 / 6.6 | 0/5 |
| events, quick (5) | 85 / 93 | 35 / 39 | 2.6 / 2.8 | 0/5 |
| crm, quick (5) | 38 / 43 | 23 / 25 | 1.0 / 1.0 | 0/5 |
| business, quick (5) | 22 / 24 | 10 / 11 | 0.7 / 0.7 | 0/5 |
| meetings, quick (5) | 66 / 84 | 28 / 38 | 2.6 / 2.9 | 0/5 |
| tracker, quick (5) | 39 / 45 | 11 / 11 | 1.6 / 2.1 | 0/5 |
| people, quick (5) | 1387 / 1919 | 507 / 859 | 38.0 / 38.4 | 0/5 |
| tags, quick (5) | 15 / 16 | 4 / 5 | 0.7 / 0.7 | 0/5 |
| projects, quick (5) | 15 / 17 | 4 / 6 | 0.7 / 0.7 | 0/5 |
| organizations, quick (5) | 15 / 15 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| memories, quick (5) | 16 / 27 | 4 / 10 | 0.7 / 0.7 | 0/5 |
| posts, quick (5) | 15 / 16 | 4 / 4 | 0.7 / 0.7 | 0/5 |
