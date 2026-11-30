## 6a4375b43

```json
{"date":"2026-11-30T06:21:37.968Z","commit":"6a4375b43","node":"v24.19.0","store":{"mb":182,"user_version":0,"tables":353,"pending":{}},"persons":59,"persons_kind_null":0,"kinds_stored":false,"as_is":false,"upkeep_only":false,"no_limit":true,"cold":{"method":"dd iflag=nocache count=0","cached_bytes_after":0},"lanes":["messages","mail","notes","events","crm","business","meetings","tracker","people","tags","projects","organizations","memories","posts"]}
```

| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |
| --- | --- | --- | --- | --- |
| all, default, start3 (50) | 596 / 796 | 110 / 206 | 20.2 / 24.6 | 0/50 |
| all, --exact, start3 (50) | 99 / 132 | 20 / 39 | 2.9 / 3.5 | 0/50 |
| all, quick, start3 (50) | 496 / 660 | 72 / 174 | 19.1 / 23.6 | 0/50 |
| messages, default (5) | 158 / 162 | 33 / 42 | 5.0 / 5.2 | 0/5 |
| mail, default (5) | 280 / 327 | 30 / 83 | 9.1 / 10.1 | 0/5 |
| notes, default (5) | 94 / 114 | 14 / 15 | 6.4 / 6.6 | 0/5 |
| events, default (5) | 55 / 58 | 10 / 12 | 2.7 / 2.8 | 0/5 |
| crm, default (5) | 20 / 24 | 7 / 9 | 0.8 / 0.8 | 0/5 |
| business, default (5) | 15 / 19 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| meetings, default (5) | 70 / 78 | 25 / 33 | 3.3 / 3.5 | 0/5 |
| tracker, default (5) | 36 / 41 | 7 / 7 | 1.7 / 2.0 | 0/5 |
| people, default (5) | 37 / 45 | 8 / 9 | 1.4 / 1.6 | 0/5 |
| tags, default (5) | 16 / 17 | 5 / 6 | 0.7 / 0.7 | 0/5 |
| projects, default (5) | 16 / 19 | 4 / 5 | 0.7 / 0.7 | 0/5 |
| organizations, default (5) | 17 / 24 | 5 / 12 | 0.7 / 0.7 | 0/5 |
| memories, default (5) | 17 / 30 | 5 / 16 | 0.7 / 0.7 | 0/5 |
| posts, default (5) | 17 / 28 | 5 / 14 | 0.7 / 0.7 | 0/5 |
| messages, quick (5) | 161 / 167 | 23 / 31 | 5.0 / 5.2 | 0/5 |
| mail, quick (5) | 271 / 299 | 24 / 27 | 9.0 / 10.0 | 0/5 |
| notes, quick (5) | 96 / 104 | 16 / 25 | 6.4 / 6.6 | 0/5 |
| events, quick (5) | 59 / 84 | 11 / 26 | 2.7 / 2.8 | 0/5 |
| crm, quick (5) | 17 / 18 | 7 / 8 | 0.8 / 0.8 | 0/5 |
| business, quick (5) | 16 / 17 | 4 / 7 | 0.7 / 0.7 | 0/5 |
| meetings, quick (5) | 47 / 55 | 15 / 16 | 2.6 / 2.9 | 0/5 |
| tracker, quick (5) | 36 / 42 | 6 / 7 | 1.6 / 2.0 | 0/5 |
| people, quick (5) | 37 / 50 | 8 / 15 | 1.4 / 1.6 | 0/5 |
| tags, quick (5) | 16 / 21 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| projects, quick (5) | 16 / 17 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| organizations, quick (5) | 17 / 24 | 5 / 7 | 0.7 / 0.7 | 0/5 |
| memories, quick (5) | 17 / 18 | 5 / 6 | 0.7 / 0.7 | 0/5 |
| posts, quick (5) | 16 / 31 | 6 / 8 | 0.7 / 0.7 | 0/5 |
