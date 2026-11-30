## 8feb8ed35

```json
{"date":"2026-11-30T05:08:22.133Z","commit":"8feb8ed35","node":"v24.19.0","store":{"mb":182,"user_version":0,"tables":353,"pending":{}},"persons":59,"persons_kind_null":0,"kinds_stored":false,"as_is":false,"upkeep_only":true,"no_limit":true,"cold":{"method":"dd iflag=nocache count=0","cached_bytes_after":0},"lanes":["messages","mail","notes","events","crm","business","meetings","tracker","people","tags","projects","organizations","memories","posts"]}
```

| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |
| --- | --- | --- | --- | --- |
| all, default, start3 (50) | 425 / 532 | 195 / 244 | 20.2 / 24.6 | 0/50 |
| all, --exact, start3 (50) | 86 / 118 | 39 / 54 | 2.9 / 3.5 | 0/50 |
| all, quick, start3 (50) | 366 / 684 | 135 / 220 | 19.1 / 23.6 | 0/50 |
| messages, default (5) | 116 / 233 | 60 / 97 | 5.0 / 5.2 | 0/5 |
| mail, default (5) | 240 / 290 | 70 / 86 | 10.8 / 13.7 | 0/5 |
| notes, default (5) | 78 / 83 | 30 / 132 | 6.4 / 6.6 | 0/5 |
| events, default (5) | 51 / 92 | 18 / 28 | 2.7 / 2.8 | 0/5 |
| crm, default (5) | 20 / 28 | 11 / 15 | 0.8 / 0.8 | 0/5 |
| business, default (5) | 17 / 18 | 8 / 10 | 0.7 / 0.7 | 0/5 |
| meetings, default (5) | 77 / 84 | 46 / 61 | 3.3 / 3.5 | 0/5 |
| tracker, default (5) | 38 / 41 | 15 / 17 | 1.7 / 2.0 | 0/5 |
| people, default (5) | 32 / 40 | 13 / 15 | 1.4 / 1.6 | 0/5 |
| tags, default (5) | 19 / 20 | 9 / 12 | 0.7 / 0.7 | 0/5 |
| projects, default (5) | 17 / 18 | 9 / 10 | 0.7 / 0.7 | 0/5 |
| organizations, default (5) | 19 / 26 | 11 / 12 | 0.7 / 0.7 | 0/5 |
| memories, default (5) | 18 / 24 | 10 / 13 | 0.7 / 0.7 | 0/5 |
| posts, default (5) | 21 / 22 | 12 / 14 | 0.7 / 0.7 | 0/5 |
| messages, quick (5) | 134 / 140 | 54 / 59 | 5.0 / 5.2 | 0/5 |
| mail, quick (5) | 235 / 287 | 61 / 68 | 10.7 / 13.6 | 0/5 |
| notes, quick (5) | 72 / 76 | 23 / 28 | 6.4 / 6.6 | 0/5 |
| events, quick (5) | 50 / 60 | 18 / 23 | 2.7 / 2.8 | 0/5 |
| crm, quick (5) | 31 / 32 | 21 / 24 | 0.8 / 0.8 | 0/5 |
| business, quick (5) | 17 / 28 | 10 / 14 | 0.7 / 0.7 | 0/5 |
| meetings, quick (5) | 51 / 58 | 28 / 31 | 2.6 / 2.9 | 0/5 |
| tracker, quick (5) | 35 / 77 | 13 / 15 | 1.6 / 2.0 | 0/5 |
| people, quick (5) | 32 / 41 | 13 / 16 | 1.4 / 1.6 | 0/5 |
| tags, quick (5) | 16 / 18 | 9 / 11 | 0.7 / 0.7 | 0/5 |
| projects, quick (5) | 17 / 38 | 8 / 10 | 0.7 / 0.7 | 0/5 |
| organizations, quick (5) | 16 / 18 | 8 / 10 | 0.7 / 0.7 | 0/5 |
| memories, quick (5) | 21 / 23 | 11 / 14 | 0.7 / 0.7 | 0/5 |
| posts, quick (5) | 19 / 20 | 8 / 10 | 0.7 / 0.7 | 0/5 |
